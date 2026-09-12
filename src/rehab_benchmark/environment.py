"""Representation-neutral seeded dose-allocation environment; no network or GPU imports."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass

import numpy as np

from .model import Parameters, generate_step


def stream(seed: int, episode_key: str, name: str) -> np.random.Generator:
    if type(seed) is not int or seed < 0:
        raise ValueError("Seed must be a nonnegative integer")
    digest = hashlib.sha256(json.dumps([seed, episode_key, name]).encode()).digest()
    return np.random.default_rng(int.from_bytes(digest[:16], "little"))


@dataclass(frozen=True)
class Episode:
    key: str  # runner-only; never rendered to policies
    patient_cluster: str  # runner-only bootstrap cluster
    task_code: int
    parameters: Parameters  # privileged simulator configuration
    gaps: tuple[float, ...]
    action_units: tuple[int, ...]
    dose_unit: float
    budget_units: int
    history_length: int = 8
    initialization: str = "deterministic"
    provenance: str = "synthetic_fixture"
    zero_is_research_action: bool = False
    noise_key: str | None = None  # optional runner-only pairing across sensitivity variants

    def __post_init__(self):
        object.__setattr__(self, "gaps", tuple(self.gaps))
        object.__setattr__(self, "action_units", tuple(self.action_units))
        if not self.key or not self.patient_cluster or type(self.task_code) is not int:
            raise ValueError("Episode identity and integer task code required")
        if self.task_code < 0 or not 1 <= len(self.gaps) <= 512 or self.gaps[0] != 0:
            raise ValueError("Cold-start episodes require gap[0]=0 and horizon 1..512")
        if any(not math.isfinite(g) or g < 0 for g in self.gaps):
            raise ValueError("Gaps must be finite and nonnegative")
        if (
            not self.action_units
            or any(type(u) is not int or u < 0 for u in self.action_units)
            or tuple(sorted(set(self.action_units))) != self.action_units
        ):
            raise ValueError("Action grid must contain unique increasing nonnegative integer units")
        if self.action_units[0] == 0 and not self.zero_is_research_action:
            raise ValueError("Zero dose requires explicit research-action declaration")
        if not math.isfinite(self.dose_unit) or self.dose_unit <= 0:
            raise ValueError("Positive finite dose quantum required")
        if (
            type(self.budget_units) is not int
            or self.budget_units < len(self.gaps) * self.action_units[0]
            or self.budget_units > 100000
        ):
            raise ValueError("Budget must cover minimum schedule and be at most 100000 units")
        if type(self.history_length) is not int or not 1 <= self.history_length <= 512:
            raise ValueError("Invalid history length")
        if self.initialization not in {"deterministic", "stationary_ou"}:
            raise ValueError("Unsupported initialization")


@dataclass(frozen=True)
class Record:
    task_code: int
    visit: int
    horizon: int
    gap_days: float
    elapsed_days: float
    dose_unit: float
    initial_budget_units: int
    remaining_budget_units: int
    action_units: tuple[int, ...]
    action_mask: tuple[bool, ...]
    history: tuple[tuple[float, float, float, float], ...]  # visit,gap,dose,outcome
    padding_mask: tuple[bool, ...]  # True means a real history row


def _unique_json_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate JSON field")
        value[key] = item
    return value


def parse_action(raw) -> tuple[float | None, str | None]:
    """Strict JSON/dict contract. Invalid numbers, extra keys and bool-as-number fail."""
    try:
        value = (
            json.loads(raw, object_pairs_hook=_unique_json_object) if isinstance(raw, str) else raw
        )
    except (ValueError, TypeError):
        return None, "invalid_json"
    if not isinstance(value, dict) or "normalized_dose" not in value:
        return None, "missing_action"
    if set(value) - {"normalized_dose", "confidence", "rationale"}:
        return None, "unexpected_fields"
    dose = value["normalized_dose"]
    if type(dose) not in (float, int) or not math.isfinite(dose) or dose < 0:
        return None, "invalid_dose"
    confidence = value.get("confidence")
    if confidence is not None and (
        type(confidence) not in (float, int)
        or not math.isfinite(confidence)
        or not 0 <= confidence <= 1
    ):
        return float(dose), "invalid_confidence"
    rationale = value.get("rationale")
    if rationale is not None and (not isinstance(rationale, str) or len(rationale) > 4000):
        return float(dose), "invalid_rationale"
    return float(dose), None


class DoseEnvironment:
    """Trusted runner owns this object; policies receive only immutable Record views.

    This API is an information boundary, not a sandbox against malicious Python code.
    The environment is Gym-like but does not claim Gymnasium API compatibility.
    """

    def __init__(self, episode: Episode, seed: int, invalid_action_mode: str = "fallback"):
        if invalid_action_mode not in {"strict", "fallback"}:
            raise ValueError("Invalid action handling mode")
        self._episode = episode
        self._mode = invalid_action_mode
        self._seed = seed
        self.reset()

    def reset(self) -> Record:
        e = self._episode
        noise_key = e.noise_key or e.key
        self._process = stream(self._seed, noise_key, "process").standard_normal(len(e.gaps))
        self._observation = stream(self._seed, noise_key, "observation").standard_normal(
            len(e.gaps)
        )
        initial = stream(self._seed, noise_key, "initial").standard_normal()
        self._post = (
            math.sqrt(e.parameters.q * e.parameters.tau / 2) * initial
            if e.initialization == "stationary_ou"
            else 0.0
        )
        self._visit = 0
        self._remaining = e.budget_units
        self._history = []
        return self.observe()

    @property
    def terminated(self) -> bool:
        return self._visit == len(self._episode.gaps)

    def observe(self) -> Record:
        e = self._episode
        history = self._history[-e.history_length :]
        padding = e.history_length - len(history)
        reserve = max(len(e.gaps) - self._visit - 1, 0) * e.action_units[0]
        mask = tuple(not self.terminated and u + reserve <= self._remaining for u in e.action_units)
        return Record(
            e.task_code,
            self._visit,
            len(e.gaps),
            0.0 if self.terminated else float(e.gaps[self._visit]),
            float(sum(e.gaps[: self._visit + 1])),
            e.dose_unit,
            e.budget_units,
            self._remaining,
            e.action_units,
            mask,
            tuple([(0.0, 0.0, 0.0, 0.0)] * padding + history),
            tuple([False] * padding + [True] * len(history)),
        )

    def step(self, raw_action) -> tuple[Record, float, bool, dict]:
        if self.terminated:
            raise RuntimeError("Episode has terminated")
        e = self._episode
        before = self.observe()
        requested, reason = parse_action(raw_action)
        doses = [u * e.dose_unit for u in e.action_units]
        index = doses.index(requested) if requested in doses else None
        # Accept only binary representation error, not substantive off-grid rounding.
        # For example JSON 0.15 and 3 * 0.05 differ by one float64 ULP.
        if reason is None and index is None:
            matches = [
                i
                for i, dose in enumerate(doses)
                if abs(dose - requested) <= 2 * max(math.ulp(dose), math.ulp(requested))
            ]
            if len(matches) == 1:
                index = matches[0]
        if reason is None and index is None:
            reason = "off_grid"
        if reason is None and not before.action_mask[index]:
            reason = "budget_or_future_minimum"
        if reason and self._mode == "strict":
            raise ValueError(f"Invalid action: {reason}")
        if reason:
            index = next(i for i, allowed in enumerate(before.action_mask) if allowed)
        executed = doses[index]
        t = self._visit
        transition = generate_step(
            e.parameters,
            self._post,
            e.gaps[t],
            executed,
            float(self._process[t]),
            float(self._observation[t]),
        )
        self._post = transition.post
        self._remaining -= e.action_units[index]
        self._history.append((float(t), float(e.gaps[t]), executed, transition.outcome))
        self._visit += 1
        info = {
            "requested_action": requested,
            "executed_action": executed,
            "executed_units": e.action_units[index],
            "valid_action": reason is None,
            "fallback_used": reason is not None,
            "violation_reason": reason,
            "repair_attempts": 0,
            "outcome": transition.outcome,
            "budget_before": before.remaining_budget_units,
            "budget_after": self._remaining,
            "terminated": self.terminated,
            "truncated": False,
        }
        return self.observe(), transition.outcome / len(e.gaps), self.terminated, info
