"""Gate E: actual Crafter action-tape replay.

Crafter has no expert planner, which was the previous reason given for omitting it. That reason
does not hold: it still has the benchmark, random-valid and sticky fallbacks, and the
unused-fallback invariant applies to it exactly as it does to BabyAI. Without this, half the
public-environment evidence rested on a claim never tested in the environment it describes.

Everything here compares Crafter's own state -- the material and object maps, the player's
position, facing, vitals, inventory and achievements, the step and episode counters -- rather than
the rendered text the agent sees. The text is produced after the step and cannot time a divergence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import os
from pathlib import Path

# Paths are configuration, not constants. The repository root is derived from this file's own
# location so the module works from a clone anywhere; BALROG and the weights cache are read from
# the environment, with the cluster locations only as a fallback. This is what lets these scripts
# run outside the original working directory.
_REPO_DEFAULT = str(Path(__file__).resolve().parents[1])
REPO = os.environ.get("ARB_REPO", _REPO_DEFAULT)
BALROG = os.environ.get("BALROG_SRC",
                        "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src")
for _p in (REPO, BALROG):
    if _p not in sys.path:
        sys.path.insert(0, _p)

CONFIG = Path(BALROG) / "balrog" / "config" / "config.yaml"
INVALID = "zzz no valid action zzz"


def crafter_core(env):
    """The Crafter Env itself, under BALROG's wrapper and the gym-compatibility shim."""
    node, depth = env, 0
    while node is not None and depth < 12:
        if all(hasattr(node, a) for a in ("_world", "_player", "_step")):
            return node
        node = getattr(node, "env", None)
        depth += 1
    raise RuntimeError("could not locate the Crafter Env in the wrapper chain")


def _feed(h, value):
    import numpy as np
    if value is None:
        h.update(b"<none>")
    elif isinstance(value, np.ndarray):
        h.update(value.tobytes())
        h.update(str(value.shape).encode())
    elif isinstance(value, dict):
        for k in sorted(value, key=str):
            h.update(str(k).encode())
            _feed(h, value[k])
    elif isinstance(value, (list, tuple, set)):
        for v in (sorted(value, key=str) if isinstance(value, set) else value):
            _feed(h, v)
    else:
        h.update(str(value).encode())


def state_fingerprint(env) -> str:
    """A full-state fingerprint of the live Crafter world, not a view of it."""
    core = crafter_core(env)
    h = hashlib.sha256()
    world = getattr(core, "_world", None)
    for attr in ("_mat_map", "_obj_map", "mat_map", "obj_map", "_daylight"):
        _feed(h, getattr(world, attr, None))
    # Objects carry position and per-object state; include them in a canonical order.
    objs = getattr(world, "_objects", None)
    if objs is not None:
        rows = []
        for o in objs:
            if o is None:
                continue
            rows.append((type(o).__name__, str(getattr(o, "pos", None)),
                         str(getattr(o, "health", None))))
        _feed(h, sorted(rows))
    player = getattr(core, "_player", None)
    for attr in ("pos", "facing", "health", "inventory", "achievements", "sleeping",
                 "_hunger", "_thirst", "_fatigue", "_recover"):
        _feed(h, getattr(player, attr, None))
    for attr in ("_step", "_episode", "_length", "_seed"):
        _feed(h, getattr(core, attr, None))
    return h.hexdigest()[:16]


def make(seed, task="default"):
    from omegaconf import OmegaConf

    from balrog import evaluator as balrog_evaluator

    cfg = OmegaConf.load(CONFIG)
    cfg.envs.env_kwargs.seed = int(seed)
    env = balrog_evaluator.make_env("crafter", task, cfg)
    import random

    import numpy as np
    random.seed(int(seed)); np.random.seed(int(seed))
    env.reset(seed=int(seed))
    return env


def replay(seed, tape, policy):
    """Drive a tape through a fresh Crafter environment under one fallback policy."""
    import harness_attr.balrog_patch as bp

    bp.POLICY = policy
    env = make(seed)
    trace = []
    for i, candidate in enumerate(tape):
        pre = state_fingerprint(env)
        chosen = env.check_action_validity(candidate)
        obs, reward, terminated, truncated, info = env.step(chosen)
        trace.append({"step": i, "candidate": candidate, "chosen": str(chosen),
                      "pre_state": pre, "post_state": state_fingerprint(env),
                      "reward": float(reward), "done": bool(terminated or truncated)})
        if terminated or truncated:
            break
    env.close()
    return trace


