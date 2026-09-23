"""Complete metric joins: missing/nonfinite values are failures, never agreement."""

from __future__ import annotations

import csv
import math

METRICS = {
    "expected_utility": 1e-9,
    "regret": 1e-9,
    "realized_utility": 1e-9,
    "fallback_steps": 0,
    "input_tokens": 0,
    "output_tokens": 0,
}


def finite(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("finite numeric value required")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("finite numeric value required")
    return result


def compare_metrics(path, recomputed, fields=None):
    fields = METRICS if fields is None else fields
    problems, exported = [], {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            try:
                idx = int(row["episode_index"])
                key = (idx, row["system"])
                if key in exported:
                    raise ValueError("duplicate metric identity")
                exported[key] = row
            except (KeyError, TypeError, ValueError):
                problems.append("invalid or duplicate metric identity")
    ours = {(r["episode_index"], r["system"]): r for r in recomputed}
    if len(ours) != len(recomputed) or not ours:
        problems.append("empty or duplicate recomputed metrics")
    relevant = {k for k in exported if k[1].startswith("llm/")}
    if set(ours) != relevant:
        problems.append("metric identity sets differ")
    comparisons = 0
    for key, calculated in ours.items():
        row = exported.get(key, {})
        for field, tolerance in fields.items():
            try:
                got, want = finite(calculated[field]), finite(row[field])
                if tolerance == 0 and (
                    got < 0 or want < 0 or not got.is_integer() or not want.is_integer()
                ):
                    raise ValueError("nonnegative integer count required")
                comparisons += 1
                if abs(got - want) > tolerance:
                    problems.append(f"metric mismatch: {field}")
            except (KeyError, TypeError, ValueError, OverflowError):
                problems.append(f"missing/invalid metric: {field}")
    return {
        "pass": not problems,
        "recomputed": len(ours),
        "exported_llm_rows": len(relevant),
        "compared_fields": comparisons,
        "field_mismatches": len(problems),
        "examples": problems[:5],
    }
