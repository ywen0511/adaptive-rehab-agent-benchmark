"""Split-specific finite candidate priors built ONLY from training-pool simulator parameters."""

from __future__ import annotations

import numpy as np

from .common import derive_seed
from rehab_benchmark.model import Parameters  # noqa: E402
from rehab_benchmark.planning import PlanningPrior  # noqa: E402

K = 32
GAP_SUPPORT = 16


def param_array(episodes):
    return np.array([[e.parameters.b, e.parameters.D, e.parameters.kappa, e.parameters.tau] for e in episodes])


def embed(P, center=None, scale=None):
    X = np.column_stack([P[:, 0], np.log(P[:, 1] + 1e-3), np.log(P[:, 2] + 1e-4), np.log(P[:, 3])])
    if center is None:
        center, scale = X.mean(0), X.std(0) + 1e-12
    return (X - center) / scale, center, scale


def kmedoids(X, k, seed, iterations=60):
    """Deterministic k-means++ seeding + Voronoi medoid iteration. Returns medoid indices, labels."""
    n = len(X)
    if n <= k:
        return np.arange(n), np.arange(n)
    rng = np.random.default_rng(seed)
    medoids = [int(rng.integers(n))]
    d2 = ((X - X[medoids[0]]) ** 2).sum(1)
    for _ in range(1, k):
        probs = d2 / d2.sum()
        nxt = int(rng.choice(n, p=probs))
        medoids.append(nxt)
        d2 = np.minimum(d2, ((X - X[nxt]) ** 2).sum(1))
    medoids = np.array(medoids)
    for _ in range(iterations):
        dist = ((X[:, None, :] - X[medoids][None, :, :]) ** 2).sum(-1)
        labels = dist.argmin(1)
        new = medoids.copy()
        for j in range(k):
            members = np.flatnonzero(labels == j)
            if len(members) == 0:
                continue
            within = ((X[members][:, None, :] - X[members][None, :, :]) ** 2).sum(-1).sum(1)
            new[j] = members[within.argmin()]
        if np.array_equal(np.sort(new), np.sort(medoids)):
            medoids = new
            break
        medoids = new
    dist = ((X[:, None, :] - X[medoids][None, :, :]) ** 2).sum(-1)
    return medoids, dist.argmin(1)


def gap_distribution(episodes):
    gaps = np.concatenate([np.asarray(e.gaps[1:], dtype=float) for e in episodes if len(e.gaps) > 1])
    support = np.unique(np.quantile(gaps, (np.arange(GAP_SUPPORT) + 0.5) / GAP_SUPPORT))
    nearest = np.abs(gaps[:, None] - support[None, :]).argmin(1)
    counts = np.bincount(nearest, minlength=len(support))
    keep = counts > 0
    probs = counts[keep] / counts[keep].sum()
    return tuple(float(v) for v in support[keep]), tuple(float(p) for p in probs)


def pool_prior(episodes, label, k=K):
    P = param_array(episodes)
    X, _, _ = embed(P)
    medoids, labels = kmedoids(X, k, derive_seed("gm_fullstudy_v1", "prior", label))
    weights = np.bincount(labels, minlength=len(medoids)).astype(float)
    weights = np.maximum(weights, 1.0) / np.maximum(weights, 1.0).sum()
    sigma, q = episodes[0].parameters.sigma, episodes[0].parameters.q
    candidates = [
        {"b": float(P[i, 0]), "D": float(P[i, 1]), "kappa": float(P[i, 2]), "tau": float(P[i, 3]), "sigma": sigma, "q": q}
        for i in medoids
    ]
    gap_values, gap_probs = gap_distribution(episodes)
    return {
        "label": label,
        "pool_size": len(episodes),
        "candidates": candidates,
        "candidate_probabilities": [float(w) for w in weights],
        "gap_values": list(gap_values),
        "gap_probabilities": list(gap_probs),
    }


def build_priors(episodes, meta):
    """meta: list of dicts aligned with episodes (pool/task_code from atlas_build)."""
    pool = [(e, m) for e, m in zip(episodes, meta) if m["pool"] == "train"]
    priors = {"global": pool_prior([e for e, _ in pool], "global")}
    for code in sorted({m["task_code"] for _, m in pool}):
        members = [e for e, m in pool if m["task_code"] == code]
        priors[f"task/{code}"] = pool_prior(members, f"task/{code}")
        priors[f"task31/{code}"] = pool_prior(members, f"task31/{code}", k=K - 1)
    return priors


def context_for(episode, meta_row, priors):
    """Split-specific shared prior (JSON-serializable). Known patient+task adds its own fit."""
    split = meta_row["eval_split"] or ("validation" if meta_row.get("validation") else "train")
    if split in {"known_patient_task"}:
        base = priors[f"task31/{episode.task_code}"]
        p = episode.parameters
        own = {"b": p.b, "D": p.D, "kappa": p.kappa, "tau": p.tau, "sigma": p.sigma, "q": p.q}
        weights = [w * (K - 1) / K for w in base["candidate_probabilities"]] + [1.0 / K]
        return {**base, "label": base["label"] + "+own_fit", "candidates": base["candidates"] + [own],
                "candidate_probabilities": weights, "includes_episode_fit": True}
    if split in {"new_patient", "train", "validation"}:
        return {**priors[f"task/{episode.task_code}"], "includes_episode_fit": False}
    return {**priors["global"], "includes_episode_fit": False}


def planning_prior(context, initialization="deterministic"):
    probs = np.asarray(context["candidate_probabilities"], dtype=float)
    probs = probs / probs.sum()
    gp = np.asarray(context["gap_probabilities"], dtype=float)
    gp = gp / gp.sum()
    return PlanningPrior(
        tuple(Parameters(**c) for c in context["candidates"]),
        tuple(float(v) for v in context["gap_values"]),
        tuple(float(v) for v in gp),
        initialization,
        tuple(float(v) for v in probs),
    )
