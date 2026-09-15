"""Stage B CPU diagnostic: does outcome feedback explain M1-MPC's performance?

Result-blind selection of <=240 atlas episodes (one per patient) across the four original policy
splits and tasks; two fresh environment seeds; unchanged v1 16-visit grids/budgets/gaps.
Policies: uniform_budget, balanced_front, prior_unknown_schedule (fixed mixture weights),
posterior_unknown_schedule (Bayesian mixture weights) and the privileged exact oracle. Both
planners share candidates, initial weights, gap distribution and horizon; both update each
candidate's latent filter; only the mixture-weight update differs (owner FinitePriorPlanner).
Neither planner values future information; neither is Bayes-optimal.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np

from followup24.audit_evidence import load_atlas, sha256_file, write_json
from followup24.permissions import (assert_no_truth, build_priors, hash_unit, ordinary_context, planning_prior,
                                    typed_seed)
from rehab_benchmark.environment import DoseEnvironment, stream
from rehab_benchmark.planning import FinitePriorPlanner
from rehab_benchmark.policies import Baseline, action_value, exact_oracle, learning_weights
from rehab_benchmark.representations import render_vector

STUDY_SEED = 2026091301
SPLITS = ("known_patient_task", "new_patient", "new_task", "new_patient_new_task")
POLICIES = ("uniform_budget", "balanced_front", "prior_unknown_schedule", "posterior_unknown_schedule",
            "privileged_oracle")
CONFIG = {"plan_version": "followup24_v1", "stage": "B_cpu_feedback_diagnostic", "study_seed": STUDY_SEED,
          "max_episodes": 240, "per_split": 60, "seeds_per_episode": 2, "policies": list(POLICIES),
          "representation": "vector", "horizon_setting": "unchanged v1 primary (<=16 visits)",
          "prior": "pool==train AND NOT validation AND patient not among the 240 selected; K=32 k-medoids; "
                   "task-level for known tasks, global for new tasks; no own-fit",
          "bootstrap": {"draws": 2000, "cluster": "patient (one episode per patient)"}}


def select(meta_rows):
    """Deterministic hash order within split x task strata; round-robin over tasks; one episode per patient."""
    used, chosen = set(), []
    for split in SPLITS:
        rows = [m for m in meta_rows if m["eval_split"] == split]
        tasks = sorted({int(m["task_code"]) for m in rows}, key=lambda t: hash_unit("cpu_feedback", "task", split, t))
        queues = {t: sorted((m for m in rows if int(m["task_code"]) == t),
                            key=lambda m: hash_unit("cpu_feedback", "episode", m["key"])) for t in tasks}
        taken = 0
        while taken < CONFIG["per_split"] and any(queues.values()):
            for t in tasks:
                while queues[t] and queues[t][0]["patient_cluster"] in used:
                    queues[t].pop(0)
                if queues[t] and taken < CONFIG["per_split"]:
                    m = queues[t].pop(0)
                    used.add(m["patient_cluster"])
                    chosen.append({"key": m["key"], "split": split, "task_code": int(m["task_code"]),
                                   "patient_cluster": m["patient_cluster"]})
                    taken += 1
    return chosen


def expected_utility(e, units):
    w = learning_weights(e)
    return e.parameters.b + sum(action_value(e, t, u, w) for t, u in enumerate(units)) / len(e.gaps)


def rollout(e, seed, policy_id, prior):
    env = DoseEnvironment(e, seed, "strict")
    if policy_id in ("prior_unknown_schedule", "posterior_unknown_schedule"):
        policy = FinitePriorPlanner(policy_id, prior)
    elif policy_id == "privileged_oracle":
        policy = Baseline(policy_id, stream(seed, e.key, "unused"), 0.0, exact_oracle(e)[0])
    else:
        policy = Baseline(policy_id, stream(seed, e.key, f"policy:{policy_id}"), 0.0)
    steps = []
    while not env.terminated:
        record = env.observe()
        action = policy.act(render_vector(record), "vector")
        _, _, _, info = env.step(action)
        diag = getattr(policy, "diagnostics", {}) or {}
        steps.append({"step": record.visit, "requested": action["normalized_dose"], "units": info["executed_units"],
                      "outcome": info["outcome"], "budget_before": info["budget_before"],
                      "planning_probabilities_sha256": hashlib.sha256(json.dumps(diag.get("planning_probabilities")).encode()).hexdigest()
                      if diag else None, "posterior_entropy": diag.get("posterior_entropy")})
    return steps


def bootstrap(values, label, draws=2000):
    values = np.asarray(values, float)
    rng = np.random.default_rng(typed_seed("bootstrap", label))
    stats = values[rng.integers(0, len(values), size=(draws, len(values)))].mean(1)
    lo, hi = np.quantile(stats, [0.025, 0.975])
    return float(values.mean()), float(lo), float(hi)


def episode_metrics(episodes, trajectories):
    out = {}
    for t in trajectories:
        e = episodes[t["key"]]
        units = [s["units"] for s in t["steps"]]
        eu = expected_utility(e, units)
        out[(t["key"], t["seed"], t["policy"])] = {"eu": eu, "realized": float(np.mean([s["outcome"] for s in t["steps"]]))}
    for (key, seed, pol), v in out.items():
        orc = out[(key, seed, "privileged_oracle")]["eu"]
        v["regret"] = orc - v["eu"]
        v["noise"] = v["realized"] - v["eu"]
    return out


def aggregate(selection, metrics):
    split_of = {s["key"]: s["split"] for s in selection}
    rows = []
    for subset in SPLITS + ("all",):
        keys = [s["key"] for s in selection if subset == "all" or split_of[s["key"]] == subset]
        if not keys:
            continue
        def per_episode(fn):
            return [np.mean([fn(k, sd) for sd in (0, 1)]) for k in keys]
        seeds = {k: sorted({sd for (kk, sd, _) in metrics if kk == k}) for k in keys}
        for pol in POLICIES:
            vals = [np.mean([metrics[(k, s, pol)]["regret"] for s in seeds[k]]) for k in keys]
            mean, lo, hi = bootstrap(vals, f"regret/{subset}/{pol}")
            rows.append({"subset": subset, "quantity": f"regret[{pol}]", "mean": mean, "ci95_lo": lo, "ci95_hi": hi,
                         "n_patients": len(keys), "n_episodes": len(keys), "n_rollouts": 2 * len(keys)})
        for a, b, name in (("posterior_unknown_schedule", "prior_unknown_schedule", "feedback_gain_posterior_minus_fixed_prior_EU"),
                           ("prior_unknown_schedule", "uniform_budget", "fixed_prior_minus_uniform_EU"),
                           ("posterior_unknown_schedule", "balanced_front", "posterior_minus_balanced_front_EU"),
                           ("balanced_front", "uniform_budget", "balanced_front_minus_uniform_EU")):
            vals = [np.mean([metrics[(k, s, a)]["eu"] - metrics[(k, s, b)]["eu"] for s in seeds[k]]) for k in keys]
            mean, lo, hi = bootstrap(vals, f"{name}/{subset}")
            rows.append({"subset": subset, "quantity": name, "mean": mean, "ci95_lo": lo, "ci95_hi": hi,
                         "n_patients": len(keys), "n_episodes": len(keys), "n_rollouts": 2 * len(keys),
                         "share_episodes_positive": float(np.mean(np.asarray(vals) > 1e-12)),
                         "share_episodes_negative": float(np.mean(np.asarray(vals) < -1e-12))})
        head = [np.mean([metrics[(k, s, "privileged_oracle")]["eu"] - metrics[(k, s, "uniform_budget")]["eu"] for s in seeds[k]]) for k in keys]
        gain = [np.mean([metrics[(k, s, "posterior_unknown_schedule")]["eu"] - metrics[(k, s, "prior_unknown_schedule")]["eu"] for s in seeds[k]]) for k in keys]
        rows.append({"subset": subset, "quantity": "feedback_gain_share_of_mean_oracle_minus_uniform_headroom",
                     "mean": float(np.mean(gain) / np.mean(head)) if np.mean(head) > 1e-10 else math.nan,
                     "ci95_lo": math.nan, "ci95_hi": math.nan, "n_patients": len(keys), "n_episodes": len(keys),
                     "n_rollouts": 2 * len(keys)})
    return rows


def write_csv(path, rows):
    import csv

    fields = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("subset", "quantity"), k))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def run(atlas_run: Path, bundle: Path, report: Path):
    if bundle.exists():
        raise SystemExit("bundle exists; never overwrite evidence")
    episodes, meta = load_atlas(atlas_run)
    meta_rows = meta.to_dict("records")
    meta_by_key = {m["key"]: m for m in meta_rows}
    selection = select(meta_rows)
    excluded = {s["patient_cluster"] for s in selection}
    priors = build_priors(episodes, meta_rows, excluded)
    trajectories = []
    for s in selection:
        e = episodes[s["key"]]
        ctx = ordinary_context(meta_by_key[s["key"]], priors)
        assert_no_truth(ctx, e, meta_by_key)
        prior = planning_prior(ctx, e.initialization)
        for i in range(CONFIG["seeds_per_episode"]):
            seed = typed_seed(STUDY_SEED, "cpu_feedback", "env", s["key"], i)
            for pol in POLICIES:
                trajectories.append({"key": s["key"], "seed_index": i, "seed": seed, "policy": pol,
                                     "prior_label": ctx["label"], "steps": rollout(e, seed, pol, prior)})
    bundle.mkdir(parents=True)
    write_json(bundle / "config.json", CONFIG)
    write_json(bundle / "selection.restricted.json", selection)
    write_json(bundle / "priors.restricted.json", priors)
    with gzip.open(bundle / "trajectories.restricted.jsonl.gz", "wt") as f:
        for t in trajectories:
            f.write(json.dumps(t, sort_keys=True) + "\n")
    metrics = episode_metrics(episodes, [{**t, "seed": t["seed_index"]} for t in trajectories])
    noise = {}
    for (k, sd, pol), v in metrics.items():
        noise.setdefault((k, sd), []).append(v["noise"])
    rows = aggregate(selection, metrics)
    integrity = {"noise_term_max_spread": max(max(v) - min(v) for v in noise.values()),
                 "min_regret": min(v["regret"] for v in metrics.values()),
                 "prior_truth_guard": "passed for all selected episodes",
                 "selected_episodes": len(selection), "selected_patients": len(excluded),
                 "per_split": {sp: sum(s["split"] == sp for s in selection) for sp in SPLITS},
                 "tasks": len({s["task_code"] for s in selection}),
                 "action_disagreement_posterior_vs_fixed_steps": sum(
                     a["units"] != b["units"]
                     for t1 in trajectories if t1["policy"] == "posterior_unknown_schedule"
                     for t2 in trajectories if t2["policy"] == "prior_unknown_schedule" and t2["key"] == t1["key"] and t2["seed"] == t1["seed"]
                     for a, b in zip(t1["steps"], t2["steps"])),
                 "total_planner_steps": sum(len(t["steps"]) for t in trajectories if t["policy"] == "posterior_unknown_schedule")}
    if integrity["min_regret"] < -1e-9 or integrity["noise_term_max_spread"] > 1e-9:
        raise SystemExit(f"integrity failure: {integrity}")
    write_csv(bundle / "cpu_feedback.csv", rows)
    write_json(bundle / "integrity.json", integrity)
    src = Path(__file__).resolve().parent
    manifest = {"artifact_type": "followup24_cpu_feedback_v1", "status": "complete_local_unpublished", "remote_revision": None,
                "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "python": sys.version.split()[0], "numpy": np.__version__,
                "atlas_run": atlas_run.name, "atlas_files": {p.name: sha256_file(p) for p in sorted(atlas_run.glob("episode*"))},
                "source_sha256": {p.name: sha256_file(p) for p in sorted(src.glob("*.py"))},
                "files": {p.name: sha256_file(p) for p in sorted(bundle.iterdir()) if p.name != "manifest.json"}}
    write_json(bundle / "manifest.json", manifest)
    report.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(bundle / "cpu_feedback.csv", report / "cpu_feedback.csv")
    write_json(report / "cpu_feedback_integrity.json", integrity)
    print(json.dumps(integrity))


def replay(atlas_run: Path, bundle: Path):
    """Semantic replay: hashes, re-simulated outcomes, re-planned actions, recomputed aggregates."""
    manifest = json.loads((bundle / "manifest.json").read_text())
    for name, digest in manifest["files"].items():
        if sha256_file(bundle / name) != digest:
            raise SystemExit(f"hash mismatch: {name}")
    episodes, meta = load_atlas(atlas_run)
    meta_by_key = {m["key"]: m for m in meta.to_dict("records")}
    selection = json.loads((bundle / "selection.restricted.json").read_text())
    priors = json.loads((bundle / "priors.restricted.json").read_text())
    trajectories = [json.loads(l) for l in gzip.open(bundle / "trajectories.restricted.jsonl.gz", "rt")]
    expected = len(selection) * CONFIG["seeds_per_episode"] * len(POLICIES)
    if len(trajectories) != expected or len({(t["key"], t["seed_index"], t["policy"]) for t in trajectories}) != expected:
        raise SystemExit("missing or duplicate trajectories")
    for t in trajectories:
        e = episodes[t["key"]]
        ctx = ordinary_context(meta_by_key[t["key"]], priors)
        assert_no_truth(ctx, e, meta_by_key)
        if t["seed"] != typed_seed(STUDY_SEED, "cpu_feedback", "env", t["key"], t["seed_index"]):
            raise SystemExit("seed derivation mismatch")
        again = rollout(e, t["seed"], t["policy"], planning_prior(ctx, e.initialization))
        for a, b in zip(again, t["steps"]):
            if a["units"] != b["units"] or abs(a["outcome"] - b["outcome"]) > 1e-12 or a["budget_before"] != b["budget_before"]:
                raise SystemExit(f"semantic replay mismatch {t['key']} {t['policy']} step {b['step']}")
        if len(again) != len(t["steps"]):
            raise SystemExit("trajectory length mismatch")
    metrics = episode_metrics(episodes, [{**t, "seed": t["seed_index"]} for t in trajectories])
    rows = aggregate(selection, metrics)
    import csv

    saved = list(csv.DictReader(open(bundle / "cpu_feedback.csv")))
    if len(saved) != len(rows):
        raise SystemExit("aggregate row count mismatch")
    for r, s in zip(rows, saved):
        for k, v in r.items():
            sv = s[k]
            if isinstance(v, float):
                if not (math.isnan(v) and sv == "nan") and abs(float(sv) - v) > 1e-12:
                    raise SystemExit(f"aggregate mismatch {r['subset']} {r['quantity']} {k}")
            elif str(v) != sv:
                raise SystemExit(f"aggregate mismatch {r['subset']} {r['quantity']} {k}")
    print(json.dumps({"replay": "passed", "trajectories": len(trajectories), "aggregate_rows": len(rows), "model_calls": 0}))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "replay"])
    ap.add_argument("--atlas-run", type=Path, required=True)
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "run":
        run(args.atlas_run, args.bundle, args.report)
    else:
        replay(args.atlas_run, args.bundle)


if __name__ == "__main__":
    main()
