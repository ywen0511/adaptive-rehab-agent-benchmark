"""Verify that per-episode seeding produced genuinely distinct, correctly paired worlds.

Three independent checks, none of which trusts a field we wrote ourselves:
  1. The seed BALROG recorded equals the seed our hash function specifies for that episode.
  2. Episode i is the SAME world in every condition (same recorded seed AND same mission).
  3. Distinct episodes are distinct worlds: instantiating BabyAI at the recorded seed reproduces
     the recorded mission, and initial states differ across episodes.
Check 3 is the one that links "recorded seed" to "world actually used": if the harness had used a
different seed, the mission generated at the recorded seed would not match what was written.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

BASE = "c20260921"
ROOT = Path(os.environ.get(
    "ARB_RUN_ROOT",
    str(Path(__file__).resolve().parents[1]
        / "outputs/runs/harness_attr_20260916T034836Z/balrog")))
DIRS = {p.name.rsplit("_", 1)[-1]: p for p in ROOT.glob("results_null-agent__ep8__seedc20260921r0_*")}


def episode_seed(env_name, task, episode_idx, replicate, base):
    key = f"{base}/{env_name}/{task}/{int(episode_idx)}/{int(replicate)}"
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big")


def load(policy_dir):
    out = {}
    for f in policy_dir.rglob("*_run_*.json"):
        d = json.loads(f.read_text())
        idx = int(f.stem.rsplit("_run_", 1)[1])
        out[(d["task"], idx)] = d
    return out


by_policy = {pol: load(p) for pol, p in sorted(DIRS.items())}
print("conditions:", {k: len(v) for k, v in by_policy.items()})

fail = 0

# ---- check 1: recorded seed == specified seed
bad = []
for pol, eps in by_policy.items():
    for (task, idx), d in eps.items():
        want = episode_seed("babyai", task, idx, 0, BASE)
        if int(d["seed"]) != want:
            bad.append((pol, task, idx, d["seed"], want))
print(f"check 1  recorded seed == hash(base,env,task,idx,rep): {'PASS' if not bad else 'FAIL'}"
      f"  ({sum(len(v) for v in by_policy.values())} episodes)")
if bad:
    fail = 1
    for b in bad[:5]:
        print("   mismatch", b)

# ---- check 2: pairing across conditions
keys = [set(v) for v in by_policy.values()]
common = set.intersection(*keys) if keys else set()
union = set.union(*keys) if keys else set()
mismatch = []
for k in sorted(common):
    seeds = {pol: int(by_policy[pol][k]["seed"]) for pol in by_policy}
    missions = {pol: by_policy[pol][k]["mission"] for pol in by_policy}
    if len(set(seeds.values())) != 1 or len(set(missions.values())) != 1:
        mismatch.append((k, seeds, missions))
print(f"check 2  episode i is the same world in all {len(by_policy)} conditions: "
      f"{'PASS' if (not mismatch and common == union) else 'FAIL'}"
      f"  (paired {len(common)}/{len(union)})")
if mismatch or common != union:
    fail = 1
    for m in mismatch[:5]:
        print("   mismatch", m)

# ---- check 3: the recorded seed really generates the recorded world
sys.path.insert(0, "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark")
try:
    import random

    import numpy as np
    import harness_attr.balrog_patch  # noqa: F401  nle stub + fallback patch
    from omegaconf import OmegaConf

    from balrog.environments import make_env

    cfg = OmegaConf.load("/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src/"
                         "balrog/config/config.yaml")
    ref = by_policy[sorted(by_policy)[0]]
    checked = wrong = 0
    states = defaultdict(list)
    for (task, idx), d in sorted(ref.items()):
        seed = int(d["seed"])
        # Reproduce the evaluator's own reset path exactly (balrog/evaluator.py).
        cfg.envs.env_kwargs.seed = seed
        env = make_env("babyai", task, cfg)
        random.seed(seed)
        np.random.seed(seed)
        obs = env.reset(seed=seed)
        checked += 1
        u = env.unwrapped
        mission = getattr(u, "mission", None)
        if mission != d["mission"]:
            wrong += 1
            if wrong <= 3:
                print(f"   MISSION MISMATCH {task} ep{idx}: env={mission!r} "
                      f"recorded={d['mission']!r}")
        grid = u.grid.encode().tobytes() if hasattr(u, "grid") else b""
        h = hashlib.sha256(grid + str(getattr(u, "agent_pos", "")).encode()
                           + str(getattr(u, "agent_dir", "")).encode()
                           + str(mission).encode()).hexdigest()[:16]
        states[task].append(h)
        env.close()
    print(f"check 3  env(recorded seed) reproduces the recorded mission: "
          f"{'PASS' if wrong == 0 else 'FAIL'}  ({checked - wrong}/{checked})")
    if wrong:
        fail = 1
    dup = {t: len(v) - len(set(v)) for t, v in states.items()}
    ndup = sum(dup.values())
    print(f"check 4  distinct episodes are distinct worlds: {'PASS' if ndup == 0 else 'FAIL'}"
          f"  (duplicate initial states per task: {dup})")
    if ndup:
        fail = 1
except Exception as exc:  # pragma: no cover
    import traceback
    traceback.print_exc()
    print(f"check 3/4  COULD NOT RUN: {type(exc).__name__}: {exc}")
    fail = 2

print("\nVERDICT:", "seeding verified" if fail == 0 else f"PROBLEM (code {fail})")
sys.exit(fail)
