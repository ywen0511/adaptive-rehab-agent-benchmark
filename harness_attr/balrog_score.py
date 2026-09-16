"""Summarise the BALROG arm: per model and default policy, the measured progression and the substitution share."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import numpy as np

from followup24.stage_c import write_csv
from harness_attr.release import ALLOWED_MODELS

# The BALROG job names result directories with "/" replaced by "-", which is lossy (organisation names contain
# dashes too). Recover the real model id by matching against the allowlist instead of guessing.
SAFE_TO_MODEL = {m.replace("/", "-"): m for m in ALLOWED_MODELS}

RESULT_DIR = re.compile(
    r"results_(.+?)(__think)?(?:__cp(\d+))?(?:__ep(\d+))?(?:__rep(\d+))?"
    r"_(benchmark|random_valid|sticky|expert)$")


def episodes_of(results_dir: Path):
    out = []
    for f in sorted(results_dir.rglob("*_run_*.json")):
        try:
            d = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        out.append({"task": d.get("task"), "progression": float(d.get("progression") or 0.0),
                    "episode_return": float(d.get("episode_return") or 0.0), "steps": int(d.get("num_steps") or 0),
                    "substitutions": len(d.get("failed_candidates") or []),
                    "input_tokens": int(d.get("input_tokens") or 0), "output_tokens": int(d.get("output_tokens") or 0),
                    "seed": d.get("seed")})
    return out


def bootstrap(values, draws=2000, seed=0):
    v = np.asarray(values, float)
    if len(v) < 2:
        return float(v.mean()) if len(v) else math.nan, math.nan, math.nan
    rng = np.random.default_rng(seed)
    stats = v[rng.integers(0, len(v), size=(draws, len(v)))].mean(1)
    lo, hi = np.quantile(stats, [0.025, 0.975])
    return float(v.mean()), float(lo), float(hi)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args(argv)
    root = args.run_dir / "balrog"
    # Top-level result dirs are the BabyAI arm; other environments live in a per-environment subdirectory.
    candidates = [(d, "babyai") for d in sorted(root.glob("results_*"))]
    for sub in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("results_")):
        candidates += [(d, sub.name) for d in sorted(sub.glob("results_*"))]
    rows, per_task = [], []
    for d, env in candidates:
        m = RESULT_DIR.match(d.name)
        if not m:
            continue
        raw = m.group(1)
        model, policy = SAFE_TO_MODEL.get(raw, raw.replace("--", "/")), m.group(6)
        thinking = m.group(2) is not None
        # The directory tag is the fraction with its decimal point removed ("0.25" -> "025", "1.0" -> "10"),
        # so the first digit is the integer part.
        corrupt = float(m.group(3)[0] + "." + m.group(3)[1:]) if m.group(3) else 0.0
        episodes_per_task = int(m.group(4)) if m.group(4) else 10
        replicate = int(m.group(5)) if m.group(5) else 0
        eps = episodes_of(d)
        if not eps:
            continue
        steps = sum(e["steps"] for e in eps)
        subs = sum(e["substitutions"] for e in eps)
        mean, lo, hi = bootstrap([e["progression"] for e in eps])
        rows.append({"model_id": model, "env": env, "thinking": int(thinking), "forced_invalid_rate": corrupt, "replicate": replicate, "episodes_per_task": episodes_per_task, "policy": policy, "episodes": len(eps),
                     "mean_progress": mean, "ci95_lo": lo, "ci95_hi": hi,
                     "mean_return": float(np.mean([e["episode_return"] for e in eps])), "steps": steps,
                     "substitutions": subs, "invalid_rate": subs / max(steps, 1),
                     "input_tokens": sum(e["input_tokens"] for e in eps),
                     "output_tokens": sum(e["output_tokens"] for e in eps)})
        tasks = {}
        for e in eps:
            tasks.setdefault(e["task"], []).append(e)
        for task, g in sorted(tasks.items()):
            per_task.append({"model_id": model, "env": env, "thinking": int(thinking), "forced_invalid_rate": corrupt, "policy": policy, "task": task, "episodes": len(g),
                             "mean_progress": float(np.mean([x["progression"] for x in g])),
                             "steps": sum(x["steps"] for x in g),
                             "substitutions": sum(x["substitutions"] for x in g)})
    # Validation: a default policy can only change a run in which it actually fires. Any two policies compared on
    # the same model with zero substitutions must therefore report identical scores. This check is what caught an
    # earlier expert-default implementation that perturbed the environment even when it never substituted.
    checks, by_model = [], {}
    for r in rows:
        if not r["substitutions"] and not r["forced_invalid_rate"] and not r["thinking"] and not r["replicate"]:
            by_model.setdefault((r["model_id"], r["env"]), {})[r["policy"]] = r["mean_progress"]
    for (model, env), got in sorted(by_model.items()):
        if len(got) > 1:
            values = sorted(set(round(v, 12) for v in got.values()))
            checks.append({"model_id": model, "env": env, "policies": "|".join(sorted(got)),
                           "distinct_scores": len(values), "agree": int(len(values) == 1),
                           "scores": "|".join("%s=%.4f" % (k, got[k]) for k in sorted(got))})
    write_csv(args.report / "no_substitution_agreement.csv", checks or [{"note": "none"}])
    bad = [c for c in checks if not c["agree"]]
    print(json.dumps({"no_substitution_checks": len(checks), "disagreeing": len(bad),
                      "note": "differences here are bounded by the benchmark's run-to-run variation; compare each "
                              "against run_order_control.csv before reading one as an effect"}))
    for c in bad:
        print("  NO-SUBSTITUTION DIFFERENCE (check against run_order_control.csv) %s %s"
              % (c["model_id"], c["scores"]))
    args.report.mkdir(parents=True, exist_ok=True)
    write_csv(args.report / "balrog_summary.csv", rows)
    write_csv(args.report / "balrog_per_task.csv", per_task)
    print(json.dumps({"rows": len(rows), "runs": sorted({r["env"] + ":" + r["model_id"] + ("+think" if r["thinking"] else "") + ("+cp%g" % r["forced_invalid_rate"] if r["forced_invalid_rate"] else "") + ("+rep%d" % r["replicate"] if r["replicate"] else "") + "/" + r["policy"] for r in rows})}, indent=1))
    for r in rows:
        print("%-28s%-7s %-14s eps=%3d progress=%.4f [%.4f, %.4f] invalid_rate=%.3f steps=%d" % (
            r["model_id"], "+think" if r["thinking"] else "", r["policy"], r["episodes"], r["mean_progress"], r["ci95_lo"], r["ci95_hi"],
            r["invalid_rate"], r["steps"]))


if __name__ == "__main__":
    main()
