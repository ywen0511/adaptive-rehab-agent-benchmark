"""Evaluate the preregistered endpoints of the corrected-harness re-measurement.

Endpoints, as frozen in PREREGISTRATION_v2.md before submission:
  1. BabyAI, model - expert floor, paired within world identity, worlds resampled stratified
     within task, replicate index resampled.
  2. Crafter, model - random-valid floor, same treatment.  (Confirmatory; previously withdrawn.)
  3. Same-condition reproducibility: share of worlds whose action sequence is identical across the
     two runs of one condition.
  4. Fallback invocation and exception counts; any condition with zero substitutions is reported as
     not measuring a fallback effect.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

DRAWS, SEED = 2000, 20260920
TAG = "__seedc20260921r0__rngv2__cfix"
MODELS = {"Qwen3.5-9B": "Qwen-Qwen3.5-9B",
          "Llama-3.1-8B": "meta-llama-Llama-3.1-8B-Instruct"}


def load(d: Path):
    out = {}
    if not d.exists():
        return out
    for f in d.rglob("*_run_*.json"):
        try:
            r = json.loads(f.read_text())
        except Exception:
            continue
        if r.get("progression") is None:
            continue
        csvf = f.with_suffix(".csv")
        acts = None
        if csvf.exists():
            with open(csvf, newline="") as fh:
                acts = tuple(row.get("Action") for row in csv.DictReader(fh))
        out[(r.get("task"), int(r.get("ha_episode_seed", r.get("seed"))))] = {
            "progression": float(r["progression"]),
            "subs": len(r.get("failed_candidates") or []),
            "task": r.get("task"),
            "actions": acts,
            "dispatch": r.get("ha_dispatch_index"),
        }
    return out


def paired(a_reps, b, tasks, stratify):
    a_reps = np.atleast_2d(a_reps)
    R, N = a_reps.shape
    point = float(a_reps.mean(axis=0).mean() - b.mean())
    if N == 0:
        return point, float("nan"), float("nan")
    groups = defaultdict(list)
    for i, t in enumerate(tasks):
        groups[t if stratify else "_all"].append(i)
    gs = [np.array(v) for v in groups.values()]
    rng = np.random.default_rng(SEED)
    d = np.empty(DRAWS)
    for i in range(DRAWS):
        take = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in gs])
        pick = rng.integers(0, R, len(take))
        d[i] = (a_reps[pick, take] - b[take]).mean()
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    rep = {"endpoints": [], "reproducibility": [], "substitutions": []}

    for env, base, ep, floor_pol, strat in (("babyai", a.root, 32, "expert", True),
                                            ("crafter", a.root / "crafter", 128, "random_valid",
                                             False)):
        floor = load(base / f"results_null-agent__ep{ep}{TAG}_{floor_pol}")
        if not floor:
            rep["endpoints"].append({"environment": env, "status": "floor condition missing"})
            continue
        for label, model in MODELS.items():
            runs = []
            for suffix in ("", "__rep1"):
                # The model side of the confirmatory contrast runs under the SAME fallback policy
                # as the floor it is compared against, so the only difference is the agent.
                m = load(base / f"results_{model}__ep{ep}{TAG}{suffix}_{floor_pol}")
                if m:
                    runs.append(m)
            if not runs:
                rep["endpoints"].append({"environment": env, "model": label,
                                         "status": "model condition missing"})
                continue
            # Completeness guard. The preregistration fixes the episode count; a condition that is
            # still being written has fewer worlds, and estimating from it would report a partial
            # run as a result. Refuse rather than estimate.
            expected = ep * (5 if env == "babyai" else 1)
            incomplete = [(i, len(r)) for i, r in enumerate(runs) if len(r) != expected]
            if incomplete or len(floor) != expected or len(runs) != 2:
                rep["endpoints"].append({
                    "environment": env, "model": label, "policy": floor_pol,
                    "status": "INCOMPLETE - not estimated",
                    "expected_worlds_per_run": expected,
                    "runs_found": len(runs), "runs_expected": 2,
                    "worlds_per_run": [len(r) for r in runs],
                    "floor_worlds": len(floor),
                    "reason": "the preregistered size is not yet present; an estimate from a "
                              "partial condition would report a run in progress as a finding"})
                continue
            common = sorted(set(floor).intersection(*(set(r) for r in runs)))
            tasks = [floor[k]["task"] for k in common]
            A = np.array([[r[k]["progression"] for k in common] for r in runs])
            b = np.array([floor[k]["progression"] for k in common])
            point, lo, hi = paired(A, b, tasks, strat)
            subs = int(sum(sum(r[k]["subs"] for k in common) for r in runs))
            rep["endpoints"].append({
                "environment": env, "model": label, "policy": floor_pol,
                "paired_worlds": len(common), "replicates": len(runs),
                "model_mean": float(A.mean()), "floor_mean": float(b.mean()),
                "difference": point, "ci95": [lo, hi],
                "detected": bool(hi < 0 or lo > 0),
                "model_substitutions_total": subs,
                "fallback_actually_executed": subs > 0,
            })

            # endpoint 3: same-condition reproducibility across the two runs
            if len(runs) == 2:
                keys = sorted(set(runs[0]) & set(runs[1]))
                with_acts = [k for k in keys if runs[0][k]["actions"] and runs[1][k]["actions"]]
                same_act = sum(1 for k in with_acts
                               if runs[0][k]["actions"] == runs[1][k]["actions"])
                same_prog = sum(1 for k in keys
                                if runs[0][k]["progression"] == runs[1][k]["progression"])
                rep["reproducibility"].append({
                    "environment": env, "model": label, "policy": floor_pol,
                    "worlds": len(keys),
                    "identical_action_sequence": same_act,
                    "compared_action_sequences": len(with_acts),
                    "identical_progression": same_prog,
                    "substitutions_total": subs})

        # endpoint 4: substitutions by condition
        for label, model in MODELS.items():
            for pol in (("benchmark", "random_valid", "expert") if env == "babyai"
                        else ("benchmark", "random_valid")):
                for suffix in ("", "__rep1"):
                    m = load(base / f"results_{model}__ep{ep}{TAG}{suffix}_{pol}")
                    if m:
                        rep["substitutions"].append({
                            "environment": env, "model": label, "policy": pol,
                            "run": 1 if suffix else 0, "worlds": len(m),
                            "substitutions": sum(v["subs"] for v in m.values()),
                            "progression_mean": float(np.mean([v["progression"]
                                                               for v in m.values()]))})

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rep, indent=1))

    print("=== ENDPOINT 1/2: model - floor, paired, stratified, replicate-resampled ===")
    for e in rep["endpoints"]:
        if e.get("status"):
            print(f"  {e['environment']:8s} {e.get('model','-'):14s} {e['status']}"); continue
        print(f"  {e['environment']:8s} {e['model']:14s} vs {e['policy']:12s} "
              f"worlds={e['paired_worlds']:4d} reps={e['replicates']} "
              f"diff={e['difference']:+.4f} [{e['ci95'][0]:+.4f}, {e['ci95'][1]:+.4f}] "
              f"detected={e['detected']}"
              + ("" if e["fallback_actually_executed"] else "  [fallback never executed]"))
    print("\n=== ENDPOINT 3: same-condition reproducibility (two runs, identical worlds) ===")
    for r in rep["reproducibility"]:
        print(f"  {r['environment']:8s} {r['model']:14s} {r['policy']:12s} "
              f"identical actions {r['identical_action_sequence']}/{r['compared_action_sequences']}"
              f"   identical progression {r['identical_progression']}/{r['worlds']}")
    print("\n=== ENDPOINT 4: substitutions by condition ===")
    for s in rep["substitutions"]:
        print(f"  {s['environment']:8s} {s['model']:14s} {s['policy']:12s} run{s['run']} "
              f"worlds={s['worlds']:4d} subs={s['substitutions']:6d} "
              f"prog={s['progression_mean']:.4f}")
    print("\nwrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
