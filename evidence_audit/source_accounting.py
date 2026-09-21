"""B3: executed-action source accounting and independent identity verification.

Two things are checked here, neither of which calls `harness_attr.score`.

1. **Two-source identity (no repair).** measured = E[1_valid L_model] + E[1_invalid L_default],
   recomputed from raw per-record components rather than from the stored `executed` column.

2. **Three-source identity (with repair).** With a repair turn the executed action comes from one
   of three mutually exclusive sources -- the first model action, the repaired model action, or the
   terminal fallback. The two-source identity does not apply, and the reviewed analysis never
   stated the three-source version. We verify it and report each source's share with its own
   denominator, keeping failed and missing records inside the denominators.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np


def analyse(records_csv: Path, production_summary: Path, out_dir: Path):
    cells = defaultdict(list)
    with open(records_csv) as fh:
        for r in csv.DictReader(fh):
            key = (r["model_id"], r["condition"], r["protocol"], r["default"], r["agent"], r["view"])
            cells[key].append(r)

    rows, worst_two, worst_three = [], 0.0, 0.0
    for key, g in sorted(cells.items()):
        model, condition, protocol, dk, agent, view = key
        n = len(g)
        valid = np.array([int(r["first_valid"]) for r in g])
        lmodel = np.array([float(r["model_conditional_regret"])
                           if r["model_conditional_regret"] not in ("", "nan") else math.nan
                           for r in g])
        ldef = np.array([float(r["default_conditional_regret"]) for r in g])
        rvalid = np.array([int(r["repair_valid"]) for r in g])
        lrep = np.array([float(r["repair_conditional_regret"])
                         if r["repair_conditional_regret"] not in ("", "nan") else math.nan
                         for r in g])
        executed = np.array([float(r["executed_conditional_regret"]) for r in g])
        src = [r["executed_source"] for r in g]

        measured = float(executed.mean())
        # Source masks, mutually exclusive and exhaustive by construction.
        m_model = valid == 1
        m_repair = (valid == 0) & (rvalid == 1) if protocol != "no_repair" else np.zeros(n, bool)
        m_fallback = ~(m_model | m_repair)
        shares = {"model_first": float(m_model.mean()), "repair": float(m_repair.mean()),
                  "terminal_fallback": float(m_fallback.mean())}
        # Agreement between the recomputed masks and the stored source labels.
        label_match = float(np.mean([(s == "model" and m_model[i]) or
                                     (s == "repair" and m_repair[i]) or
                                     (s == "default" and m_fallback[i])
                                     for i, s in enumerate(src)]))

        contrib_model = float(np.nansum(np.where(m_model, lmodel, 0.0)) / n)
        contrib_repair = float(np.nansum(np.where(m_repair, lrep, 0.0)) / n)
        contrib_fallback = float(np.sum(np.where(m_fallback, ldef, 0.0)) / n)
        three_sum = contrib_model + contrib_repair + contrib_fallback
        three_err = abs(three_sum - measured)
        worst_three = max(worst_three, three_err)

        if protocol == "no_repair":
            v = float(valid.mean())
            vo = float(np.nanmean(lmodel[m_model])) if m_model.any() else math.nan
            fb = float(ldef[~m_model].mean()) if (~m_model).any() else math.nan
            two = (v * vo + (1 - v) * fb) if (m_model.any() and (~m_model).any()) else math.nan
            two_err = abs(two - measured) if not math.isnan(two) else math.nan
            if not math.isnan(two_err):
                worst_two = max(worst_two, two_err)
        else:
            v, vo, fb, two, two_err = float(valid.mean()), math.nan, math.nan, math.nan, math.nan

        rows.append({
            "model_id": model, "condition": condition, "protocol": protocol, "default": dk,
            "agent": agent, "view": view, "records": n,
            "valid_rate": v,
            "share_model_first": shares["model_first"], "share_repair": shares["repair"],
            "share_terminal_fallback": shares["terminal_fallback"],
            "source_label_agreement": label_match,
            "measured_regret": measured,
            "contrib_model_first": contrib_model, "contrib_repair": contrib_repair,
            "contrib_terminal_fallback": contrib_fallback,
            "three_source_sum": three_sum, "three_source_abs_error": three_err,
            "valid_only_regret": vo if not math.isnan(vo) else "NA",
            "fallback_on_invalid_regret": fb if not math.isnan(fb) else "NA",
            "two_source_identity": two if not math.isnan(two) else "NA",
            "two_source_abs_error": two_err if not math.isnan(two_err) else "NA",
        })

    # Independent cross-check against the production summary, without importing its code.
    prod = {}
    if production_summary.exists():
        with open(production_summary) as fh:
            for r in csv.DictReader(fh):
                prod[(r["model_id"], r["condition"], r["protocol"], r["default"], r["agent"],
                      r["view"])] = float(r["measured_regret"])
    deltas = []
    for row in rows:
        k = (row["model_id"], row["condition"], row["protocol"], row["default"], row["agent"],
             row["view"])
        if k in prod:
            deltas.append(abs(prod[k] - row["measured_regret"]))

    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "source_accounting.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    summary = {
        "cells": len(rows),
        "two_source_max_abs_error_no_repair": worst_two,
        "three_source_max_abs_error_all_protocols": worst_three,
        "source_label_agreement_min": min(r["source_label_agreement"] for r in rows),
        "independent_vs_production_measured_max_abs_diff": (max(deltas) if deltas else None),
        "independent_vs_production_cells_compared": len(deltas),
        "note": ("Recomputed from raw per-record components without calling harness_attr.score. "
                 "The two-source identity is only asserted for the no-repair protocol; repair "
                 "cells are checked against the three-source decomposition."),
    }
    (out_dir / "source_accounting_summary.json").write_text(json.dumps(summary, indent=1,
                                                                      sort_keys=True))
    print(json.dumps(summary, indent=1, sort_keys=True))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--production-summary", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    analyse(a.records, a.production_summary, a.out)


if __name__ == "__main__":
    main()
