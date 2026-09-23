"""Historical interval estimator, preserved for reproduction, not calibration-certified.

Local audit 2026-09-23: independent within-world replicate resampling cannot
represent shared run effects and may double-count cell noise already present in
the world means. See conditional_inference.py and reports/local_review_20260923.
The historical description below records the original intention, not a guarantee.

The superseded procedure centred on the mean of two runs but drew a single replicate per world in
each bootstrap sample, so its centre and spread described different quantities, and it held the
floor fixed at one realisation -- implicitly asserting the floor has no run-to-run variance.

The estimand here (see STATISTICAL_SPECIFICATION.md) is the difference in EXPECTED progression
between the model system and the floor system, over worlds and over run-level generation
randomness. The procedure is a two-stage nonparametric bootstrap whose inner stage has the same
functional form as the point estimator, so the two agree by construction.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

DRAWS, SEED = 2000, 20260920


def _strata(tasks, stratify):
    g = defaultdict(list)
    for i, t in enumerate(tasks):
        g[t if stratify else "_all"].append(i)
    return [np.asarray(v) for v in g.values()]


def two_stage(model_reps, floor_reps, tasks, stratify=True, draws=DRAWS, seed=SEED):
    """Difference in expected progression, model minus floor.

    model_reps : (R_m, N) replicates of the model condition on the same N worlds
    floor_reps : (R_f, N) replicates of the floor condition on the same N worlds
    Stage 1 resamples worlds (stratified where a task mixture is fixed); stage 2 resamples
    replicates within each drawn world and averages them, mirroring the point estimate.

    Returns (point, lo, hi, info). When R_f == 1 the floor cannot contribute variance and `info`
    says the interval is conditional on that single realisation rather than pretending otherwise.
    """
    M = np.atleast_2d(np.asarray(model_reps, float))
    F = np.atleast_2d(np.asarray(floor_reps, float))
    Rm, N = M.shape
    Rf, Nf = F.shape
    if Nf != N:
        raise ValueError(f"model has {N} worlds, floor has {Nf}")
    if (not Rm or not Rf or not N or len(tasks) != N or not np.isfinite(M).all()
            or not np.isfinite(F).all() or type(draws) is not int or draws <= 0):
        raise ValueError("finite nonempty panels, complete tasks and positive draws required")
    point = float(M.mean(axis=0).mean() - F.mean(axis=0).mean())
    if N == 0:
        return point, float("nan"), float("nan"), {"worlds": 0}

    groups = _strata(tasks, stratify)
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for d in range(draws):
        take = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in groups])
        # stage 2: resample replicates WITH replacement and average -- same form as the estimator
        mi = rng.integers(0, Rm, size=(Rm, len(take)))
        m = M[mi, take].mean(axis=0)
        if Rf > 1:
            fi = rng.integers(0, Rf, size=(Rf, len(take)))
            f = F[fi, take].mean(axis=0)
        else:
            f = F[0, take]
        out[d] = (m - f).mean()
    lo, hi = float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))
    return point, lo, hi, {
        "worlds": int(N), "model_replicates": int(Rm), "floor_replicates": int(Rf),
        "stratified": bool(stratify), "strata": len(groups),
        "floor_variance_identified": Rf > 1,
        "conditional_on_single_floor_realisation": Rf == 1,
        "within_world_model_sd": float(M.std(axis=0, ddof=1).mean()) if Rm > 1 else None,
        "within_world_floor_sd": float(F.std(axis=0, ddof=1).mean()) if Rf > 1 else None,
        "method_status": "historical; general run-level coverage not certified",
        "shared_run_effects_preserved": False,
    }


def single_replicate_legacy(model_reps, floor_reps, tasks, stratify=True, draws=DRAWS, seed=SEED):
    """The superseded procedure, kept only to quantify how much it differed."""
    M = np.atleast_2d(np.asarray(model_reps, float))
    F = np.atleast_2d(np.asarray(floor_reps, float))
    Rm, N = M.shape
    point = float(M.mean(axis=0).mean() - F.mean(axis=0).mean())
    groups = _strata(tasks, stratify)
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for d in range(draws):
        take = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in groups])
        pick = rng.integers(0, Rm, len(take))
        out[d] = (M[pick, take] - F[0, take]).mean()
    return point, float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))
