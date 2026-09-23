"""Sensitivity estimators; historical two_stage results are not overwritten.

world_cluster conditions on observed run effects and treats worlds as independent
clusters. crossed_run additionally resamples whole model/floor runs independently:
an exploratory sensitivity diagnostic, not calibrated population inference with R=2.
"""

from __future__ import annotations

import numpy as np


def interval(
    model, floor, tasks, *, stratify=True, draws=2000, seed=20260923, method="world_cluster"
):
    m, f = np.asarray(model, dtype=float), np.asarray(floor, dtype=float)
    if (
        m.ndim != 2
        or f.ndim != 2
        or not all(m.shape)
        or not all(f.shape)
        or m.shape[1] != f.shape[1]
        or len(tasks) != m.shape[1]
        or not np.isfinite(m).all()
        or not np.isfinite(f).all()
    ):
        raise ValueError("finite nonempty replicate-by-world arrays and complete tasks required")
    if method not in {"world_cluster", "crossed_run"} or type(draws) is not int or draws < 100:
        raise ValueError("known method and at least 100 draws required")
    labels = np.asarray(tasks) if stratify else np.zeros(m.shape[1])
    groups = [np.flatnonzero(labels == label) for label in np.unique(labels)]
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    diff = m.mean(axis=0) - f.mean(axis=0)
    for b in range(draws):
        take = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
        if method == "world_cluster":
            out[b] = diff[take].mean()
        else:
            # A replicate index applies to ALL selected worlds, preserving run-wide effects.
            mi = rng.integers(m.shape[0], size=m.shape[0])
            fi = rng.integers(f.shape[0], size=f.shape[0])
            out[b] = m[mi][:, take].mean() - f[fi][:, take].mean()
    return dict(
        point=float(diff.mean()),
        ci95=np.quantile(out, [0.025, 0.975]).tolist(),
        method=method,
        worlds=len(diff),
        model_replicates=m.shape[0],
        floor_replicates=f.shape[0],
        bootstrap_draws=draws,
        seed=seed,
        scope="conditional world-cluster interval"
        if method == "world_cluster"
        else "exploratory crossed-run sensitivity, not a calibrated confirmatory CI",
    )


def main():
    """Exploratory known-null Monte Carlo; no task data, model calls or network."""
    import argparse
    import json
    from pathlib import Path

    from evidence_audit.paired_inference import two_stage

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    rng, trials, worlds, draws = np.random.default_rng(20260923), 160, 64, 399
    result = {
        "kind": "synthetic_statistical_diagnostic_not_empirical_results",
        "seed": 20260923,
        "trials": trials,
        "worlds": worlds,
        "draws": draws,
        "model_replicates": 2,
        "floor_replicates": 5,
        "cases": {},
    }
    for case in ("independent_cells", "shared_run_effect"):
        rows = {name: [] for name in ("historical_two_stage", "world_cluster", "crossed_run")}
        for t in range(trials):
            m, f = rng.normal(size=(2, worlds)), rng.normal(size=(5, worlds))
            if case == "shared_run_effect":
                m += rng.normal(size=(2, 1))
                f += rng.normal(size=(5, 1))
            tasks = ["one"] * worlds
            _, lo, hi, _ = two_stage(m, f, tasks, False, draws, t)
            rows["historical_two_stage"].append((lo <= 0 <= hi, hi - lo))
            for method in ("world_cluster", "crossed_run"):
                lo, hi = interval(m, f, tasks, stratify=False, draws=draws, seed=t, method=method)[
                    "ci95"
                ]
                rows[method].append((lo <= 0 <= hi, hi - lo))
        result["cases"][case] = {
            method: {
                "null_coverage": float(np.mean([x[0] for x in values])),
                "coverage_monte_carlo_se": float(
                    np.sqrt(
                        np.mean([x[0] for x in values])
                        * (1 - np.mean([x[0] for x in values]))
                        / trials
                    )
                ),
                "mean_width": float(np.mean([x[1] for x in values])),
            }
            for method, values in rows.items()
        }
    result["interpretation"] = (
        "The unconditional target in the shared-run case differs from "
        "world_cluster's conditional estimand. No method is certified by this small simulation; "
        "two model runs cannot robustly identify general run-effect uncertainty."
    )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
