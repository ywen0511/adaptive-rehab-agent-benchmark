"""B1: fallback-dependent rank changes measured on the ACTUAL implemented defaults.

The superseded analysis solved an affine threshold for a hypothetical default whose conditional
regret is constant on failure states, then asked whether that threshold fell inside a range built
from *all-state* default means. Those are different conditionings, so the resulting proportion is
not interpretable. This module replaces it with a direct measurement that needs no idealisation:
hold the state panel and the model outputs fixed, score every actually implemented default, and
count the model pairs whose ordering genuinely changes between two real defaults.

For the no-repair protocol the executed loss has two sources, so for model i and default d

    R_i(d) = mean_r [ valid_{i,r} * L(model action_{i,r}) + (1 - valid_{i,r}) * L(default_d(r)) ].

Uncertainty is a paired cluster bootstrap over patients: a patient's visits are resampled together
and every model, default and record for that patient moves with it, so the pairing that makes the
contrast meaningful is preserved.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

TIE_PRIMARY = 1e-10
TIE_SENSITIVITY = (1e-8, 1e-6)


def load(records_csv: Path, protocol: str = "no_repair"):
    """Per-record executed losses, keyed so the panel can be held fixed across defaults."""
    losses = defaultdict(dict)      # (cond, agent, view, model, default) -> {record: executed loss}
    cluster = {}                    # record -> patient cluster
    valid = defaultdict(dict)       # (cond, agent, view, model) -> {record: 0/1}
    default_loss = defaultdict(dict)  # (cond, agent, view, default) -> {record: default loss}
    with open(records_csv) as fh:
        for r in csv.DictReader(fh):
            if r["protocol"] != protocol:
                continue
            rec = int(r["record"])
            cluster[rec] = r["patient_cluster"]
            ckey = (r["condition"], r["agent"], r["view"])
            v = int(r["first_valid"])
            valid[ckey + (r["model_id"],)][rec] = v
            dl = float(r["default_conditional_regret"])
            default_loss[ckey + (r["default"],)][rec] = dl
            ml = r["model_conditional_regret"]
            ml = float(ml) if ml not in ("", "nan") else math.nan
            # Recompute the executed loss from its components rather than trusting the stored
            # column, so this analysis is independent of the production scorer.
            losses[ckey + (r["model_id"], r["default"])][rec] = ml if v else dl
    return losses, valid, default_loss, cluster


def _mean(d, recs):
    return float(np.mean([d[r] for r in recs]))


def _bootstrap_means(vec: np.ndarray, draw_index: np.ndarray) -> np.ndarray:
    """Bootstrap means for one series, given a shared (replicates, n) index matrix."""
    return vec[draw_index].mean(axis=1)


def analyse(records_csv: Path, out_dir: Path, replicates: int = 2000, seed: int = 20260920):
    losses, valid, default_loss, cluster = load(records_csv)
    recs_all = sorted(cluster)
    by_cluster = defaultdict(list)
    for r in recs_all:
        by_cluster[cluster[r]].append(r)
    clusters = sorted(by_cluster)
    rng = np.random.default_rng(seed)
    pos = {r: i for i, r in enumerate(recs_all)}
    # One resample plan, reused for every contrast, so differences stay paired across models,
    # defaults and conditions. Patients are resampled whole; the record count per replicate can
    # vary if clusters differ in size, so the index matrix is built to a common width by
    # construction (every patient here contributes the same number of visits).
    draw_rows = []
    for _ in range(replicates):
        picked = rng.integers(0, len(clusters), len(clusters))
        idx = [pos[r] for i in picked for r in by_cluster[clusters[i]]]
        draw_rows.append(idx)
    width = min(len(r) for r in draw_rows)
    draw_index = np.array([r[:width] for r in draw_rows], dtype=np.int64)

    conditions = sorted({k[:3] for k in losses})
    models = sorted({k[3] for k in losses})
    defaults = sorted({k[4] for k in losses})

    # Precompute the bootstrap distribution of each (cell, model, default) mean exactly once.
    # Every contrast below is then arithmetic on these shared draws, which keeps the pairing and
    # makes the full 2,000-replicate analysis tractable in one short job.
    series, boot = {}, {}
    for key, d in losses.items():
        if len(d) != len(recs_all):
            continue
        vec = np.array([d[r] for r in recs_all], dtype=float)
        series[key] = vec
        boot[key] = _bootstrap_means(vec, draw_index)

    rows, summary_counts = [], defaultdict(set)
    per_condition_instances = 0
    for ckey in conditions:
        have = [m for m in models if all((ckey + (m, d)) in losses for d in defaults)]
        for d1, d2 in itertools.combinations(defaults, 2):
            for mi, mj in itertools.combinations(have, 2):
                keys = [ckey + (mi, d1), ckey + (mj, d1), ckey + (mi, d2), ckey + (mj, d2)]
                if not all(k in series for k in keys):
                    continue
                per_condition_instances += 1
                recs = recs_all
                delta1 = float(series[keys[0]].mean() - series[keys[1]].mean())
                delta2 = float(series[keys[2]].mean() - series[keys[3]].mean())
                flips, ties = {}, {}
                for tol in (TIE_PRIMARY,) + TIE_SENSITIVITY:
                    s1 = 0 if abs(delta1) <= tol else (1 if delta1 > 0 else -1)
                    s2 = 0 if abs(delta2) <= tol else (1 if delta2 > 0 else -1)
                    ties[tol] = int(s1 == 0 or s2 == 0)
                    flips[tol] = int(s1 != 0 and s2 != 0 and s1 != s2)
                # Paired bootstrap of the two gaps, from the shared resample plan.
                b1 = boot[keys[0]] - boot[keys[1]]
                b2 = boot[keys[2]] - boot[keys[3]]
                ok = ~(np.isnan(b1) | np.isnan(b2))
                sign_flip_rate = (float(np.mean(np.sign(b1[ok]) != np.sign(b2[ok])))
                                  if ok.any() else math.nan)
                if flips[TIE_PRIMARY]:
                    summary_counts[ckey].add((mi, mj))
                rows.append({
                    "condition": ckey[0], "agent": ckey[1], "view": ckey[2],
                    "model_a": mi, "model_b": mj, "default_1": d1, "default_2": d2,
                    "records": len(recs), "patient_clusters": len(clusters),
                    "gap_default_1": delta1, "gap_default_2": delta2,
                    "gap_1_ci_lo": float(np.nanquantile(b1, 0.025)),
                    "gap_1_ci_hi": float(np.nanquantile(b1, 0.975)),
                    "gap_2_ci_lo": float(np.nanquantile(b2, 0.025)),
                    "gap_2_ci_hi": float(np.nanquantile(b2, 0.975)),
                    "observed_flip": flips[TIE_PRIMARY],
                    "tie_at_primary_tolerance": ties[TIE_PRIMARY],
                    "observed_flip_tol_1e8": flips[1e-8], "observed_flip_tol_1e6": flips[1e-6],
                    "bootstrap_sign_disagreement_rate": sign_flip_rate,
                    "uncertainty_qualified_flip": int(flips[TIE_PRIMARY] and
                                                      not math.isnan(sign_flip_rate) and
                                                      sign_flip_rate >= 0.95)})
    out_dir.mkdir(parents=True, exist_ok=True)
    if not rows:
        # No model carries the full set of defaults, so no contrast is computable. Write a status
        # artefact rather than an empty file that could be mistaken for "no flips found".
        (out_dir / "rank_flip_observed.csv").write_text(
            "status\nno_contrasts_computable: no model was scored under every default\n")
        (out_dir / "rank_flip_summary.json").write_text(json.dumps(
            {"status": "no_contrasts_computable", "contrast_rows": 0,
             "reason": "no model was scored under every implemented default"}, indent=1))
        print(json.dumps({"status": "no_contrasts_computable"}))
        return {"status": "no_contrasts_computable", "contrast_rows": 0}
    with open(out_dir / "rank_flip_observed.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    pairs_total = {c: set() for c in summary_counts} or {}
    for ckey in conditions:
        have = [m for m in models if all((ckey + (m, d)) in losses for d in defaults)]
        pairs_total[ckey] = set(itertools.combinations(have, 2))
    summary = {
        "denominator_note": ("A row is one (condition, agent, view, model pair, default pair) "
                             "contrast. Rows overlap in models, records and patients and are NOT "
                             "independent replications."),
        "panel": {"records": len(recs_all), "patient_clusters": len(clusters),
                  "models": len(models), "defaults": len(defaults),
                  "conditions_agent_view_cells": len(conditions)},
        "contrast_rows": len(rows),
        "rows_with_observed_flip": sum(r["observed_flip"] for r in rows),
        "rows_with_tie_at_primary_tolerance": sum(r["tie_at_primary_tolerance"] for r in rows),
        "rows_with_uncertainty_qualified_flip": sum(r["uncertainty_qualified_flip"] for r in rows),
        "unique_model_pairs_with_a_flip_in_some_cell":
            len(set().union(*summary_counts.values())) if summary_counts else 0,
        "unique_model_pairs_available": len(set().union(*pairs_total.values())) if pairs_total else 0,
        "per_cell_unique_pairs_with_flip": {"/".join(k): len(v) for k, v in
                                            sorted(summary_counts.items())},
        "per_cell_unique_pairs_available": {"/".join(k): len(v) for k, v in sorted(pairs_total.items())},
        "tie_tolerance": {"primary": TIE_PRIMARY, "sensitivity": list(TIE_SENSITIVITY)},
        "bootstrap": {"replicates": replicates, "seed": seed, "unit": "patient_cluster",
                      "paired": True},
    }
    (out_dir / "rank_flip_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True))
    print(json.dumps(summary, indent=1, sort_keys=True))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--replicates", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20260920)
    a = ap.parse_args(argv)
    analyse(a.records, a.out, a.replicates, a.seed)


if __name__ == "__main__":
    main()
