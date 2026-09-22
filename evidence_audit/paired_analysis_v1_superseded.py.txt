"""Section 6: analyse the per-episode-seeded runs as a PAIRED comparison over worlds.

The superseded analysis pooled episode files that were all the same world, so its intervals
described repeated draws from one configuration rather than variation across worlds. Here every
condition is evaluated on the same set of seeded worlds and compared within world identity.

Estimand: the mean difference in episode progression between two fallback policies, over the
population of worlds the seed base defines, equally weighted per world.
Uncertainty: paired bootstrap over WORLD IDENTITIES (2,000 replicates, seed 20260920). Resampling
worlds, not episode files, is what makes the interval a statement about worlds.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

DIR_RE = re.compile(r"results_(?P<model>.+?)(?P<think>__think)?(?:__cp[\d]+)?(?:__ep(?P<ep>\d+))?"
                    r"(?:__seed(?P<seedbase>[^_]+?)r(?P<rep>\d+))?(?:__rep\d+)?"
                    r"_(?P<policy>benchmark|random_valid|sticky|expert)$")


def load_condition(d: Path):
    """Episodes of one (model, policy) condition, keyed by world identity."""
    out = {}
    for f in d.rglob("*_run_*.json"):
        try:
            rec = json.loads(f.read_text())
        except Exception:
            continue
        idx = int(f.stem.rsplit("_run_", 1)[1])
        # World identity is the environment seed the harness actually used, not the file position.
        seed = rec.get("ha_episode_seed", rec.get("seed"))
        if seed is None:
            continue
        out[(rec.get("task"), int(seed))] = {
            "progression": float(rec.get("progression") or 0.0),
            "episode_return": float(rec.get("episode_return") or 0.0),
            "steps": int(rec.get("num_steps") or 0),
            "substitutions": len(rec.get("failed_candidates") or []),
            "episode_idx": idx,
            "expert_exceptions": rec.get("ha_expert_exceptions"),
            "expert_invocations": rec.get("ha_expert_invocations"),
        }
    return out


def paired_bootstrap(a: np.ndarray, b: np.ndarray, draws=2000, seed=20260920):
    """CI for mean(a) - mean(b) resampling PAIRS, so the pairing is preserved in every replicate."""
    rng = np.random.default_rng(seed)
    n = len(a)
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    idx = rng.integers(0, n, size=(draws, n))
    diffs = (a[idx] - b[idx]).mean(axis=1)
    point = float((a - b).mean())
    return point, float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def mean_ci(x: np.ndarray, draws=2000, seed=20260920):
    rng = np.random.default_rng(seed)
    n = len(x)
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    if len(set(x.tolist())) == 1:  # a constant arm has no sampling variation to report
        v = float(x[0])
        return v, v, v
    m = x[rng.integers(0, n, size=(draws, n))].mean(axis=1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--seed-base", default="c20260921")
    ap.add_argument("--episodes", type=int, default=32,
                    help="episodes per task; conditions with any other count are excluded")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    conditions = {}
    for d in sorted(a.root.rglob("results_*")):
        if not d.is_dir():
            continue
        m = DIR_RE.match(d.name)
        if not m or m.group("seedbase") != a.seed_base:
            continue
        # Episodes-per-task is part of the condition's identity. Without it the 8-episode pilot
        # and the 32-episode run collide on the same key and one silently replaces the other,
        # which is how the floor comparison below ended up on 40 worlds instead of 160.
        ep = int(m.group("ep") or 10)
        if a.episodes and ep != a.episodes:
            continue
        env = "crafter" if "crafter" in str(d.relative_to(a.root)) else "babyai"
        eps = load_condition(d)
        if eps:
            conditions[(env, m.group("model"), ep, m.group("policy"))] = eps

    report = {"seed_base": a.seed_base, "conditions": {}, "paired": [], "floors": []}
    for (env, model, ep, policy), eps in sorted(conditions.items()):
        prog = np.array([v["progression"] for v in eps.values()])
        mean, lo, hi = mean_ci(prog)
        report["conditions"][f"{env}|{model}|ep{ep}|{policy}"] = {
            "worlds": len(eps), "progression_mean": mean, "ci95": [lo, hi],
            "mean_substitutions": float(np.mean([v["substitutions"] for v in eps.values()])),
            "expert_exceptions": sum(v["expert_exceptions"] or 0 for v in eps.values())
            if any(v["expert_exceptions"] is not None for v in eps.values()) else None,
            "expert_invocations": sum(v["expert_invocations"] or 0 for v in eps.values())
            if any(v["expert_invocations"] is not None for v in eps.values()) else None,
        }

    # ---- paired contrasts within (environment, model), and each model against the floor
    envs_models = sorted({(e, m, ep) for (e, m, ep, _) in conditions})
    for env, model, ep in envs_models:
        pols = {p: eps for (e, mm, ee, p), eps in conditions.items()
                if e == env and mm == model and ee == ep}
        base = pols.get("benchmark")
        if base is None:
            continue
        for p, eps in sorted(pols.items()):
            if p == "benchmark":
                continue
            common = sorted(set(base) & set(eps))
            av = np.array([eps[k]["progression"] for k in common])
            bv = np.array([base[k]["progression"] for k in common])
            point, lo, hi = paired_bootstrap(av, bv)
            report["paired"].append({
                "environment": env, "model": model, "contrast": f"{p} - benchmark",
                "paired_worlds": len(common),
                "unpaired_left": len(set(eps) - set(base)),
                "unpaired_right": len(set(base) - set(eps)),
                "mean_difference": point, "ci95": [lo, hi],
                "better": int((av > bv).sum()), "worse": int((av < bv).sum()),
                "equal": int((av == bv).sum()),
            })
        # model vs the null-agent floor on the SAME worlds, per policy
        for p, eps in sorted(pols.items()):
            floor = conditions.get((env, "null-agent", ep, p))
            if floor is None or model == "null-agent":
                continue
            common = sorted(set(eps) & set(floor))
            av = np.array([eps[k]["progression"] for k in common])
            fv = np.array([floor[k]["progression"] for k in common])
            point, lo, hi = paired_bootstrap(av, fv)
            report["floors"].append({
                "environment": env, "model": model, "policy": p,
                "paired_worlds": len(common), "model_minus_floor": point, "ci95": [lo, hi],
                "model_mean": float(av.mean()) if len(av) else float("nan"),
                "floor_mean": float(fv.mean()) if len(fv) else float("nan"),
            })

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2))

    print(f"{'condition':58s} {'worlds':>6s} {'progression':>12s}  ci95")
    for k, v in report["conditions"].items():
        print(f"{k:58s} {v['worlds']:6d} {v['progression_mean']:12.3f}  "
              f"[{v['ci95'][0]:.3f}, {v['ci95'][1]:.3f}]")
    print(f"\n{'paired contrast':46s} {'env':8s} {'worlds':>6s} {'diff':>8s}  ci95        b/w/e")
    for r in report["paired"]:
        print(f"{r['model'][:28]+' | '+r['contrast']:46s} {r['environment']:8s} "
              f"{r['paired_worlds']:6d} {r['mean_difference']:8.3f}  "
              f"[{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}]  "
              f"{r['better']}/{r['worse']}/{r['equal']}")
    print(f"\n{'model vs harness floor (same worlds)':46s} {'env':8s} {'worlds':>6s} {'diff':>8s}  ci95")
    for r in report["floors"]:
        print(f"{r['model'][:28]+' | '+r['policy']:46s} {r['environment']:8s} "
              f"{r['paired_worlds']:6d} {r['model_minus_floor']:8.3f}  "
              f"[{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}]")
    print(f"\nwrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
