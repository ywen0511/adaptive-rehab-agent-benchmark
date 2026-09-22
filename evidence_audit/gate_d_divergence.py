"""Gate D: locate the first divergence between conditions that executed ZERO substitutions.

Qwen3.5-9B ran BabyAI under three fallback policies with 0 substitutions in all three, yet the
three conditions report different mean progression. A fallback that never executed cannot explain
that. This traces where the trajectories actually separate.

The decisive question is whether the first difference appears at step 0. Episodes are paired by the
environment seed the harness recorded, so at step 0 every condition stands in the same world and has
seen the same observation; the action at step 0 is the model's own first decision, taken before any
fallback could possibly intervene. A difference there is attributable to the model/serving stack,
not to the harness.

What this cannot establish: the raw requests and responses were not saved, so the *cause* of the
serving nondeterminism (batching, continuous-batching order, numerics) is not identifiable from
preserved evidence. That is an unresolved uncertainty, recorded as one -- not evidence of
nondeterminism in general, and not evidence of determinism.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def episodes(cond_dir: Path):
    """Map world identity -> (episode json, trajectory rows)."""
    out = {}
    for j in cond_dir.rglob("*_run_*.json"):
        try:
            rec = json.loads(j.read_text())
        except Exception:
            continue
        c = j.with_suffix(".csv")
        rows = []
        if c.exists():
            with open(c, newline="") as fh:
                rows = list(csv.DictReader(fh))
        out[(rec.get("task"), int(rec.get("ha_episode_seed", rec.get("seed"))))] = (rec, rows)
    return out


def first_divergence(traces):
    """Index of the first step at which the executed actions differ across conditions."""
    n = min(len(t) for t in traces)
    for i in range(n):
        acts = {t[i].get("Action") for t in traces}
        if len(acts) > 1:
            return i, acts
    lens = {len(t) for t in traces}
    if len(lens) > 1:
        return n, {"<episode ended at different steps>"}
    return None, set()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--model", default="Qwen-Qwen3.5-9B")
    ap.add_argument("--conditions", nargs="+", default=["benchmark", "random_valid", "expert"])
    ap.add_argument("--tag", default="__ep32__seedc20260921r0")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    conds = {}
    for c in a.conditions:
        d = a.root / f"results_{a.model}{a.tag}_{c}"
        if not d.exists():
            continue
        conds[c] = episodes(d)
    if len(conds) < 2:
        raise SystemExit(f"need at least two conditions, found {list(conds)}")

    common = sorted(set.intersection(*(set(v) for v in conds.values())))
    report = {
        "model": a.model, "conditions": list(conds), "paired_worlds": len(common),
        "substitutions_by_condition": {c: sum(len(r[0].get("failed_candidates") or [])
                                              for r in v.values())
                                       for c, v in conds.items()},
        "cases": [], "summary": {},
    }

    div_at = Counter()
    differing = same = 0
    prog_differs = 0
    for key in common:
        traces = [conds[c][key][1] for c in conds]
        recs = [conds[c][key][0] for c in conds]
        if any(not t for t in traces):
            div_at["<no trajectory saved>"] += 1
            continue
        idx, acts = first_divergence(traces)
        progs = {c: float(conds[c][key][0].get("progression") or 0) for c in conds}
        if idx is None:
            same += 1
            div_at["identical"] += 1
        else:
            differing += 1
            div_at[idx] += 1
        if len(set(progs.values())) > 1:
            prog_differs += 1
        if idx is not None and len(report["cases"]) < 12:
            report["cases"].append({
                "task": key[0].split("/")[-1], "seed": key[1],
                "first_divergent_step": idx,
                "actions_at_that_step": sorted(str(x) for x in acts),
                "steps_by_condition": {c: len(conds[c][key][1]) for c in conds},
                "progression_by_condition": progs,
                # The episode records carry a total substitution count, not a per-step flag, so
                # "substitutions before this step" is not recoverable per step. It does not need
                # to be here: the conditions compared below have zero substitutions in total.
                "substitutions_total": {c: len(conds[c][key][0].get("failed_candidates") or [])
                                        for c in conds},
            })

    report["summary"] = {
        "worlds_with_identical_action_sequences": same,
        "worlds_that_diverge": differing,
        "worlds_with_differing_progression": prog_differs,
        "first_divergence_step_histogram": {str(k): v for k, v in sorted(
            div_at.items(), key=lambda kv: (isinstance(kv[0], str), kv[0]))},
        "diverged_at_step_0": div_at.get(0, 0),
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=1))

    print(f"model {a.model}  conditions {list(conds)}  paired worlds {len(common)}")
    print("substitutions:", report["substitutions_by_condition"])
    s = report["summary"]
    print(f"  identical action sequences : {s['worlds_with_identical_action_sequences']}")
    print(f"  diverging                  : {s['worlds_that_diverge']}")
    print(f"  of which at step 0         : {s['diverged_at_step_0']}")
    print(f"  differing progression      : {s['worlds_with_differing_progression']}")
    print("  first-divergence histogram :", s["first_divergence_step_histogram"])
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
