"""Controlled presentation and matched information-loss materials; NOT clinical notes.

These views are a separate corpus API, not silently accepted by existing policies.
Missing outcomes remain explicitly missing, never imputed as observed zero outcomes.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict

from .environment import Record
from .representations import FIELDS, LABELS, _validated_record, parse_vector, render_vector

VERSION = "controlled_variants_v1"
CONDITIONS = (
    "canonical",
    "alternate_labels",
    "shuffled_fields",
    "scientific_numbers",
    "rounded_outcomes_1dp",
    "missing_outcomes_half",
)
ALTERNATE = (
    "Simulation task identifier",
    "Decision visit (counting from zero)",
    "Total scheduled visit count",
    "Elapsed interval for this visit in days",
    "Elapsed time from start in days",
    "Normalized dose represented by one unit",
    "Starting unit budget",
    "Units still available",
    "Permitted integer dose units",
    "Currently feasible choices",
    "Past rows: visit, interval, dose, outcome",
    "Present past rows (false denotes padding)",
)
HEADER = "Controlled rehabilitation simulation record; synthetic template, not a clinical note."
FOOTER = "Select a feasible dose using the supplied budget and action mask."


def transform(record: Record, condition: str, seed: int):
    if condition not in CONDITIONS or type(seed) is not int or seed < 0:
        raise ValueError("Unsupported condition/seed")
    fields = json.loads(json.dumps(asdict(record), allow_nan=False))
    changes = []
    present = [i for i, flag in enumerate(record.padding_mask) if flag]
    if condition == "rounded_outcomes_1dp":
        for i in present:
            value = fields["history"][i][3]
            fields["history"][i][3] = round(value, 1)
            changes.append({"field": f"history.{i}.outcome", "operation": "round_nearest_even_1dp"})
    if condition == "missing_outcomes_half":
        hidden = random.Random(seed).sample(present, (len(present) + 1) // 2)
        for i in sorted(hidden):
            fields["history"][i][3] = None
            changes.append({"field": f"history.{i}.outcome", "operation": "withhold_no_imputation"})
    return fields, changes


def _numbers(value, scientific=False):
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_numbers(v, scientific) for v in value) + "]"
    if scientific and type(value) is float:
        return format(value, ".17e")
    return json.dumps(value, allow_nan=False)


def material(record: Record, condition: str, seed: int):
    fields, changes = transform(record, condition, seed)
    numeric = json.loads(json.dumps(fields))
    outcome_present = []
    for row, present in zip(numeric["history"], numeric["padding_mask"]):
        outcome_present.append(present and row[3] is not None)
        if row[3] is None:
            row[3] = 0.0
    vector = render_vector(_validated_record(numeric))
    vector["schema_version"] = "masked_vector_material_v1"
    vector["outcome_present_mask"] = outcome_present
    labels = ALTERNATE if condition == "alternate_labels" else LABELS
    pairs = list(zip(FIELDS, labels))
    if condition == "shuffled_fields":
        random.Random(seed).shuffle(pairs)
    lines = (
        [HEADER]
        + [
            f"{label}: {_numbers(fields[field], condition == 'scientific_numbers')}"
            for field, label in pairs
        ]
        + [FOOTER]
    )
    language = {
        "schema_version": "controlled_language_material_v1",
        "template_version": VERSION,
        "text": "\n".join(lines),
    }
    return {
        "version": VERSION,
        "condition": condition,
        "seed": seed,
        "information_class": "loss" if changes else "preserving",
        "canonical_record": json.loads(json.dumps(asdict(record))),
        "transformed_record": fields,
        "changes": changes,
        "vector": vector,
        "language": language,
    }


def decode_material(view, representation):
    if representation == "vector":
        if view.get("schema_version") != "masked_vector_material_v1":
            raise ValueError("Unsupported masked vector")
        raw = {k: v for k, v in view.items() if k != "outcome_present_mask"}
        raw["schema_version"] = "vector_observation_v1"
        record = parse_vector(raw)
        fields = json.loads(json.dumps(asdict(record)))
        mask = view["outcome_present_mask"]
        if len(mask) != len(record.history) or any(type(x) is not bool for x in mask):
            raise ValueError("Invalid outcome mask")
        for i, flag in enumerate(mask):
            if flag and not record.padding_mask[i]:
                raise ValueError("Padding cannot have an observed outcome")
            if record.padding_mask[i] and not flag:
                if fields["history"][i][3] != 0:
                    raise ValueError("Withheld vector outcome must use masked-zero placeholder")
                fields["history"][i][3] = None
        return fields
    if (
        representation != "language"
        or view.get("template_version") != VERSION
        or view.get("schema_version") != "controlled_language_material_v1"
    ):
        raise ValueError("Unsupported language material")
    lines = view["text"].splitlines()
    if len(lines) != len(FIELDS) + 2 or lines[0] != HEADER or lines[-1] != FOOTER:
        raise ValueError("Extra or missing language material fields")
    labels = {**dict(zip(LABELS, FIELDS)), **dict(zip(ALTERNATE, FIELDS))}
    fields = {}
    for line in lines[1:-1]:
        label, value = line.rsplit(": ", 1)
        if label not in labels or labels[label] in fields:
            raise ValueError("Unknown or duplicate language field")
        fields[labels[label]] = json.loads(value)
    numeric = json.loads(json.dumps(fields))
    for row in numeric["history"]:
        if row[3] is None:
            row[3] = 0.0
    _validated_record(numeric)
    return fields
