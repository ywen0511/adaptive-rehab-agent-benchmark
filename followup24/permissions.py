"""Stage B data-permission fixes (new code; GM v1 evidence is never modified).

- Priors/corpus membership: pool == "train" AND NOT validation, additionally excluding every
  episode of the explicitly listed evaluated patients (no current-episode or same-patient truth).
- No `+own_fit` candidate in the ordinary condition. The v1 construction is reproduced only by
  `v1_context_label` for labeled historical comparison.
- Retrieval requires a trusted excluded episode key and patient and enforces both.

Grids, budgets, gaps and temporal splits are the unchanged v1 simulator design. The v1 dose grids
use historical temporal-training doses from all patients/tasks (not policy-training-only
preprocessing); all-data atlas parameters remain model-conditional.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np

from rehab_benchmark.planning import PlanningPrior
from rehab_benchmark.model import Parameters

NAMESPACE = "followup24_v1"
K = 32
GAP_SUPPORT = 16


def typed_seed(*parts) -> int:
    """SHA-256 of a typed JSON list; never Python's salted hash()."""
    digest = hashlib.sha256(json.dumps([NAMESPACE, *parts], sort_keys=True).encode()).digest()
    return int.from_bytes(digest[:8], "little") % (2**63)


def hash_unit(*parts) -> float:
    return typed_seed(*parts) / 2**63


def prior_pool(meta_rows, excluded_patients=frozenset()):
    """Membership rule for new priors/corpus. meta_rows: dicts with key/pool/validation/patient_cluster."""
    return [m["key"] for m in meta_rows
            if m["pool"] == "train" and not bool(m["validation"]) and m["patient_cluster"] not in excluded_patients]


def _embed(P):
    X = np.column_stack([P[:, 0], np.log(P[:, 1] + 1e-3), np.log(P[:, 2] + 1e-4), np.log(P[:, 3])])
    return (X - X.mean(0)) / (X.std(0) + 1e-12)


def kmedoids(X, k, seed, iterations=60):
    """Deterministic k-means++ seeding + Voronoi medoid iteration (same algorithm as v1, new seed)."""
    n = len(X)
    if n <= k:
        return np.arange(n), np.arange(n)
    rng = np.random.default_rng(seed)
    medoids = [int(rng.integers(n))]
    d2 = ((X - X[medoids[0]]) ** 2).sum(1)
    for _ in range(1, k):
        nxt = int(rng.choice(n, p=d2 / d2.sum()))
        medoids.append(nxt)
        d2 = np.minimum(d2, ((X - X[nxt]) ** 2).sum(1))
    medoids = np.array(medoids)
    for _ in range(iterations):
        labels = ((X[:, None, :] - X[medoids][None, :, :]) ** 2).sum(-1).argmin(1)
        new = medoids.copy()
        for j in range(k):
            members = np.flatnonzero(labels == j)
            if len(members):
                within = ((X[members][:, None, :] - X[members][None, :, :]) ** 2).sum(-1).sum(1)
                new[j] = members[within.argmin()]
        done = np.array_equal(np.sort(new), np.sort(medoids))
        medoids = new
        if done:
            break
    return medoids, ((X[:, None, :] - X[medoids][None, :, :]) ** 2).sum(-1).argmin(1)


def gap_distribution(episodes):
    gaps = np.concatenate([np.asarray(e.gaps[1:], dtype=float) for e in episodes if len(e.gaps) > 1])
    support = np.unique(np.quantile(gaps, (np.arange(GAP_SUPPORT) + 0.5) / GAP_SUPPORT))
    counts = np.bincount(np.abs(gaps[:, None] - support[None, :]).argmin(1), minlength=len(support))
    keep = counts > 0
    return tuple(float(v) for v in support[keep]), tuple(float(p) for p in counts[keep] / counts[keep].sum())


def build_prior(episodes, label):
    P = np.array([[e.parameters.b, e.parameters.D, e.parameters.kappa, e.parameters.tau] for e in episodes])
    medoids, labels = kmedoids(_embed(P), K, typed_seed("prior", label))
    weights = np.maximum(np.bincount(labels, minlength=len(medoids)).astype(float), 1.0)
    weights /= weights.sum()
    sigma, q = episodes[0].parameters.sigma, episodes[0].parameters.q
    gap_values, gap_probs = gap_distribution(episodes)
    return {"label": label, "pool_size": len(episodes),
            "member_keys_sha256": hashlib.sha256(json.dumps(sorted(e.key for e in episodes)).encode()).hexdigest(),
            "candidate_keys": [episodes[i].key for i in medoids],  # runner-only provenance, never rendered
            "candidates": [{"b": float(P[i, 0]), "D": float(P[i, 1]), "kappa": float(P[i, 2]), "tau": float(P[i, 3]),
                            "sigma": sigma, "q": q} for i in medoids],
            "candidate_probabilities": [float(w) for w in weights],
            "gap_values": list(gap_values), "gap_probabilities": list(gap_probs)}


