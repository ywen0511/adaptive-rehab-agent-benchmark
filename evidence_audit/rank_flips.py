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


def cluster_totals(vec: np.ndarray, cluster_of: list[int], n_clusters: int):
    """Per-cluster sums and counts, so resampling never has to truncate to a common width."""
    sums = np.zeros(n_clusters)
    counts = np.zeros(n_clusters)
    np.add.at(sums, cluster_of, vec)
    np.add.at(counts, cluster_of, 1.0)
    return sums, counts


def _bootstrap_means(sums: np.ndarray, counts: np.ndarray, draw: np.ndarray) -> np.ndarray:
    """Record-weighted bootstrap means over resampled patient clusters.

    The previous implementation drew variable-length record lists and truncated them to the
    shortest, which silently discards records whenever clusters differ in size. Resampling whole
    clusters and dividing summed values by summed counts is exact for unequal cluster sizes and
    reproduces the record-weighted point estimate, which is what the tables report. A
    patient-weighted estimand (the unweighted mean of cluster means) would answer a different
    question and is not used here.
    """
    return sums[draw].sum(axis=1) / counts[draw].sum(axis=1)


def flip_signs(delta1: float, delta2: float, tol: float):
    """Signs under the declared tie tolerance, and whether they are strictly opposite.

    A reversal requires both gaps to be non-tied and to have opposite signs. Comparing raw
    `sign(a) != sign(b)` counts a tie against a non-tie as a reversal, which inflates the rate.
    """
    s1 = 0 if abs(delta1) <= tol else (1 if delta1 > 0 else -1)
    s2 = 0 if abs(delta2) <= tol else (1 if delta2 > 0 else -1)
    return s1, s2, int(s1 != 0 and s2 != 0 and s1 != s2)


def analyse(records_csv: Path, out_dir: Path, replicates: int = 2000, seed: int = 20260920):
    losses, valid, default_loss, cluster = load(records_csv)
    recs_all = sorted(cluster)
    by_cluster = defaultdict(list)
    for r in recs_all:
        by_cluster[cluster[r]].append(r)
    clusters = sorted(by_cluster)
    rng = np.random.default_rng(seed)
    pos = {r: i for i, r in enumerate(recs_all)}
    cluster_index = {c: i for i, c in enumerate(clusters)}
    cluster_of = [cluster_index[cluster[r]] for r in recs_all]
    # One resample plan of whole patients, reused for every contrast so differences stay paired
    # across models, defaults and conditions. No truncation: unequal cluster sizes are handled by
    # summing values and counts over the drawn clusters.
    draw = rng.integers(0, len(clusters), size=(replicates, len(clusters)))

    conditions = sorted({k[:3] for k in losses})
    models = sorted({k[3] for k in losses})
    defaults = sorted({k[4] for k in losses})

    # Precompute the bootstrap distribution of each (cell, model, default) mean exactly once.
    # Every contrast below is then arithmetic on these shared draws, which keeps the pairing and
    # makes the full 2,000-replicate analysis tractable in one short job.
    series, boot, incomplete = {}, {}, []
    for key, d in losses.items():
        if len(d) != len(recs_all):
            # A cell missing records cannot be compared on the common panel; record it rather
            # than skipping silently.
            incomplete.append({"key": "/".join(map(str, key)), "records": len(d),
                               "expected": len(recs_all)})
            continue
        vec = np.array([d[r] for r in recs_all], dtype=float)
        series[key] = vec
        sums, counts = cluster_totals(vec, cluster_of, len(clusters))
        boot[key] = _bootstrap_means(sums, counts, draw)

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
                    s1, s2, flipped = flip_signs(delta1, delta2, tol)
                    ties[tol] = int(s1 == 0 or s2 == 0)
                    flips[tol] = flipped
                # Paired bootstrap of the two gaps, from the shared resample plan.
                b1 = boot[keys[0]] - boot[keys[1]]
                b2 = boot[keys[2]] - boot[keys[3]]
                ok = ~(np.isnan(b1) | np.isnan(b2))
                # Strictly opposite nonzero signs under the same tolerance as the point estimate,
                # so a tie versus a non-tie is not counted as a reversal.
                s1b = np.where(np.abs(b1) <= TIE_PRIMARY, 0, np.sign(b1))
                s2b = np.where(np.abs(b2) <= TIE_PRIMARY, 0, np.sign(b2))
                strict = (s1b != 0) & (s2b != 0) & (s1b != s2b)
                tied_rep = int(((s1b == 0) | (s2b == 0))[ok].sum())
                sign_flip_rate = float(strict[ok].mean()) if ok.any() else math.nan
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
                    "bootstrap_strict_reversal_rate": sign_flip_rate,
                    "bootstrap_tied_replicates": tied_rep,
                    "bootstrap_effective_replicates": int(ok.sum()),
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
                      "paired": True, "estimand": "record_weighted",
                      "unequal_cluster_sizes": "handled by summing values and counts per drawn "
                                               "cluster; no truncation",
                      "reversal_rule": "strictly opposite nonzero signs under the primary tie "
                                       "tolerance"},
        "incomplete_cells_excluded": incomplete,
        "multiplicity_note": ("Bootstrap reversal frequencies are per-contrast and are NOT "
                              "multiplicity-controlled significance claims across the 2,592 "
                              "overlapping contrasts."),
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
