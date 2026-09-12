"""CPU baselines and a separately privileged exact dose-schedule oracle."""

from __future__ import annotations

import math

import numpy as np

from .environment import Episode
from .model import dose_power
from .representations import decode

POLICIES = (
    "random_feasible",
    "minimum_dose",
    "uniform_budget",
    "balanced_front",
    "front_loaded",
    "back_loaded",
    "last_outcome_heuristic",
    "privileged_oracle",
)


def balanced_front_schedule(horizon: int, units: tuple[int, ...], budget: int):
    """Uniform dose multiset sorted early-high; no parameters, future gaps or feedback."""
    remaining, actions = budget, []
    for t in range(horizon):
        left = horizon - t
        feasible = [u for u in units if u + (left - 1) * min(units) <= remaining]
        chosen = min(feasible, key=lambda u: (abs(u - remaining / left), u))
        actions.append(chosen)
        remaining -= chosen
    return tuple(sorted(actions, reverse=True))


def learning_weights(episode: Episode) -> tuple[float, ...]:
    times = np.cumsum(episode.gaps)
    p = episode.parameters
    return tuple(
        p.kappa * sum(math.exp(-(times[t] - times[s]) / p.tau) for t in range(s + 1, len(times)))
        for s in range(len(times))
    )


def action_value(episode: Episode, visit: int, units: int, weights: tuple[float, ...]) -> float:
    p = episode.parameters
    dose = units * episode.dose_unit
    return p.D * dose_power(dose, p.observation_gamma) + weights[visit] * dose_power(
        dose, p.learning_gamma
    )


def exact_oracle(episode: Episode) -> tuple[tuple[int, ...], float]:
    """Maximize action-dependent sum of outcomes, without inspecting any noise/outcome.

    Full schedule and true parameters are privileged. Complexity O(horizon*budget*grid).
    Ties select the smallest first action. The budget is <=, not an equality constraint.
    """
    n, budget, units = len(episode.gaps), episode.budget_units, episode.action_units
    if n * (budget + 1) * len(units) > 2_000_000:
        raise ValueError("Exact oracle exceeds the CPU development operation cap")
    weights = learning_weights(episode)
    values = np.full((n + 1, budget + 1), -np.inf)
    choices = np.full((n, budget + 1), -1, dtype=np.int64)
    values[n, :] = 0
    for t in range(n - 1, -1, -1):
        for remaining in range(budget + 1):
            for u in units:
                if u > remaining:
                    break
                candidate = action_value(episode, t, u, weights) + values[t + 1, remaining - u]
                if candidate > values[t, remaining]:
                    values[t, remaining] = candidate
                    choices[t, remaining] = u
    remaining, schedule = budget, []
    for t in range(n):
        u = int(choices[t, remaining])
        if u < 0:
            raise ValueError("No feasible oracle schedule")
        schedule.append(u)
        remaining -= u
    return tuple(schedule), float(values[0, budget])


class Baseline:
    def __init__(
        self,
        policy_id: str,
        rng: np.random.Generator,
        heuristic_threshold: float,
        oracle_schedule: tuple[int, ...] | None = None,
    ):
        if policy_id not in POLICIES:
            raise ValueError(f"Unknown or not implemented policy: {policy_id}")
        if not math.isfinite(heuristic_threshold):
            raise ValueError("Heuristic threshold must be finite")
        if policy_id == "privileged_oracle" and oracle_schedule is None:
            raise ValueError("Oracle must receive a privileged precomputed schedule")
        if policy_id != "privileged_oracle" and oracle_schedule is not None:
            raise ValueError("Ordinary baseline must not receive an oracle schedule")
        self.policy_id = policy_id
        self.rng = rng
        self.threshold = heuristic_threshold
        self._oracle = oracle_schedule

    def act(self, view: dict, representation: str) -> dict:
        r = decode(view, representation)
        feasible = [u for u, allowed in zip(r.action_units, r.action_mask) if allowed]
        if not feasible:
            raise ValueError("Policy called after termination")
        left = r.horizon - r.visit
        if self.policy_id == "privileged_oracle":
            units = self._oracle[r.visit]
        elif self.policy_id == "balanced_front":
            units = balanced_front_schedule(r.horizon, r.action_units, r.initial_budget_units)[
                r.visit
            ]
        elif self.policy_id == "random_feasible":
            units = int(self.rng.choice(feasible))
        elif self.policy_id == "minimum_dose":
            units = min(feasible)
        elif self.policy_id == "front_loaded":
            units = max(feasible)
        elif self.policy_id == "back_loaded":
            required = max(0, r.remaining_budget_units - (left - 1) * max(r.action_units))
            units = next((u for u in feasible if u >= required), max(feasible))
        elif self.policy_id == "last_outcome_heuristic" and any(r.padding_mask):
            units = max(feasible) if r.history[-1][3] < self.threshold else min(feasible)
        else:
            target = r.remaining_budget_units / left
            units = min(feasible, key=lambda u: (abs(u - target), u))
        return {"normalized_dose": units * r.dose_unit}
