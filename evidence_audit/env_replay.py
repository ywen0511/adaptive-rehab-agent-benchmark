"""E4: replay scripted action tapes through the REAL environments under each fallback policy.

The reviewed evidence argued about what the fallback intervention does by reading trajectory CSVs.
That is the wrong instrument: the CSV's Observation column is recorded AFTER the step, so a
divergence that begins at step k shows up in row k as a post-action difference and is easy to
misattribute to step k+1. This module answers the same questions by driving the environments
directly and comparing state, not text.

Three claims, each replayed rather than argued:

  A. Unused-fallback invariance. A tape whose every action is valid produces byte-identical
     trajectories under every fallback policy. If this failed, the fallback would be changing runs
     it never acted in, and no comparison between policies would be attributable to the fallback.

  B. Divergence timing. With one invalid action at index k, all policies share an identical
     PRE-action state at step k and differ only in what happens after it. This is the statement the
     CSV cannot make.

  C. Expert isolation. Planning the expert fallback on a deep copy leaves the live environment's
     success verifier intact. The same test run against the pre-fix code path, which planned on the
     live environment, must FAIL -- otherwise the test proves nothing.
"""
from __future__ import annotations

import argparse
import copy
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
for p in (REPO, BALROG):
    if p not in sys.path:
        sys.path.insert(0, p)

CONFIG = Path(BALROG) / "balrog" / "config" / "config.yaml"
INVALID = "zzz no valid action zzz"


def state_hash(env) -> str:
    """Hash the environment's own state, not the rendered text the agent sees."""
    u = env.unwrapped
    parts = []
    if hasattr(u, "grid"):
        parts.append(u.grid.encode().tobytes())
    for attr in ("agent_pos", "agent_dir", "mission", "step_count"):
        parts.append(str(getattr(u, attr, "")).encode())
    if hasattr(u, "_world"):  # crafter
        parts.append(str(getattr(u, "_step", "")).encode())
    return hashlib.sha256(b"|".join(parts)).hexdigest()[:16]


def make(env_name: str, task: str, seed: int):
    from omegaconf import OmegaConf

    from balrog.environments import make_env

    cfg = OmegaConf.load(CONFIG)
    cfg.envs.env_kwargs.seed = int(seed)
    env = make_env(env_name, task, cfg)
    import random

    import numpy as np
    random.seed(int(seed))
    np.random.seed(int(seed))
    obs, info = env.reset(seed=int(seed))
    return env, obs


def replay(env_name, task, seed, tape, policy):
    """Drive one tape through a fresh environment under one fallback policy.

    Records the PRE-action state of every step, so a divergence is attributed to the step that
    caused it rather than to the step after it.
    """
    import harness_attr.balrog_patch as bp

    bp.POLICY = policy
    env, _ = make(env_name, task, seed)
    trace = []
    for i, candidate in enumerate(tape):
        pre = state_hash(env)
        chosen = env.check_action_validity(candidate)
        obs, reward, terminated, truncated, info = env.step(chosen)
        trace.append({
            "step": i,
            "candidate": candidate,
            "chosen": str(chosen),
            "pre_state": pre,          # state BEFORE the action -- the CSV cannot give this
            "post_state": state_hash(env),
            "reward": float(reward),
            "done": bool(terminated or truncated),
        })
        if terminated or truncated:
            break
    stats = {}
    try:
        stats = dict(env.get_stats())
    except Exception:
        pass
    env.close()
    return trace, stats


def expert_tape(env_name, task, seed, max_len=64):
    """A tape that actually solves the mission, produced by BabyAI's own bot on a mirror."""
    from minigrid.utils.baby_ai_bot import BabyAIBot

    env, _ = make(env_name, task, seed)
    space = list(env.env.language_action_space)
    mirror = copy.deepcopy(env.unwrapped)
    bot = BabyAIBot(mirror)
    tape = []
    for _ in range(max_len):
        try:
            a = int(bot.replan(None))
        except Exception:
            break
        tape.append(space[a])
        _, _, term, trunc, _ = mirror.step(a)
        if term or trunc:
            break
    env.close()
    return tape


