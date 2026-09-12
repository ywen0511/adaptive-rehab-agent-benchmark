"""Provider-independent OFFLINE adapter. No SDK, live transport or credential lookup."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field

from .data import ROOT, json_hash
from .environment import Record
from .language_variants import decode_material, material
from .planning import PlanningPrior
from .representations import _validated_record

ARMS = {
    "J0": ("canonical", "vector"),
    "L0": ("canonical", "language"),
    "L-label": ("alternate_labels", "language"),
    "L-order": ("shuffled_fields", "language"),
    "L-number": ("scientific_numbers", "language"),
    "J-round": ("rounded_outcomes_1dp", "vector"),
    "L-round": ("rounded_outcomes_1dp", "language"),
    "J-missing": ("missing_outcomes_half", "vector"),
    "L-missing": ("missing_outcomes_half", "language"),
}


def dumps(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def check_record(record):
    if type(record) is not Record:
        raise ValueError("Only a canonical Record is allowed, never an outer material/episode")
    r = _validated_record(json.loads(dumps(asdict(record))))
    if not 0 <= r.visit < r.horizon <= 12 or len(r.history) != r.horizon:
        raise ValueError("Pilot needs horizon <=12 and complete padded history")
    if tuple(sorted(set(r.action_units))) != r.action_units or not r.action_units:
        raise ValueError("Invalid grid")
    if r.dose_unit <= 0 or min(r.action_units) < 0:
        raise ValueError("Invalid dose")
    if not 0 <= r.remaining_budget_units <= r.initial_budget_units:
        raise ValueError("Invalid budget")
    expected_mask = tuple(
        u + (r.horizon - r.visit - 1) * min(r.action_units) <= r.remaining_budget_units
        for u in r.action_units
    )
    if r.action_mask != expected_mask or not any(expected_mask):
        raise ValueError("Incorrect feasibility mask")
    if r.padding_mask != (False,) * (r.horizon - r.visit) + (True,) * r.visit:
        raise ValueError("Full cold-start history required")
    history = [row for row, present in zip(r.history, r.padding_mask) if present]
    if [row[0] for row in history] != list(range(r.visit)):
        raise ValueError("Nonchronological history")
    if any(
        row != (0.0, 0.0, 0.0, 0.0)
        for row, present in zip(r.history, r.padding_mask)
        if not present
    ):
        raise ValueError("Padding must contain only zeros")
    if not math.isclose(sum(row[1] for row in history) + r.gap_days, r.elapsed_days, abs_tol=1e-12):
        raise ValueError("Elapsed-time inconsistency")
    if not math.isclose(
        sum(row[2] for row in history),
        (r.initial_budget_units - r.remaining_budget_units) * r.dose_unit,
        abs_tol=1e-12,
    ):
        raise ValueError("History-budget inconsistency")
    return r


def shared_instruction(prior):
    if type(prior) is not PlanningPrior:
        raise ValueError("Only declared prior, never runner provenance")
    # Revalidate even when passed an externally mutated dataclass.
    PlanningPrior(**asdict_prior(prior))
    return (ROOT / "configs/prompts/pilot_task_v1.txt").read_text() + dumps(asdict(prior))


def asdict_prior(prior):
    return {
        "candidates": prior.candidates,
        "gap_values": prior.gap_values,
        "gap_probabilities": prior.gap_probabilities,
        "initialization": prior.initialization,
        "candidate_probabilities": prior.candidate_probabilities,
    }


def build_request(record, prior, arm, seed):
    record = check_record(record)
    if arm not in ARMS:
        raise ValueError("Unsupported pilot arm")
    condition, representation = ARMS[arm]
    item = material(record, condition, seed)
    content = dumps(item["vector"]) if representation == "vector" else item["language"]["text"]
    request = {
        "schema_version": "pilot_request_offline_v1",
        "messages": [
            {"role": "system", "content": shared_instruction(prior)},
            {"role": "user", "content": content},
        ],
    }
    if len(dumps(request).encode()) > 32768:
        raise ValueError("Fixture request byte cap exceeded; no truncation")
    return request


def decode_request(request, arm):
    if (
        set(request) != {"schema_version", "messages"}
        or request["schema_version"] != "pilot_request_offline_v1"
    ):
        raise ValueError("Unexpected request fields")
    messages = request["messages"]
    if len(messages) != 2 or any(set(m) != {"role", "content"} for m in messages):
        raise ValueError("Unexpected messages")
    if [m["role"] for m in messages] != ["system", "user"]:
        raise ValueError("Unexpected roles")
    if ARMS[arm][1] == "vector":
        return decode_material(json.loads(messages[1]["content"]), "vector")
    return decode_material(
        {
            "schema_version": "controlled_language_material_v1",
            "template_version": "controlled_variants_v1",
            "text": messages[1]["content"],
        },
        "language",
    )


def audit_request(request, record, prior, arm, seed):
    # Exact reconstruction checks the ENTIRE message, not only decoded numeric fields.
    if request != build_request(record, prior, arm, seed):
        raise ValueError("Request privacy/parity/template mismatch")
    expected = material(record, ARMS[arm][0], seed)["transformed_record"]
    if decode_request(request, arm) != expected:
        raise ValueError("Decoded request differs from intended information")
    return json_hash(request)


@dataclass(frozen=True)
class Reply:
    raw: str | None
    error: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None

    def __post_init__(self):
        if self.raw is not None and not isinstance(self.raw, str):
            raise ValueError("Raw response must be text or null")
        if self.error not in {None, "timeout", "transport_error", "refusal", "adapter_exception"}:
            raise ValueError("Unsupported sanitized error category")


@dataclass
class ReservationLedger:
    """Fake metering unit tests only: integer microcurrency, pessimistic unknown usage.

    No provider tokenizer/rate verification or live accounting is implemented. Keep one
    outstanding reservation; reserve before attempting and retain records on all failures.
    """

    max_attempts: int
    max_input_tokens: int
    max_output_tokens: int
    total_tokens: int
    max_cost_micro: int
    input_rate_micro: int = 1
    output_rate_micro: int = 1
    attempts: list = field(default_factory=list, init=False)
    stopped: str | None = field(default=None, init=False)
    transport_streak: int = field(default=0, init=False)

    def __post_init__(self):
        for name in (
            "max_attempts",
            "max_input_tokens",
            "max_output_tokens",
            "total_tokens",
            "max_cost_micro",
            "input_rate_micro",
            "output_rate_micro",
        ):
            if type(getattr(self, name)) is not int or getattr(self, name) < 0:
                raise ValueError("Finite nonnegative integer limits required")

    def reserve(self, input_tokens):
        if self.stopped or any(r["status"] == "reserved" for r in self.attempts):
            raise ValueError("Ledger stopped or an attempt is still outstanding")
        if type(input_tokens) is not int or not 0 <= input_tokens <= self.max_input_tokens:
            raise ValueError("Invalid or over-limit input count")
        tokens = input_tokens + self.max_output_tokens
        cost = (
            input_tokens * self.input_rate_micro + self.max_output_tokens * self.output_rate_micro
        )
        if (
            len(self.attempts) >= self.max_attempts
            or sum(r["charged_tokens"] for r in self.attempts) + tokens > self.total_tokens
            or sum(r["charged_cost_micro"] for r in self.attempts) + cost > self.max_cost_micro
        ):
            raise ValueError("Attempt/token/cost budget exhausted")
        self.attempts.append(
            {
                "id": len(self.attempts),
                "status": "reserved",
                "input_reserved": input_tokens,
                "charged_tokens": tokens,
                "charged_cost_micro": cost,
            }
        )
        return len(self.attempts) - 1

    def settle(self, index, reply):
        if type(index) is not int or index != len(self.attempts) - 1 or index < 0:
            raise ValueError("Invalid reservation id")
        r = self.attempts[index]
        if r["status"] != "reserved":
            raise ValueError("Reservation already settled")
        counts = (reply.input_tokens, reply.output_tokens)
        valid = all(type(n) is int and n >= 0 for n in counts)
        r["reported_usage"] = {"input": counts[0], "output": counts[1]} if valid else None
        if valid and (counts[0] > r["input_reserved"] or counts[1] > self.max_output_tokens):
            self.stopped = "usage_exceeds_reservation"
            r["status"] = "accounting_failure"
            r["charged_tokens"] = max(r["charged_tokens"], sum(counts))
            r["charged_cost_micro"] = max(
                r["charged_cost_micro"],
                counts[0] * self.input_rate_micro + counts[1] * self.output_rate_micro,
            )
        elif valid:
            r.update(
                status="settled",
                charged_tokens=sum(counts),
                charged_cost_micro=counts[0] * self.input_rate_micro
                + counts[1] * self.output_rate_micro,
            )
        else:
            r["status"] = "usage_unknown_reserved_in_full"
            self.stopped = "missing_or_invalid_usage"
        self.transport_streak = (
            self.transport_streak + 1 if reply.error in {"timeout", "transport_error"} else 0
        )
        if self.transport_streak >= 5:
            self.stopped = "five_consecutive_transport_failures"


def require_live():
    # Unconditional: no config switch, no credential lookup, no accidental free-tier call.
    raise RuntimeError("Live execution is not implemented or authorized; offline fake only")
