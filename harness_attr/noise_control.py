"""Run-to-run variation of the public benchmark with nothing changed.

Each BALROG invocation writes its own timestamped directory under a results directory. When the same condition is
evaluated more than once, those directories are independent repeats of an identical measurement: same model, same
default policy, same tasks, same seed, same server. The spread across them is the noise floor against which any
intervention must be judged, and it is what tells us which of our own contrasts are interpretable.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from followup24.stage_c import write_csv
from harness_attr.balrog_score import RESULT_DIR, SAFE_TO_MODEL, episodes_of


def evaluations(results_dir: Path):
    """One row per BALROG invocation inside a results directory."""
    out = []
    for sub in sorted(p for p in results_dir.iterdir() if p.is_dir()):
        eps = episodes_of(sub)
        if eps:
            out.append({"evaluation": sub.name, "episodes": len(eps),
                        "progress": sum(e["progression"] for e in eps) / len(eps),
                        "substitutions": sum(e["substitutions"] for e in eps)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args(argv)
    root = args.run_dir / "balrog"
    rows, groups = [], {}
    for d in sorted(root.glob("results_*")):
        m = RESULT_DIR.match(d.name)
        if not m:
            continue
        raw = m.group(1)
        model = SAFE_TO_MODEL.get(raw, raw.replace("--", "/"))
        # Group order follows RESULT_DIR: 1 model, 2 think, 3 forced-invalid, 4 episodes/task, 5 replicate,
        # 6 policy. Episodes per task is part of the condition -- runs at different sizes are not repeats.
        key = (model, m.group(6), m.group(3) or "", int(m.group(4) or 10), bool(m.group(2)))
        for ev in evaluations(d):
            groups.setdefault(key, []).append({**ev, "dir": d.name})
    for (model, policy, cp, episodes_per_task, think), evs in sorted(groups.items()):
        if len(evs) < 2:
            continue
        values = [e["progress"] for e in evs]
        rows.append({"model_id": model, "policy": policy, "forced_invalid": cp,
                     "episodes_per_task": episodes_per_task, "thinking": int(think),
                     "evaluations": len(evs), "min_progress": min(values), "max_progress": max(values),
                     "spread": max(values) - min(values), "mean_progress": statistics.fmean(values),
                     "stdev": statistics.pstdev(values) if len(values) > 1 else 0.0,
                     "all": "|".join("%.4f" % v for v in values)})
    args.report.mkdir(parents=True, exist_ok=True)
    write_csv(args.report / "run_order_control.csv", rows or [{"note": "none"}])
    if rows:
        worst = max(rows, key=lambda r: r["spread"])
        print(json.dumps({"repeated_conditions": len(rows), "max_spread": worst["spread"],
                          "worst": "%s/%s" % (worst["model_id"], worst["policy"]), "values": worst["all"]}))
    else:
        print(json.dumps({"repeated_conditions": 0}))


if __name__ == "__main__":
    main()