def tampering_probe(self, space):
    """A POSITIVE control: a probe that deliberately corrupts the live environment.

    Check C asserts that invoking the expert planner leaves the live environment untouched. The
    negative control (check D, the pre-fix planner) does not reproduce any effect, so on its own C
    could be passing because nothing it can detect ever happens. This probe genuinely mutates live
    state -- it teleports the agent and clears the mission's matched object set, which is exactly
    the class of corruption the deep copy is meant to prevent -- so that C's detector is shown to
    fire when something really does change.
    """
    u = self.env.unwrapped
    try:
        pos = getattr(u, "agent_pos", None)
        if pos is not None:
            u.agent_pos = (int(pos[0]), max(1, int(pos[1]) - 1))
        u.agent_dir = (int(getattr(u, "agent_dir", 0)) + 1) % 4
        instrs = getattr(u, "instrs", None)
        for attr in ("desc", "desc_move", "desc_fixed"):
            d = getattr(instrs, attr, None)
            if d is not None and getattr(d, "obj_set", None):
                d.obj_set = []
    except Exception:
        pass
    return space[0]


def buggy_expert_action(self, space):
    """The PRE-FIX expert fallback: plans on the live environment instead of a deep copy.

    Kept only as a negative control. BabyAIBot holds the environment's own ObjDesc instances and,
    while planning, calls find_matching_objs(env, use_location=True), which re-matches the target
    object set against the agent's current position. On the live environment that mutates the
    mission's own description and the success verifier stops recognising solved episodes.
    """
    from minigrid.utils.baby_ai_bot import BabyAIBot

    try:
        bot = BabyAIBot(self.env.unwrapped)  # the bug: no deep copy
        bot.vis_mask[:] = True
        return space[int(bot.replan(None))]
    except Exception:
        return self.env.default_action


def probe_isolation(env_name, task, seed, tape, expert_fn):
    """Replay a fixed tape, optionally invoking the expert planner and DISCARDING its answer.

    This is the clean test of isolation. The action sequence is identical in both arms, so any
    difference in the resulting trajectory or in whether the mission is recognised as solved can
    only come from the planner touching the live environment. Splicing substituted actions into the
    tape instead would confound isolation with the fact that a substituted action knocks a scripted
    plan off course -- a different effect, and the reason an earlier version of this check failed.
    """
    env, _ = make(env_name, task, seed)
    trace, solved, probes = [], False, 0
    for act in tape:
        if expert_fn is not None:
            try:
                expert_fn(env, list(env.env.language_action_space))  # answer deliberately unused
                probes += 1
            except Exception:
                pass
        obs, reward, terminated, truncated, info = env.step(act)
        solved = solved or float(reward) > 0
        trace.append((state_hash(env), float(reward), bool(terminated or truncated)))
        if terminated or truncated:
            break
    env.close()
    return {"trace": trace, "solved": solved, "probes": probes}


