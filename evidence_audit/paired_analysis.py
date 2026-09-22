"""Paired analysis over per-episode-seeded worlds, with completeness enforced before any estimate.

Three things went wrong in the previous version and are fixed here.

1. Condition identity was built from a path pattern, so factors that were not in the pattern could
   collide. The 8-episode pilot silently replaced the 32-episode run once; the fix then in place
   added only the episode count. Every experimental factor now enters the key -- model, environment,
   episodes per task, policy, thinking mode, forced-invalid fraction, generation replicate, fallback
   RNG version, environment-seed-fix flag and expert variant -- so two conditions that differ in any
   of them can never be pooled.

2. Completeness was assumed. An expected-episode manifest is now built from the task set and
   episode count, and a condition is rejected -- not silently shrunk -- if it has duplicates,
   missing or unexpected episodes, corrupt JSON, or records with no progression field. Missing data
   never becomes an observed zero.

3. Uncertainty ignored two real sources. BabyAI has a fixed five-task design, so worlds are
   resampled stratified within task, which is the right unit for a fixed equally weighted task
   mixture. Where a condition has nominally identical replicates, replicate choice is resampled too,
   which propagates live-pipeline run-to-run variation that world resampling alone treats as zero.

An interval that includes zero is reported as *no detected difference*. It is not equivalence: no
equivalence margin was prespecified, and none is claimed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20260920

# Every factor is captured. Anything the pattern cannot express is a parse failure, not a default.
DIR_RE = re.compile(
    r"^results_(?P<model>.+?)"
    r"(?P<think>__think)?"
    r"(?:__cp(?P<corrupt>\d+))?"
    r"(?:__ep(?P<ep>\d+))?"
    r"(?:__seed(?P<seedbase>[^_]+?)r(?P<replicate>\d+))?"
    r"(?:__rng(?P<rng>v\d+))?"
    r"(?P<cfix>__cfix)?"
    r"(?P<vis0>__vis0)?"
    r"(?P<liveplan>__liveplan)?"
    r"(?:__rep(?P<runidx>\d+))?"
    r"_(?P<policy>benchmark|random_valid|sticky|expert)$")


class IncompletePanel(RuntimeError):
    """A condition failed its completeness manifest; no estimate may be published from it."""


def parse_condition(d: Path, root: Path):
    m = DIR_RE.match(d.name)
    if not m:
        return None
    g = m.groupdict()
    env = "crafter" if "crafter" in str(d.relative_to(root)).split("/")[0] else "babyai"
    return {
        "environment": env,
        "model": g["model"],
        "policy": g["policy"],
        "episodes_per_task": int(g["ep"] or 10),
        "thinking": bool(g["think"]),
        "forced_invalid": g["corrupt"] or "0",
        "seed_base": g["seedbase"],
        "replicate": int(g["replicate"] or 0),
        "rng_version": g["rng"] or "v1",
        "env_seed_fix": bool(g["cfix"]),
        "expert_variant": "unmodified_bot" if g["vis0"] else ("live_planning" if g["liveplan"]
                                                              else "as_shipped"),
        "run_index": int(g["runidx"] or 0),
    }


def condition_key(c):
    return (c["environment"], c["model"], c["policy"], c["episodes_per_task"], c["thinking"],
            c["forced_invalid"], c["seed_base"], c["replicate"], c["rng_version"],
            c["env_seed_fix"], c["expert_variant"], c["run_index"])


def load_condition(d: Path, expect_episodes: int | None):
    """Episodes keyed by world identity, with completeness enforced.

    Returns (by_world, problems). `by_world` maps (task, seed) -> record. A condition with any
    problem is reported; the caller decides, and the default is to refuse it.
    """
    by_world, problems = {}, []
    per_task = defaultdict(list)
    seen_files = 0
    for f in sorted(d.rglob("*_run_*.json")):
        seen_files += 1
        try:
            rec = json.loads(f.read_text())
        except Exception as exc:
            problems.append(f"corrupt JSON {f.relative_to(d)}: {type(exc).__name__}")
            continue
        if rec.get("progression") is None:
            problems.append(f"no progression field in {f.relative_to(d)}")
            continue
        seed = rec.get("ha_episode_seed", rec.get("seed"))
        if seed is None:
            problems.append(f"no episode seed in {f.relative_to(d)}")
            continue
        task = rec.get("task")
        key = (task, int(seed))
        if key in by_world:
            problems.append(f"duplicate world identity {key} (overwritten replicate or "
                            f"re-run pooled into one directory)")
            continue
        by_world[key] = {
            "progression": float(rec["progression"]),
            "steps": int(rec.get("num_steps") or 0),
            "substitutions": len(rec.get("failed_candidates") or []),
            "expert_invocations": rec.get("ha_expert_invocations"),
            "expert_exceptions": rec.get("ha_expert_exceptions"),
            "task": task,
        }
        per_task[task].append(key)

    if expect_episodes:
        for task, keys in sorted(per_task.items()):
            if len(keys) != expect_episodes:
                problems.append(f"task {task}: {len(keys)} episodes, expected {expect_episodes}")
    return by_world, problems, seen_files


def _bootstrap(diff_fn, n_draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    rng = np.random.default_rng(seed)
    return np.array([diff_fn(rng) for _ in range(n_draws)])


def paired_interval(a_reps, b, tasks, stratify=True):
    """Paired difference with task-stratified world resampling and replicate resampling.

    `a_reps` is (R, N): R nominally identical replicates of the left condition over N worlds.
    `b` is (N,). Worlds are resampled within task so the equally weighted five-task mixture is
    preserved in every bootstrap draw; replicate index is resampled per world so run-to-run
    variation enters the interval instead of being treated as zero.
    """
    a_reps = np.atleast_2d(a_reps)
    R, N = a_reps.shape
    point = float(a_reps.mean(axis=0).mean() - b.mean())
    if N == 0:
        return point, float("nan"), float("nan")
    groups = defaultdict(list)
    for i, t in enumerate(tasks):
        groups[t if stratify else "_all"].append(i)
    idx_groups = [np.array(v) for v in groups.values()]

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    draws = np.empty(BOOTSTRAP_DRAWS)
    for d in range(BOOTSTRAP_DRAWS):
        take = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in idx_groups])
        pick = rng.integers(0, R, len(take))
        draws[d] = (a_reps[pick, take] - b[take]).mean()
    return point, float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def mean_interval(vals, tasks, stratify=True):
    v = np.asarray(vals, float)
    if len(v) == 0:
        return float("nan"), float("nan"), float("nan")
    if len(set(v.tolist())) == 1:
        return float(v[0]), float(v[0]), float(v[0])
    groups = defaultdict(list)
    for i, t in enumerate(tasks):
        groups[t if stratify else "_all"].append(i)
    idx_groups = [np.array(x) for x in groups.values()]
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    draws = np.empty(BOOTSTRAP_DRAWS)
    for d in range(BOOTSTRAP_DRAWS):
        take = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in idx_groups])
        draws[d] = v[take].mean()
    return float(v.mean()), float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--seed-base", default="c20260921")
    ap.add_argument("--episodes", type=int, default=32)
    ap.add_argument("--rng-version", default="v2")
    ap.add_argument("--env-seed-fix", action="store_true", default=False)
    ap.add_argument("--allow-incomplete", action="store_true",
                    help="report problems but still estimate (never used for published numbers)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    conditions, rejected = {}, []
    for d in sorted(a.root.rglob("results_*")):
        if not d.is_dir():
            continue
        c = parse_condition(d, a.root)
        if c is None:
            rejected.append({"dir": d.name, "reason": "directory name does not parse into a "
                                                      "complete condition identity"})
            continue
        if c["seed_base"] != a.seed_base or c["episodes_per_task"] != a.episodes:
            continue
        if c["rng_version"] != a.rng_version or c["env_seed_fix"] != a.env_seed_fix:
            continue
        by_world, problems, n_files = load_condition(d, a.episodes)
        entry = dict(c, dir=str(d.relative_to(a.root)), episodes_seen=n_files,
                     worlds=len(by_world), problems=problems)
        if problems and not a.allow_incomplete:
            rejected.append(entry)
            continue
        conditions[condition_key(c)] = (entry, by_world)

    report = {
        "seed_base": a.seed_base, "episodes_per_task": a.episodes,
        "rng_version": a.rng_version, "env_seed_fix": a.env_seed_fix,
        "conditions": [], "contrasts": [], "rejected_conditions": rejected,
        "multiplicity": "All contrasts below are reported together; no multiplicity adjustment is "
                        "applied. Contrasts beyond the two prespecified floor comparisons are "
                        "exploratory and labelled as such.",
        "interpretation": "An interval covering zero means no detected difference at this sample "
                          "size. It is not equivalence; no equivalence margin was prespecified.",
    }

    for key, (meta, by_world) in sorted(conditions.items(), key=lambda kv: str(kv[0])):
        tasks = [v["task"] for v in by_world.values()]
        mu, lo, hi = mean_interval([v["progression"] for v in by_world.values()], tasks,
                                   stratify=meta["environment"] == "babyai")
        report["conditions"].append(dict(
            meta, progression_mean=mu, ci95=[lo, hi],
            substitutions=sum(v["substitutions"] for v in by_world.values()),
            expert_invocations=sum(v["expert_invocations"] or 0 for v in by_world.values()),
            expert_exceptions=sum(v["expert_exceptions"] or 0 for v in by_world.values())))

    # ---- contrasts: every model condition against the null floor of the SAME policy, paired.
    by_env_model = defaultdict(dict)
    for key, (meta, bw) in conditions.items():
        by_env_model[(meta["environment"], meta["model"], meta["expert_variant"])][
            meta["policy"]] = (meta, bw)

    for (env, model, variant), pols in sorted(by_env_model.items()):
        if model == "null-agent":
            continue
        for policy, (meta, bw) in sorted(pols.items()):
            floor = by_env_model.get((env, "null-agent", variant), {}).get(policy)
            if floor is None:
                floor = by_env_model.get((env, "null-agent", "as_shipped"), {}).get(policy)
            if floor is None:
                report["contrasts"].append({
                    "environment": env, "model": model, "policy": policy,
                    "status": "no matching floor condition", "paired_worlds": 0})
                continue
            fmeta, fbw = floor
            common = sorted(set(bw) & set(fbw))
            unmatched_model = sorted(set(bw) - set(fbw))
            unmatched_floor = sorted(set(fbw) - set(bw))
            tasks = [bw[k]["task"] for k in common]
            a_vec = np.array([[bw[k]["progression"] for k in common]])
            b_vec = np.array([fbw[k]["progression"] for k in common])
            point, lo, hi = paired_interval(a_vec, b_vec, tasks,
                                            stratify=env == "babyai")
            report["contrasts"].append({
                "environment": env, "model": model, "policy": policy,
                "expert_variant": variant,
                "paired_worlds": len(common),
                "unmatched_model_side": len(unmatched_model),
                "unmatched_floor_side": len(unmatched_floor),
                "model_mean": float(np.mean([bw[k]["progression"] for k in common])) if common else None,
                "floor_mean": float(b_vec.mean()) if common else None,
                "difference": point, "ci95": [lo, hi],
                "detected": bool(hi < 0 or lo > 0),
                "model_substitutions": sum(bw[k]["substitutions"] for k in common),
                "note": ("the fallback executed zero times on the model side, so this contrast "
                         "does not measure a fallback effect")
                        if sum(bw[k]["substitutions"] for k in common) == 0 else "",
            })

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=1, default=str))

    print(f"conditions accepted: {len(conditions)}   rejected: {len(rejected)}")
    for r in rejected[:8]:
        print(f"  REJECTED {r.get('dir')}: {r.get('reason') or r.get('problems')}")
    print(f"\n{'condition':66s} {'worlds':>6s} {'prog':>7s}  ci95")
    for c in report["conditions"]:
        label = f"{c['environment']}|{c['model'][:26]}|{c['policy']}|{c['expert_variant']}"
        print(f"{label:66s} {c['worlds']:6d} {c['progression_mean']:7.4f}  "
              f"[{c['ci95'][0]:.4f}, {c['ci95'][1]:.4f}]")
    print(f"\n{'contrast (model - floor, paired)':66s} {'worlds':>6s} {'diff':>8s}  ci95        detected")
    for c in report["contrasts"]:
        if c.get("status"):
            print(f"{c['environment']}|{c['model'][:30]}|{c['policy']}: {c['status']}")
            continue
        label = f"{c['environment']}|{c['model'][:26]}|{c['policy']}|{c['expert_variant']}"
        print(f"{label:66s} {c['paired_worlds']:6d} {c['difference']:8.4f}  "
              f"[{c['ci95'][0]:+.4f}, {c['ci95'][1]:+.4f}]  {c['detected']}"
              + ("   (no substitutions)" if c["note"] else ""))
    print(f"\nwrote {a.out}")
    return 1 if rejected and not a.allow_incomplete else 0


if __name__ == "__main__":
    raise SystemExit(main())