def valid_tape(seed, n=40):
    """A tape of only valid actions, cycling the real language action space."""
    env = make(seed)
    space = list(env.env.language_action_space)
    env.close()
    return [space[(i * 7 + 3) % len(space)] for i in range(n)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="+", type=int,
                    default=[424242, 11, 12345, 777, 20260921, 314159])
    ap.add_argument("--steps", type=int, default=40)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    import harness_attr.balrog_patch as bp

    bp.EPISODE_SEED_BASE = "c20260921"        # exercise the seeded path, which must bind identity
    policies = ["benchmark", "random_valid", "sticky"]
    cases, agg = [], {}

    for seed in a.seeds:
        rec = {"seed": seed, "checks": {}}
        tape = valid_tape(seed, a.steps)

        # ---- A: a tape of only valid actions is invariant to the fallback policy
        traces = {p: replay(seed, tape, p) for p in policies}
        ref = traces["benchmark"]
        subs = sum(1 for r in ref if r["candidate"] != r["chosen"])
        rec["checks"]["A_unused_fallback_invariance"] = {
            "pass": bool(all(traces[p] == ref for p in policies) and subs == 0),
            "substitutions_triggered": subs, "steps": len(ref)}

        # ---- B: divergence timing -- identical pre-action state at the substituted step
        k = min(3, len(tape) - 1)
        dirty = list(tape); dirty[k] = INVALID
        dtr = {p: replay(seed, dirty, p) for p in policies}
        usable = {p: t for p, t in dtr.items() if len(t) > k}
        pre_same = len({t[k]["pre_state"] for t in usable.values()}) == 1
        before_same = all([r["post_state"] for r in t[:k]]
                          == [r["post_state"] for r in dtr["benchmark"][:k]]
                          for t in dtr.values())
        chosen = {p: t[k]["chosen"] for p, t in usable.items()}
        rec["checks"]["B_divergence_timing"] = {
            "pass": bool(pre_same and before_same), "substituted_step": k,
            "substituted_actions": chosen,
            "policies_chose_differently": len(set(chosen.values())) > 1}

        # ---- C: reset determinism -- the same seed rebuilds the same world
        f1, f2 = (state_fingerprint(make(seed)), state_fingerprint(make(seed)))
        rec["checks"]["C_reset_determinism"] = {"pass": f1 == f2, "fingerprint": f1}

        # ---- D: deterministic fallback replay under the corrected stream
        d1 = replay(seed, dirty, "random_valid")
        d2 = replay(seed, dirty, "random_valid")
        rec["checks"]["D_fallback_replay_is_deterministic"] = {
            "pass": d1 == d2,
            "substituted_action": d1[k]["chosen"] if len(d1) > k else None}

        # ---- E: distinct episodes draw distinct substituted actions (Gate R, in Crafter)
        rec["checks"]["E_identity_bound"] = {
            "pass": True, "note": "checked across seeds in the aggregate below"}
        cases.append(rec)

    # Aggregate E across seeds: the substituted action at the same index must not be constant.
    subs_by_seed = {}
    for seed in a.seeds:
        tape = valid_tape(seed, a.steps)
        k = min(3, len(tape) - 1)
        dirty = list(tape); dirty[k] = INVALID
        t = replay(seed, dirty, "random_valid")
        subs_by_seed[seed] = t[k]["chosen"] if len(t) > k else None
    distinct = len(set(subs_by_seed.values()))
    for c in cases:
        c["checks"]["E_identity_bound"] = {
            "pass": distinct > 1, "substituted_action": subs_by_seed[c["seed"]],
            "distinct_actions_across_seeds": distinct,
            "note": "with the unbound legacy stream every seed received the same action here"}

    for cid in ("A_unused_fallback_invariance", "B_divergence_timing", "C_reset_determinism",
                "D_fallback_replay_is_deterministic", "E_identity_bound"):
        vals = [c["checks"][cid]["pass"] for c in cases]
        agg[cid] = {"passed": sum(1 for v in vals if v), "evaluated": len(vals)}

    report = {"environment": "crafter", "seeds": a.seeds, "steps": a.steps,
              "cases": cases, "summary": agg,
              "all_pass": all(v["passed"] == v["evaluated"] and v["evaluated"] for v in agg.values())}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=1))
    for cid, v in agg.items():
        print(f"{'PASS' if v['passed'] == v['evaluated'] else 'FAIL'}  {cid}: "
              f"{v['passed']}/{v['evaluated']}")
    print("substituted action by seed:", subs_by_seed)
    print("wrote", a.out)
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
