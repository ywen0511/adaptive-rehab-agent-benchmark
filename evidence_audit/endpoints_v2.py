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
import json

# Both production paths must use one estimator: two copies of the same intention
# drift, and the cross-implementation test exists to catch exactly that.
import os as _os
import sys as _sys
from pathlib import Path

import numpy as np

_sys.path.insert(0, _os.environ.get("ARB_REPO", str(Path(__file__).resolve().parents[1])))
from evidence_audit.paired_inference import two_stage  # noqa: E402

DRAWS, SEED = 2000, 20260920
TAG = "__seedc20260921r0__rngv2__cfix"
MODELS = {"Qwen3.5-9B": "Qwen-Qwen3.5-9B", "Llama-3.1-8B": "meta-llama-Llama-3.1-8B-Instruct"}


from evidence_audit.public_panel import (  # noqa: E402
    PanelInvalid,
    PublicStudy,
    load,
    require_identity_match,
)


def paired(a_reps, b_reps, tasks, stratify):
    """Delegate to the shared, tested estimator. `b_reps` may be one or many floor realisations."""
    point, lo, hi, _info = two_stage(a_reps, np.atleast_2d(b_reps), tasks, stratify=stratify)
    return point, lo, hi


def floor_replicates(base, ep, tag, policy, keys, *, loader=load, expected_replicates=5):
    """Require every planned replicate and an exact identity join; never shrink."""
    runs = [base / f"results_null-agent__ep{ep}{tag}_{policy}"]
    runs += [
        base / f"results_null-agent__ep{ep}{tag}__fr{i}_{policy}"
        for i in range(1, expected_replicates)
    ]
    out = []
    for directory in runs:
        panel = loader(directory)
        require_identity_match(directory.name, panel, keys, len(keys))
        out.append([panel[k]["progression"] for k in keys])
    return np.array(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--panel-manifest", type=Path, required=True)
    a = ap.parse_args(argv)
    study = PublicStudy(a.root, a.panel_manifest)
    load = study.load
    rep = {
        "validation": study.receipt(),
        "endpoints": [],
        "reproducibility": [],
        "substitutions": [],
    }

    for env, base, ep, floor_pol, strat in (
        ("babyai", a.root, 32, "expert", True),
        ("crafter", a.root / "crafter", 128, "random_valid", False),
    ):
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
                rep["endpoints"].append(
                    {"environment": env, "model": label, "status": "model condition missing"}
                )
                continue
            # Completeness guard. The preregistration fixes the episode count; a condition that is
            # still being written has fewer worlds, and estimating from it would report a partial
            # run as a result. Refuse rather than estimate.
            expected = ep * (5 if env == "babyai" else 1)
            incomplete = [(i, len(r)) for i, r in enumerate(runs) if len(r) != expected]
            if incomplete or len(floor) != expected or len(runs) != 2:
                raise PanelInvalid(f"{env}/{label}: incomplete required endpoint")
            for i, r in enumerate(runs):
                require_identity_match(f"{env}/{label}/run{i}", r, floor, expected)
            common = sorted(set(floor).intersection(*(set(r) for r in runs)))
            assert len(common) == expected, "identity check passed but the join is short"
            tasks = [floor[k]["task"] for k in common]
            A = np.array([[r[k]["progression"] for k in common] for r in runs])
            B = floor_replicates(
                base,
                ep,
                TAG,
                floor_pol,
                common,
                loader=load,
                expected_replicates=5 if env == "crafter" else 1,
            )
            point, lo, hi = paired(A, B, tasks, strat)
            subs = int(sum(sum(r[k]["subs"] for k in common) for r in runs))
            rep["endpoints"].append(
                {
                    "environment": env,
                    "model": label,
                    "policy": floor_pol,
                    "paired_worlds": len(common),
                    "replicates": len(runs),
                    "model_mean": float(A.mean()),
                    "floor_mean": float(B.mean()),
                    "floor_replicates": int(B.shape[0]),
                    "difference": point,
                    "ci95": [lo, hi],
                    "detected": bool(hi < 0 or lo > 0),
                    "model_substitutions_total": subs,
                    "fallback_actually_executed": subs > 0,
                }
            )

            # endpoint 3: same-condition reproducibility across the two runs
            if len(runs) == 2:
                keys = sorted(set(runs[0]) & set(runs[1]))
                with_acts = [k for k in keys if runs[0][k]["actions"] and runs[1][k]["actions"]]
                same_act = sum(
                    1 for k in with_acts if runs[0][k]["actions"] == runs[1][k]["actions"]
                )
                same_prog = sum(
                    1 for k in keys if runs[0][k]["progression"] == runs[1][k]["progression"]
                )
                rep["reproducibility"].append(
                    {
                        "environment": env,
                        "model": label,
                        "policy": floor_pol,
                        "worlds": len(keys),
                        "identical_action_sequence": same_act,
                        "compared_action_sequences": len(with_acts),
                        "identical_progression": same_prog,
                        "substitutions_total": subs,
                    }
                )

        # endpoint 4: substitutions by condition
        for label, model in MODELS.items():
            for pol in (
                ("benchmark", "random_valid", "expert")
                if env == "babyai"
                else ("benchmark", "random_valid")
            ):
                for suffix in ("", "__rep1"):
                    m = load(base / f"results_{model}__ep{ep}{TAG}{suffix}_{pol}")
                    if m:
                        rep["substitutions"].append(
                            {
                                "environment": env,
                                "model": label,
                                "policy": pol,
                                "run": 1 if suffix else 0,
                                "worlds": len(m),
                                "substitutions": sum(v["subs"] for v in m.values()),
                                "progression_mean": float(
                                    np.mean([v["progression"] for v in m.values()])
                                ),
                            }
                        )

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rep, indent=1))

    print("=== ENDPOINT 1/2: model - floor, paired, stratified, replicate-resampled ===")
    for e in rep["endpoints"]:
        if e.get("status"):
            print(f"  {e['environment']:8s} {e.get('model', '-'):14s} {e['status']}")
            continue
        print(
            f"  {e['environment']:8s} {e['model']:14s} vs {e['policy']:12s} "
            f"worlds={e['paired_worlds']:4d} reps={e['replicates']} "
            f"diff={e['difference']:+.4f} [{e['ci95'][0]:+.4f}, {e['ci95'][1]:+.4f}] "
            f"detected={e['detected']}"
            + ("" if e["fallback_actually_executed"] else "  [fallback never executed]")
        )
    print("\n=== ENDPOINT 3: same-condition reproducibility (two runs, identical worlds) ===")
    for r in rep["reproducibility"]:
        print(
            f"  {r['environment']:8s} {r['model']:14s} {r['policy']:12s} "
            f"identical actions {r['identical_action_sequence']}/{r['compared_action_sequences']}"
            f"   identical progression {r['identical_progression']}/{r['worlds']}"
        )
    print("\n=== ENDPOINT 4: substitutions by condition ===")
    for s in rep["substitutions"]:
        print(
            f"  {s['environment']:8s} {s['model']:14s} {s['policy']:12s} run{s['run']} "
            f"worlds={s['worlds']:4d} subs={s['substitutions']:6d} "
            f"prog={s['progression_mean']:.4f}"
        )
    print("\nwrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
