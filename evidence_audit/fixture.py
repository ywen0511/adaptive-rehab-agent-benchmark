"""A tiny synthetic panel for software validation.

Outputs produced from this fixture are **software validation, not research findings**. It exists so
the audit's analysis path can be exercised end to end without any private input, and so the
regression tests have a hand-checkable panel whose answers are known by construction.
"""

from __future__ import annotations

import csv
from pathlib import Path

FIELDS = ["model_id", "condition", "protocol", "default", "record", "patient_cluster", "split",
          "visit", "agent", "view", "first_valid", "first_taxonomy", "model_conditional_regret",
          "default_conditional_regret", "repair_valid", "repair_conditional_regret",
          "executed_source", "executed_conditional_regret", "first_equals_tool",
          "reasoning_chars", "tokens"]


def row(model, record, cluster, valid, lmodel, ldefault, default="uniform",
        condition="nolist_free", protocol="no_repair", repair_valid=0, lrepair="",
        agent="direct", view="json"):
    if valid:
        src, executed = "model", lmodel
    elif repair_valid:
        src, executed = "repair", lrepair
    else:
        src, executed = "default", ldefault
    return {"model_id": model, "condition": condition, "protocol": protocol, "default": default,
            "record": record, "patient_cluster": cluster, "split": "test", "visit": record % 4,
            "agent": agent, "view": view, "first_valid": int(valid),
            "first_taxonomy": "valid" if valid else "off_grid:other_value",
            "model_conditional_regret": lmodel if valid else "",
            "default_conditional_regret": ldefault,
            "repair_valid": int(repair_valid),
            "repair_conditional_regret": lrepair if repair_valid else "",
            "executed_source": src, "executed_conditional_regret": executed,
            "first_equals_tool": 0, "reasoning_chars": 0, "tokens": 10}


def selection_panel():
    """Two models, eight records, four patients.

    `easy_only` parses only on the four easy records (loss 0.1) and nothing else. `broad` parses
    everywhere, scoring 0.1 on the easy records and 0.5 on the hard ones. The conditional
    valid-only mean therefore favours `easy_only` (0.10 vs 0.30) while `broad` is at least as good
    as `easy_only` on every record it is measured on and strictly better on the full panel once
    the fallback's loss on the hard records (0.9) is counted.
    """
    rows = []
    for rec in range(8):
        cluster = f"p{rec // 2}"
        easy = rec < 4
        ldef = 0.2 if easy else 0.9
        rows.append(row("easy_only", rec, cluster, valid=easy, lmodel=0.1 if easy else "",
                        ldefault=ldef))
        rows.append(row("broad", rec, cluster, valid=True, lmodel=0.1 if easy else 0.5,
                        ldefault=ldef))
    return rows


def two_default_panel():
    """One pair of models whose ordering reverses between two real defaults.

    `a` is valid on every record with loss 0.30. `b` is valid on half with loss 0.10 and relies on
    the fallback for the rest, so its measured score moves with the fallback while `a`'s does not.
    Under `cheap` (loss 0.10) b scores 0.10 and beats a; under `dear` (loss 0.90) b scores 0.50 and
    loses to a. The flip is exact and hand-checkable.
    """
    rows = []
    for rec in range(8):
        cluster = f"p{rec // 2}"
        for dk, ldef in (("cheap", 0.10), ("dear", 0.90)):
            rows.append(row("a", rec, cluster, valid=True, lmodel=0.30, ldefault=ldef, default=dk))
            rows.append(row("b", rec, cluster, valid=(rec % 2 == 0), lmodel=0.10,
                            ldefault=ldef, default=dk))
    return rows


def heterogeneous_panel():
    """Clusters that differ from one another, so a cluster bootstrap has non-zero variance.

    Patients p0 and p1 are records on which model `b` parses; p2 and p3 are records on which it does
    not. Cluster means therefore differ, which is the condition under which resampling whole
    patients actually carries information -- and the condition under which treating duplicated
    records as new patients would visibly and wrongly narrow the interval.
    """
    rows = []
    for rec in range(8):
        cluster = f"p{rec // 2}"
        b_valid = rec < 4
        # The fallback loss differs from b's own loss under BOTH defaults, so b's executed series
        # varies across patients and the cluster bootstrap has non-zero variance in each contrast.
        for dk, ldef in (("cheap", 0.02), ("dear", 0.90)):
            rows.append(row("a", rec, cluster, valid=True, lmodel=0.30, ldefault=ldef, default=dk))
            rows.append(row("b", rec, cluster, valid=b_valid, lmodel=0.10, ldefault=ldef,
                            default=dk))
    return rows


def repair_panel():
    """Three executed-action sources present, including a failed repair."""
    rows = []
    for rec in range(6):
        cluster = f"p{rec // 2}"
        if rec % 3 == 0:            # first action valid
            rows.append(row("m", rec, cluster, True, 0.2, 0.7, protocol="generic_repair"))
        elif rec % 3 == 1:          # repaired
            rows.append(row("m", rec, cluster, False, "", 0.7, protocol="generic_repair",
                            repair_valid=1, lrepair=0.4))
        else:                       # repair failed, terminal fallback
            rows.append(row("m", rec, cluster, False, "", 0.7, protocol="generic_repair"))
    return rows


def degenerate_panel():
    """One model valid nowhere (v=0) and one valid everywhere (v=1)."""
    rows = []
    for rec in range(4):
        cluster = f"p{rec // 2}"
        rows.append(row("never", rec, cluster, valid=False, lmodel="", ldefault=0.5))
        rows.append(row("always", rec, cluster, valid=True, lmodel=0.25, ldefault=0.5))
    return rows


def write(rows, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return path
