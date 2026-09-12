"""Finite-prior inference and posterior-expected open-loop planning, without APIs.

Not Bayes-optimal dual control: this planner ignores the value of future information.
Known-parameter/schedule versions are separately labeled privileged diagnostics.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .model import Belief, Parameters, filter_step
from .representations import decode

PLANNERS = (
    "prior_unknown_schedule",
    "posterior_unknown_schedule",
    "prior_known_schedule",
    "posterior_known_schedule",
    "known_parameters_unknown_schedule",
)


@dataclass(frozen=True)
class PlanningPrior:
    candidates: tuple[Parameters, ...]
    gap_values: tuple[float, ...]
    gap_probabilities: tuple[float, ...]
    initialization: str = "deterministic"
    candidate_probabilities: tuple[float, ...] | None = None

    def __post_init__(self):
        if not 1 <= len(self.candidates) <= 32:
            raise ValueError("Finite prior requires 1..32 candidates")
        if len(self.gap_values) != len(self.gap_probabilities) or not self.gap_values:
            raise ValueError("Invalid gap distribution")
        if any(not math.isfinite(g) or g < 0 for g in self.gap_values):
            raise ValueError("Invalid gap support")
        if any(not math.isfinite(p) or p <= 0 for p in self.gap_probabilities) or not math.isclose(
            sum(self.gap_probabilities), 1
        ):
            raise ValueError("Gap probabilities must be positive and sum to one")
        if self.initialization not in {"deterministic", "stationary_ou"}:
            raise ValueError("Unknown prior initialization")
        if self.candidate_probabilities is not None:
            if (
                len(self.candidate_probabilities) != len(self.candidates)
                or any(not math.isfinite(w) or w <= 0 for w in self.candidate_probabilities)
                or not math.isclose(sum(self.candidate_probabilities), 1)
            ):
                raise ValueError("Candidate probabilities must be positive and sum to one")


def allocation(
    values: np.ndarray, units: tuple[int, ...], budget: int
) -> tuple[tuple[int, ...], float]:
    """Vectorized exact budget DP for an arbitrary separable action-value table."""
    n = len(values)
    if values.shape != (n, len(units)) or not np.isfinite(values).all():
        raise ValueError("Invalid objective table")
    if n * (budget + 1) * len(units) > 2_000_000:
        raise ValueError("Planner DP exceeds operation cap")
    v = np.zeros(budget + 1)
    choices = np.full((n, budget + 1), -1, dtype=int)
    for t in range(n - 1, -1, -1):
        current = np.full(budget + 1, -np.inf)
        for j, u in enumerate(units):
            if u > budget:
                continue
            candidate = values[t, j] + v[: budget + 1 - u]
            better = candidate > current[u:]
            current[u:][better] = candidate[better]
            choices[t, u:][better] = u
        v = current
    remaining, actions = budget, []
    for t in range(n):
        u = int(choices[t, remaining])
        if u < 0:
            raise ValueError("No feasible allocation")
        actions.append(u)
        remaining -= u
    return tuple(actions), float(v[budget])


def expected_values(
    prior: PlanningPrior, probabilities, horizon: int, units, quantum: float, future_gaps=None
):
    doses = np.asarray(units) * quantum
    table = np.zeros((horizon, len(units)))
    for probability, p in zip(probabilities, prior.candidates):
        if future_gaps is None:
            laplace = sum(
                w * math.exp(-gap / p.tau)
                for gap, w in zip(prior.gap_values, prior.gap_probabilities)
            )
            weights = [
                p.kappa * sum(laplace**k for k in range(1, horizon - t)) for t in range(horizon)
            ]
        else:
            if len(future_gaps) != horizon:
                raise ValueError("Known remaining schedule has wrong horizon")
            times = np.cumsum(future_gaps)
            weights = [
                p.kappa
                * sum(math.exp(-(times[s] - times[t]) / p.tau) for s in range(t + 1, horizon))
                for t in range(horizon)
            ]
        table += probability * (
            p.D * doses[None, :] ** p.observation_gamma
            + np.asarray(weights)[:, None] * doses[None, :] ** p.learning_gamma
        )
    return table


class FinitePriorPlanner:
    def __init__(self, policy_id: str, prior: PlanningPrior, known_schedule=None):
        if policy_id not in PLANNERS:
            raise ValueError("Unknown finite-prior planner")
        if ("known_schedule" in policy_id and "unknown_schedule" not in policy_id) != (
            known_schedule is not None
        ):
            raise ValueError("Schedule privilege mismatch")
        self.policy_id, self.prior = policy_id, prior
        self.known_schedule = known_schedule
        self.feedback = policy_id.startswith("posterior_")
        self.diagnostics = {}

    def act(self, view: dict, representation: str) -> dict:
        r = decode(view, representation)
        history = [row for row, present in zip(r.history, r.padding_mask) if present]
        # Reconstruct exclusively from visible history; no retained runner state or IDs.
        if history and history[0][0] != 0:
            raise ValueError("Finite-prior feasibility planner requires full cold-start history")
        log_weights, beliefs = [], []
        for candidate_index, p in enumerate(self.prior.candidates):
            belief = Belief(
                0, p.q * p.tau / 2 if self.prior.initialization == "stationary_ou" else 0
            )
            log_weight = (
                0.0
                if self.prior.candidate_probabilities is None
                else math.log(self.prior.candidate_probabilities[candidate_index])
            )
            for _, gap, dose, outcome in history:
                belief, prediction, variance = filter_step(p, belief, gap, dose, outcome)
                log_weight -= 0.5 * (
                    math.log(2 * math.pi * variance) + (outcome - prediction) ** 2 / variance
                )
            log_weights.append(log_weight)
            beliefs.append(belief)
        posterior = np.exp(np.asarray(log_weights) - max(log_weights))
        posterior /= posterior.sum()
        initial = (
            np.full(len(posterior), 1 / len(posterior))
            if self.prior.candidate_probabilities is None
            else np.asarray(self.prior.candidate_probabilities)
        )
        probabilities = posterior if self.feedback else initial
        gaps = None if self.known_schedule is None else self.known_schedule[r.visit :]
        values = expected_values(
            self.prior, probabilities, r.horizon - r.visit, r.action_units, r.dose_unit, gaps
        )
        actions, _ = allocation(values, r.action_units, r.remaining_budget_units)
        dose = actions[0] * r.dose_unit
        predictions = [
            filter_step(p, b, r.gap_days, dose, None)[1]
            for p, b in zip(self.prior.candidates, beliefs)
        ]
        self.diagnostics = {
            "posterior": posterior.tolist(),
            "planning_probabilities": probabilities.tolist(),
            "posterior_entropy": float(-sum(w * math.log(w) for w in posterior if w > 0)),
            "predictive_mean": float(np.dot(posterior, predictions)),
            "history_rows": len(history),
            "feedback_used_for_action": self.feedback,
            "method": "posterior_expected_open_loop_no_exploration_bonus",
        }
        return {"normalized_dose": dose}
