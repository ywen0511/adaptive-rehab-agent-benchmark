"""Lossless Track-A visit notes and conventional float64 vector observations."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict

from .environment import Record

SCALARS = (
    "task_code",
    "visit",
    "horizon",
    "gap_days",
    "elapsed_days",
    "dose_unit",
    "initial_budget_units",
    "remaining_budget_units",
)
LABELS = (
    "Task code",
    "Current visit index (zero-based)",
    "Planned number of visits",
    "Days since the previous visit",
    "Days since the first visit",
    "Dose per budget unit",
    "Initial dose budget in units",
    "Remaining dose budget in units",
    "Allowed dose levels in units",
    "Feasible dose flags",
    "Completed visit history [visit index, gap days, normalized dose, observed reps/second]",
    "History row present flags (false means padding)",
)
FIELDS = SCALARS + ("action_units", "action_mask", "history", "padding_mask")


def canonical_hash(record: Record) -> str:
    """Runner-only provenance: never supplied to an evaluated policy."""
    payload = json.dumps(asdict(record), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def render_vector(record: Record) -> dict:
    names = list(SCALARS)
    values = [float(getattr(record, key)) for key in SCALARS]
    for i, units in enumerate(record.action_units):
        names.append(f"action_units_{i}")
        values.append(float(units))
    for i, row in enumerate(record.history):
        for j, key in enumerate(("visit", "gap_days", "dose", "outcome")):
            names.append(f"history_{i}_{key}")
            values.append(float(row[j]))
    return {
        "schema_version": "vector_observation_v1",
        "values": values,
        "feature_names": names,
        "padding_mask": list(record.padding_mask),
        "action_mask": list(record.action_mask),
    }


def render_language(record: Record) -> dict:
    lines = ["Rehabilitation simulation visit note. Only completed visits are recorded below."]
    for label, field in zip(LABELS, FIELDS):
        lines.append(f"{label}: {json.dumps(getattr(record, field), allow_nan=False)}")
    lines.append("Choose one feasible dose level multiplied by dose per budget unit.")
    return {
        "schema_version": "language_observation_v1",
        "track": "A_information_parity",
        "template_version": "lossless_visit_note_v1",
        "text": "\n".join(lines),
    }


def _validated_record(values: dict) -> Record:
    for field in (
        "task_code",
        "visit",
        "horizon",
        "initial_budget_units",
        "remaining_budget_units",
    ):
        number = values[field]
        if type(number) not in (int, float) or not math.isfinite(number) or number != int(number):
            raise ValueError(f"Invalid integer field {field}")
        values[field] = int(number)
    units = values["action_units"]
    if any(type(u) not in (int, float) or not math.isfinite(u) or u != int(u) for u in units):
        raise ValueError("Action units must be integral")
    values["action_units"] = tuple(int(u) for u in units)
    for field in ("action_mask", "padding_mask"):
        if any(type(v) is not bool for v in values[field]):
            raise ValueError("Invalid boolean mask")
        values[field] = tuple(values[field])
    history = values["history"]
    if any(
        len(row) != 4 or any(type(v) not in (float, int) or not math.isfinite(v) for v in row)
        for row in history
    ):
        raise ValueError("Invalid history")
    values["history"] = tuple(tuple(float(v) for v in row) for row in history)
    for field in ("gap_days", "elapsed_days", "dose_unit"):
        v = values[field]
        if type(v) not in (float, int) or not math.isfinite(v) or v < 0:
            raise ValueError("Invalid time/dose unit")
        values[field] = float(v)
    record = Record(**values)
    if len(record.history) != len(record.padding_mask) or len(record.action_units) != len(
        record.action_mask
    ):
        raise ValueError("Mask length mismatch")
    return record


def parse_vector(view: dict) -> Record:
    if view["schema_version"] != "vector_observation_v1":
        raise ValueError("Unsupported vector schema")
    count = len(view["action_mask"])
    history_n = len(view["padding_mask"])
    values = view["values"]
    if len(values) != len(SCALARS) + count + 4 * history_n:
        raise ValueError("Vector length mismatch")
    record = _validated_record(
        {
            **dict(zip(SCALARS, values[: len(SCALARS)])),
            "action_units": values[len(SCALARS) : len(SCALARS) + count],
            "action_mask": view["action_mask"],
            "padding_mask": view["padding_mask"],
            "history": [
                values[len(SCALARS) + count + 4 * i : len(SCALARS) + count + 4 * i + 4]
                for i in range(history_n)
            ],
        }
    )
    if view["feature_names"] != render_vector(record)["feature_names"]:
        raise ValueError("Vector feature order mismatch")
    return record


def parse_language(view: dict) -> Record:
    if (
        view["schema_version"] != "language_observation_v1"
        or view["template_version"] != "lossless_visit_note_v1"
        or view["track"] != "A_information_parity"
    ):
        raise ValueError("Unsupported language schema/template")
    lines = view["text"].splitlines()
    if len(lines) != len(FIELDS) + 2:
        raise ValueError("Incomplete or extra language fields")
    values = {}
    for label, field, line in zip(LABELS, FIELDS, lines[1:-1]):
        prefix = f"{label}: "
        if not line.startswith(prefix):
            raise ValueError("Language field order mismatch")
        values[field] = json.loads(line[len(prefix) :])
    record = _validated_record(values)
    if view["text"] != render_language(record)["text"]:
        raise ValueError("Noncanonical or modified Track-A note")
    return record


def render(record: Record, representation: str) -> dict:
    if representation == "vector":
        return render_vector(record)
    if representation == "language_track_a":
        return render_language(record)
    raise ValueError("Only vector and controlled Track A are implemented")


def decode(view: dict, representation: str) -> Record:
    if representation == "vector":
        return parse_vector(view)
    if representation == "language_track_a":
        return parse_language(view)
    raise ValueError("Unsupported representation")