def build_priors(episodes_by_key, meta_rows, excluded_patients):
    keys = set(prior_pool(meta_rows, frozenset(excluded_patients)))
    pool = [m for m in meta_rows if m["key"] in keys]
    priors = {"global": build_prior([episodes_by_key[m["key"]] for m in pool], "global")}
    for code in sorted({int(m["task_code"]) for m in pool}):
        members = [episodes_by_key[m["key"]] for m in pool if int(m["task_code"]) == code]
        priors[f"task/{code}"] = build_prior(members, f"task/{code}")
    return priors


def ordinary_context(meta_row, priors):
    """Known task -> task-level prior; new task -> global prior. Never adds the episode's own fit."""
    if meta_row["eval_split"] in ("known_patient_task", "new_patient"):
        return priors[f"task/{int(meta_row['task_code'])}"]
    if meta_row["eval_split"] in ("new_task", "new_patient_new_task"):
        return priors["global"]
    raise ValueError("ordinary contexts are defined for the four evaluation splits only")


def planning_prior(context, initialization="deterministic"):
    probs = np.asarray(context["candidate_probabilities"], float)
    gaps = np.asarray(context["gap_probabilities"], float)
    return PlanningPrior(tuple(Parameters(**c) for c in context["candidates"]), tuple(context["gap_values"]),
                         tuple(float(p) for p in gaps / gaps.sum()), initialization,
                         tuple(float(p) for p in probs / probs.sum()))


def assert_no_truth(context, episode, meta_by_key):
    """Leakage guard: no candidate may come from the evaluated episode or its patient."""
    patient = meta_by_key[episode.key]["patient_cluster"]
    for key in context["candidate_keys"]:
        if key == episode.key or meta_by_key[key]["patient_cluster"] == patient:
            raise ValueError("prior contains current-episode or same-patient truth")
        if meta_by_key[key]["pool"] != "train" or bool(meta_by_key[key]["validation"]):
            raise ValueError("prior contains non-training or validation member")


class ExcludingRetriever:
    """Nearest-case retrieval that REQUIRES a trusted exclusion (episode key and patient).

    The exclusion identity comes from the runner, never from the agent-visible record, and is
    not rendered into prompts. Same-patient cases are excluded by definition.
    """

    def __init__(self, corpus_rows, patient_of_source):
        self.rows = list(corpus_rows)
        self.patient_of_source = dict(patient_of_source)

    def query(self, record, task_known, *, exclude_episode_key, exclude_patient, k=4):
        if not exclude_episode_key or not exclude_patient:
            raise ValueError("trusted exclusion key and patient are required")
        rows = [r for r in self.rows if r["source_key"] != exclude_episode_key
                and self.patient_of_source.get(r["source_key"]) != exclude_patient]
        if task_known:
            same = [r for r in rows if r["task_code"] == record.task_code]
            rows = same or rows
        hist = [h for h, p in zip(record.history, record.padding_mask) if p]
        br = record.initial_budget_units / (record.horizon * max(record.action_units))

        def distance(r):
            d = ((r["planned_visits"] - record.horizon) / 16.0) ** 2
            d += ((r["initial_budget_units"] / (r["planned_visits"] * r["max_units"]) - br) * 2) ** 2
            if hist:
                t = min(len(hist), len(r["observed_outcomes"]))
                d += ((np.mean(r["observed_outcomes"][:t]) - np.mean([h[3] for h in hist])) / 0.2) ** 2
                d += ((np.mean(r["dose_schedule"][:t]) - np.mean([h[2] for h in hist])) / 0.2) ** 2
            return d

        chosen, seen = [], set()
        for r in sorted(rows, key=lambda r: (distance(r), r["case_id"])):
            if r["source_key"] in seen:
                continue
            seen.add(r["source_key"])
            chosen.append(r)
            if len(chosen) == k:
                break
        return chosen
