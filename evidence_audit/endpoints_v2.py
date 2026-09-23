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
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

# Both production paths must use one estimator: two copies of the same intention
# drift, and the cross-implementation test exists to catch exactly that.
import os as _os, sys as _sys
_sys.path.insert(0, _os.environ.get("ARB_REPO", str(Path(__file__).resolve().parents[1])))
from evidence_audit.paired_inference import two_stage  # noqa: E402

DRAWS, SEED = 2000, 20260920
TAG = "__seedc20260921r0__rngv2__cfix"
MODELS = {"Qwen3.5-9B": "Qwen-Qwen3.5-9B",
          "Llama-3.1-8B": "meta-llama-Llama-3.1-8B-Instruct"}


class PanelInvalid(RuntimeError):
    """A condition directory cannot be turned into a trustworthy panel."""


def load(d: Path, strict: bool = True):
    """Episodes keyed by world identity, failing closed on anything it cannot account for.

    The superseded version silently skipped records with no progression and records whose JSON
    would not parse, and silently overwrote duplicate world identities -- five files produced two
    records with no report. Absence looked exactly like success. Nothing is dropped quietly now:
    every anomaly is either raised or returned for the caller to fail on.
    """
    out, problems = {}, []
    if not d.exists():
        if strict:
            raise PanelInvalid(f"condition directory does not exist: {d}")
        return out, [f"missing directory: {d}"]
    files = sorted(d.rglob("*_run_*.json"))
    if not files:
        if strict:
            raise PanelInvalid(f"condition directory contains no episode records: {d}")
        return out, [f"no episode records: {d}"]
    for f in files:
        try:
            r = json.loads(f.read_text())
        except Exception as exc:
            problems.append(f"corrupt JSON {f.name}: {type(exc).__name__}")
            continue
        prog = r.get("progression")
        if prog is None:
            problems.append(f"no progression field in {f.name}")
            continue
        try:
            prog = float(prog)
        except (TypeError, ValueError):
            problems.append(f"non-numeric progression in {f.name}: {prog!r}")
            continue
        if not math.isfinite(prog):
            problems.append(f"non-finite progression in {f.name}: {prog!r}")
            continue
        seed = r.get("ha_episode_seed", r.get("seed"))
        if seed is None:
            problems.append(f"no episode seed in {f.name}")
            continue
        key = (r.get("task"), int(seed))
        if key in out:
            problems.append(f"duplicate world identity {key} ({f.name}); a later record would "
                            "have silently replaced an earlier one")
            continue
        csvf = f.with_suffix(".csv")
        acts = None
        if csvf.exists():
            with open(csvf, newline="") as fh:
                acts = tuple(row.get("Action") for row in csv.DictReader(fh))
        out[key] = {"progression": prog,
                    "subs": len(r.get("failed_candidates") or []),
                    "task": r.get("task"), "actions": acts,
                    "dispatch": r.get("ha_dispatch_index")}
    if problems and strict:
        raise PanelInvalid(f"{d.name}: {len(problems)} unusable record(s); first: {problems[0]}")
    return (out, problems) if not strict else out


def require_identity_match(name, panel, reference, expected):
    """Equal counts are not equal sets. Compare the identity sets themselves."""
    if len(panel) != expected:
        raise PanelInvalid(f"{name}: {len(panel)} worlds, expected {expected}")
    if reference is not None and set(panel) != set(reference):
        only_a = sorted(set(panel) - set(reference))[:3]
        only_b = sorted(set(reference) - set(panel))[:3]
        raise PanelInvalid(f"{name}: world identity sets differ despite equal counts; "
                           f"only here {only_a}, only in reference {only_b}")
    return True


def paired(a_reps, b_reps, tasks, stratify):
    """Delegate to the shared, tested estimator. `b_reps` may be one or many floor realisations."""
    point, lo, hi, _info = two_stage(a_reps, np.atleast_2d(b_reps), tasks, stratify=stratify)
    return point, lo, hi


def floor_replicates(base: Path, ep: int, tag: str, policy: str, keys):
    """Every floor realisation of this condition, as (R, N) over the given world keys."""
    runs = [base / f"results_null-agent__ep{ep}{tag}_{policy}"]
    for i in (1, 2, 3, 4):
        d = base / f"results_null-agent__ep{ep}{tag}__fr{i}_{policy}"
        if d.exists():
            runs.append(d)
    out = []
    for d in runs:
        panel = load(d)
        if set(keys) <= set(panel):
            out.append([panel[k]["progression"] for k in keys])
    return np.array(out)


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
            # Equal counts are not equal sets. Intersecting here would quietly analyse whatever
            # the panels happen to share; require the identity sets themselves to agree.
            try:
                for i, r in enumerate(runs):
                    require_identity_match(f"{env}/{label}/{floor_pol}/run{i}", r, floor, expected)
            except PanelInvalid as exc:
                rep["endpoints"].append({
                    "environment": env, "model": label, "policy": floor_pol,
                    "status": "IDENTITY MISMATCH - not estimated", "identity_mismatch": str(exc)})
                continue
            common = sorted(set(floor).intersection(*(set(r) for r in runs)))
            assert len(common) == expected, "identity check passed but the join is short"
            tasks = [floor[k]["task"] for k in common]
            A = np.array([[r[k]["progression"] for k in common] for r in runs])
            B = floor_replicates(base, ep, TAG, floor_pol, common)
            point, lo, hi = paired(A, B, tasks, strat)
            subs = int(sum(sum(r[k]["subs"] for k in common) for r in runs))
            rep["endpoints"].append({
                "environment": env, "model": label, "policy": floor_pol,
                "paired_worlds": len(common), "replicates": len(runs),
                "model_mean": float(A.mean()), "floor_mean": float(B.mean()),
                "floor_replicates": int(B.shape[0]),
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