def one_case(env_name, task, seed, policies):
    """Run checks A-D for a single (task, seed). Returns a record, never raises on a bad case."""
    rec = {"task": task, "seed": seed, "checks": {}}
    tape = expert_tape(env_name, task, seed)
    rec["solving_tape_len"] = len(tape)
    if len(tape) < 2:
        rec["skipped"] = "bot produced no usable tape for this world"
        return rec

    # ---- A: a tape of only valid actions is invariant to the fallback policy
    traces = {p: replay(env_name, task, seed, tape, p)[0] for p in policies}
    ref = traces["benchmark"]
    subs = sum(1 for r in ref if r["candidate"] != r["chosen"])
    rec["checks"]["A_unused_fallback_invariance"] = {
        "pass": bool(all(traces[p] == ref for p in policies) and subs == 0),
        "tape_len": len(tape), "substitutions_triggered": subs}

    # ---- B: policies share the PRE-action state at the substituted step
    k = min(2, len(tape) - 1)
    dirty = list(tape)
    dirty[k] = INVALID
    dtr = {p: replay(env_name, task, seed, dirty, p)[0] for p in policies}
    usable = {p: t for p, t in dtr.items() if len(t) > k}
    pre_same = len({t[k]["pre_state"] for t in usable.values()}) == 1
    before_same = all([r["post_state"] for r in t[:k]]
                      == [r["post_state"] for r in dtr["benchmark"][:k]] for t in dtr.values())
    chosen = {p: t[k]["chosen"] for p, t in usable.items()}
    rec["checks"]["B_divergence_timing"] = {
        "pass": bool(before_same and pre_same), "substituted_step": k,
        "identical_pre_action_state_at_k": bool(pre_same), "identical_before": bool(before_same),
        "substituted_actions": chosen,
        "policies_chose_differently": len(set(chosen.values())) > 1}

    # ---- C: invoking the deep-copy expert is a no-op on the live environment
    import harness_attr.balrog_patch as bp

    base = probe_isolation(env_name, task, seed, tape, None)
    fixed = probe_isolation(env_name, task, seed, tape, bp._expert_action)
    rec["checks"]["C_expert_probe_is_a_noop"] = {
        "pass": bool(base["solved"] and fixed["trace"] == base["trace"]
                     and fixed["solved"] == base["solved"]),
        "clean_tape_solves": bool(base["solved"]),
        "expert_probes": fixed["probes"],
        "trajectory_unchanged": fixed["trace"] == base["trace"],
        "still_recognised_as_solved": bool(fixed["solved"]),
        "vacuous": not base["solved"]}

    # ---- D: negative control. The pre-fix expert planned on the live environment; it MUST perturb
    # the outcome, or check C has no power to detect the bug the deep copy fixes.
    buggy = probe_isolation(env_name, task, seed, tape, buggy_expert_action)
    perturbed = (buggy["trace"] != base["trace"]) or (buggy["solved"] != base["solved"])
    # ---- E: positive control. A probe that really corrupts the live environment MUST be caught
    # by the same comparison check C uses, or check C has no detector at all.
    tampered = probe_isolation(env_name, task, seed, tape, tampering_probe)
    detected = (tampered["trace"] != base["trace"]) or (tampered["solved"] != base["solved"])
    rec["checks"]["E_positive_tamper_control"] = {
        "pass": bool(detected) if base["solved"] else None,
        "tamper_detected": bool(detected),
        "still_recognised_as_solved": bool(tampered["solved"]),
        "meaning": "pass=True means check C's comparison does detect a real corruption of live "
                   "state, so its clean result is informative rather than vacuous"}

    rec["checks"]["D_negative_control"] = {
        "pass": bool(perturbed) if base["solved"] and buggy["probes"] else None,
        "prefix_expert_perturbs_live_env": bool(perturbed),
        "prefix_expert_still_recognised_as_solved": bool(buggy["solved"]),
        "expert_probes": buggy["probes"],
        "meaning": "pass=True means the pre-fix planner visibly corrupts the live environment, so "
                   "check C is able to detect it; the deep copy is what makes C pass"}
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default="babyai")
    ap.add_argument("--tasks", nargs="+", default=[
        "BabyAI-MixedTrainLocal-v0/goto", "BabyAI-MixedTrainLocal-v0/pickup",
        "BabyAI-MixedTrainLocal-v0/open", "BabyAI-MixedTrainLocal-v0/pick_up_seq_go_to",
        "BabyAI-MixedTrainLocal-v0/putnext"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[2469829893, 11, 12345, 777])
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    import harness_attr.balrog_patch  # noqa: F401  nle stub + patched validity check

    policies = ["benchmark", "random_valid", "sticky", "expert"]
    cases = []
    for task in a.tasks:
        for seed in a.seeds:
            try:
                cases.append(one_case(a.env, task, seed, policies))
            except Exception as exc:
                cases.append({"task": task, "seed": seed, "error": f"{type(exc).__name__}: {exc}"})

    agg = {}
    for cid in ("A_unused_fallback_invariance", "B_divergence_timing",
                "C_expert_probe_is_a_noop", "D_negative_control",
                "E_positive_tamper_control"):
        vals = [c["checks"][cid]["pass"] for c in cases
                if c.get("checks", {}).get(cid, {}).get("pass") is not None]
        agg[cid] = {"passed": sum(1 for v in vals if v), "evaluated": len(vals)}
    # A and B must hold everywhere they were evaluated. C must hold on every non-vacuous case.
    # D is a control: it is reported, and is informative wherever the expert was actually invoked.
    report = {"env": a.env, "seeds": a.seeds, "tasks": a.tasks, "cases": cases, "summary": agg}
    report["all_pass"] = all(agg[c]["passed"] == agg[c]["evaluated"] and agg[c]["evaluated"] > 0
                             for c in agg)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2))
    for cid, v in agg.items():
        mark = "PASS" if v["evaluated"] and v["passed"] == v["evaluated"] else "CHECK"
        print(f"{mark}  {cid}: {v['passed']}/{v['evaluated']}")
    skipped = [c for c in cases if c.get("skipped") or c.get("error")]
    print(f"cases: {len(cases)}  skipped/errored: {len(skipped)}")
    for c in skipped[:5]:
        print("   ", c["task"], c["seed"], c.get("skipped") or c.get("error"))
    print(f"wrote {a.out}")
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
