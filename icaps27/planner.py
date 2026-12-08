"""Bounded planners P_H, exact finite-intervention ceilings with witnesses, and optimal Q* (CPU only).

All value tables are per-visit contributions divided by the horizon T (episode-normalized reps/s).
A planner state is (visit t, remaining budget b); with a frozen prior and fixed gap forecast the
bounded planner's action is a function of (t, b) only, so tables are exact caches.
"""

from __future__ import annotations

from itertools import combinations, product

import numpy as np

from followup24.permissions import planning_prior
from rehab_benchmark.planning import allocation, expected_values
from rehab_benchmark.policies import learning_weights
from rehab_benchmark.model import dose_power

NEG = -np.inf


class Case:
    """Per-episode cache: forecast (ordinary) and truth (privileged) tables and legality masks."""

    def __init__(self, episode, context=None, forecast=None, privileged=True):
        self.e = episode
        self.n, self.units, self.B = len(episode.gaps), tuple(episode.action_units), episode.budget_units
        self.J = len(self.units)
        self.budgets = np.arange(self.B + 1)
        # legal[t, j, b]: dose j at visit t with b remaining leaves the minimum for later visits.
        self.legal = np.array([[self.budgets >= u + (self.n - t - 1) * self.units[0] for u in self.units]
                               for t in range(self.n)])
        if forecast is None:
            prior = planning_prior(context, episode.initialization)
            forecast = expected_values(prior, prior.candidate_probabilities, self.n, self.units, episode.dose_unit) / self.n
        self.forecast = np.asarray(forecast, float)
        if not privileged:  # deployment-time object: no truth tables (used for latency timing)
            self.truth = self.vstar = None
            return
        p = episode.parameters
        w = learning_weights(episode)
        doses = [u * episode.dose_unit for u in self.units]
        self.truth = np.array([[p.D * dose_power(d, p.observation_gamma) + w[t] * dose_power(d, p.learning_gamma)
                                for d in doses] for t in range(self.n)]) / self.n
        self.vstar = self._optimal(self.truth)

    # ------------------------------------------------------------------ ordinary planners
    def uniform_tail(self, values):
        """tail[t, b]: value of the uniform feasible allocation from visit t with budget b (ties to smaller dose)."""
        n, B, units = self.n, self.B, self.units
        tail = np.zeros((n + 1, B + 1))
        for t in reversed(range(n)):
            distance = np.stack([np.where(self.legal[t, j], np.abs(self.budgets / (n - t) - u), np.inf)
                                 for j, u in enumerate(units)])
            chosen = distance.argmin(axis=0)
            tail[t] = NEG
            for j, u in enumerate(units):
                b = self.budgets[(chosen == j) & self.legal[t, j]]
                tail[t, b] = values[t, j] + tail[t + 1, b - u]
        return tail

    def planners(self, depths, values=None):
        """{H: dict(policy, top, second, nlegal)} for window depth H with uniform terminal value.

        H >= n reproduces full dynamic programming under the same forecast.
        """
        values = self.forecast if values is None else values
        n, units = self.n, self.units
        previous = self.uniform_tail(values)
        out = {}
        nlegal = self.legal.sum(axis=1)
        for depth in range(1, max(depths) + 1):
            current = np.full_like(previous, NEG)
            current[n] = 0.0
            policy = np.full((n, self.B + 1), -1, dtype=int)
            top = np.full((n, self.B + 1), NEG)
            second = np.full((n, self.B + 1), NEG)
            for t in reversed(range(n)):
                options = np.full((self.J, self.B + 1), NEG)
                for j, u in enumerate(units):
                    b = self.budgets[self.legal[t, j]]
                    options[j, b] = values[t, j] + previous[t + 1, b - u]
                best = options.argmax(axis=0)  # first maximum = smallest dose on exact ties
                current[t] = options.max(axis=0)
                ok = np.isfinite(current[t])
                policy[t, ok] = best[ok]
                top[t] = current[t]
                if self.J > 1:
                    srt = np.sort(options, axis=0)
                    second[t] = srt[-2]
            if depth in depths:
                out[depth] = {"policy": policy, "top": top, "second": second, "nlegal": nlegal}
            previous = current
        return out

    def check_full(self, full):
        actions, value = allocation(self.forecast, self.units, self.B)
        root = full["top"][0, self.B]
        return abs(root - value) < 1e-12

    # ------------------------------------------------------------------ privileged evaluation
    def _optimal(self, values):
        V = np.full((self.n + 1, self.B + 1), NEG)
        V[self.n] = 0.0
        for t in reversed(range(self.n)):
            for j, u in enumerate(self.units):
                b = self.budgets[self.legal[t, j]]
                V[t, b] = np.maximum(V[t, b], values[t, j] + V[t + 1, b - u])
        return V

    def qstar(self, t, b):
        """True optimal continuation value of each dose index at (t, b); -inf if illegal."""
        q = np.full(self.J, NEG)
        for j, u in enumerate(self.units):
            if self.legal[t, j, b]:
                q[j] = self.truth[t, j] + self.vstar[t + 1, b - u]
        return q

    def rollout(self, actions):
        b, total = self.B, 0.0
        for t, j in enumerate(actions):
            if not self.legal[t, j, b]:
                raise ValueError("illegal action in rollout")
            total += self.truth[t, j]
            b -= self.units[j]
        return total

    def follow(self, policy, start_t=0, start_b=None):
        b = self.B if start_b is None else start_b
        acts = []
        for t in range(start_t, self.n):
            j = int(policy[t, b])
            acts.append(j)
            b -= self.units[j]
        return acts

    def ceilings(self, base, K, reviewer=None):
        """F[t, k, b] with up to k changes from the base policy table; restricted to the reviewer's dose if given.

        Ties prefer the save branch, then the smaller dose. Returns (F, choice) where choice[t,k,b] is the
        executed dose index and whether it spent a call.
        """
        n, B = self.n, self.B
        F = np.full((n + 1, K + 1, B + 1), NEG)
        F[n] = 0.0
        act = np.full((n, K + 1, B + 1), -1, dtype=int)
        spent = np.zeros((n, K + 1, B + 1), dtype=bool)
        for t in reversed(range(n)):
            u = base[t]
            for b in range(B + 1):
                j0 = u[b]
                if j0 < 0:
                    continue
                save = self.truth[t, j0] + F[t + 1, :, b - self.units[j0]]
                F[t, :, b] = save
                act[t, :, b] = j0
                for j in range(self.J):
                    if j == j0 or not self.legal[t, j, b]:
                        continue
                    if reviewer is not None and reviewer[t, b] != j:
                        continue
                    cand = self.truth[t, j] + F[t + 1, :-1, b - self.units[j]]
                    better = cand > F[t, 1:, b]
                    F[t, 1:, b][better] = cand[better]
                    act[t, 1:, b][better] = j
                    spent[t, 1:, b][better] = True
        return F, act, spent

    def witness(self, F, act, spent, k):
        b, acts, calls = self.B, [], []
        for t in range(self.n):
            j = int(act[t, k, b])
            acts.append(j)
            if spent[t, k, b]:
                calls.append(t)
                k -= 1
            b -= self.units[j]
        return acts, calls

    def spend_margin(self, F, base, t, b, k):
        """Best spend-now branch minus the save branch with k calls left (unrestricted)."""
        j0 = base[t, b]
        save = self.truth[t, j0] + F[t + 1, k, b - self.units[j0]]
        best = NEG
        for j in range(self.J):
            if j != j0 and self.legal[t, j, b]:
                best = max(best, self.truth[t, j] + F[t + 1, k - 1, b - self.units[j]])
        return best - save

    def reachable(self):
        """reach[t] = sorted budgets reachable at visit t under some legal action sequence."""
        reach = [np.zeros(self.B + 1, bool) for _ in range(self.n + 1)]
        reach[0][self.B] = True
        for t in range(self.n):
            for j, u in enumerate(self.units):
                ok = reach[t] & self.legal[t, j]
                reach[t + 1][self.budgets[ok] - u] = True
        return [np.flatnonzero(r) for r in reach]

    def scheduled(self, base, reviewer, visits):
        """Closed-loop classical return and executed actions when the reviewer acts at the given visits."""
        b, total, acts = self.B, 0.0, []
        for t in range(self.n):
            j = int((reviewer if t in visits else base)[t, b])
            total += self.truth[t, j]
            acts.append(j)
            b -= self.units[j]
        return total, acts


def brute_force(case, base, k_max):
    """Enumerate every legal sequence; best return using at most k changes counted at its own prefix."""
    best = [NEG] * (k_max + 1)
    for seq in product(range(case.J), repeat=case.n):
        b, changes, total, ok = case.B, 0, 0.0, True
        for t, j in enumerate(seq):
            if not case.legal[t, j, b]:
                ok = False
                break
            changes += int(j != base[t, b])
            total += case.truth[t, j]
            b -= case.units[j]
        if ok and changes <= k_max:
            for k in range(changes, k_max + 1):
                best[k] = max(best[k], total)
    return best


def all_calendars(n, K):
    return list(combinations(range(n), K))
