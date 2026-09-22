"""Default-policy intervention for the BALROG harness (public benchmark arm, E2).

BALROG replaces an invalid model action with `env.default_action` (balrog/environments/env_wrapper.py). The
benchmark's score is therefore the return of a mixture of the model policy and that default policy. This module
swaps ONLY the default policy, leaving prompts, tasks, seeds, models and decoding untouched, so the resulting score
difference is attributable to the harness alone.

Policies:
  benchmark     - unchanged BALROG behaviour (its own default_action)
  random_valid  - a seeded uniform draw from the environment's language action space
  sticky        - repeat the agent's last valid action (first step falls back to the benchmark default)

Import this module before running `eval.py`; it patches in place and records every substitution.
"""

from __future__ import annotations

import hashlib
import json
import os
import time as _time

import numpy as np

# BALROG's balrog/environments/wrappers/__init__.py eagerly imports an NLE-only time-limit wrapper, so importing
# ANY environment -- Crafter included -- requires the NetHack Learning Environment to be importable even when it is
# never used. NLE needs a CMake toolchain this cluster does not provide. We install a stub that satisfies only that
# import. It cannot affect a non-NetHack run, because NLETimeLimit is applied exclusively to NLE environments and
# is never instantiated elsewhere; and asking for an env that really needs NLE raises instead of misbehaving.
try:  # pragma: no cover - exercised only where NLE is genuinely installed
    import nle  # noqa: F401

    NLE_STUBBED = False
except ImportError:
    import enum
    import sys
    import types

    class _StubNLE:
        class StepStatus(enum.IntEnum):
            ABORTED = -1

        def __init__(self, *a, **k):
            raise RuntimeError(
                "The NetHack Learning Environment is not installed; harness_attr stubs it so that Crafter and "
                "BabyAI can be imported. Install nle to run the nle or minihack environments.")

    _base = types.ModuleType("nle.env.base")
    _base.NLE = _StubNLE
    _env = types.ModuleType("nle.env")
    _env.base = _base
    _root = types.ModuleType("nle")
    _root.env = _env
    sys.modules.setdefault("nle", _root)
    sys.modules.setdefault("nle.env", _env)
    sys.modules.setdefault("nle.env.base", _base)
    NLE_STUBBED = True

from balrog.environments import env_wrapper

POLICY = os.environ.get("HA_DEFAULT_POLICY", "benchmark")
# Per-episode seeding. When HA_EPISODE_SEED_BASE is set, each episode's environment seed is derived
# deterministically from (base, environment, task, episode index, generation replicate) via
# SHA-256. It does not depend on worker identity, completion order, wall-clock time or Python's
# salted hash, so episode i is the same world in every condition and comparisons are paired by
# true episode identity rather than by file order.
EPISODE_SEED_BASE = os.environ.get("HA_EPISODE_SEED_BASE")
GENERATION_REPLICATE = int(os.environ.get("HA_GENERATION_REPLICATE", "0"))
# Compliance sweep: independently drop a fraction of the model's VALID actions, as if the model had emitted an
# unparseable string. This varies the valid-action rate v while holding the model, prompts, tasks and seeds fixed,
# which is exactly the comparison Proposition 2 describes.
CORRUPT_P = float(os.environ.get("HA_CORRUPT_P", "0"))
SEED = int(os.environ.get("HA_DEFAULT_SEED", "12345"))
LOG = os.environ.get("HA_SUBSTITUTION_LOG")
_original = env_wrapper.EnvWrapper.check_action_validity
_original_step = env_wrapper.EnvWrapper.step


class MissingEpisodeIdentity(RuntimeError):
    """A seeded run reached a fallback without a bound episode identity."""


# Fallback RNG stream version. v1 is the legacy stream, retained ONLY to replay pre-existing
# artifacts; it read an attribute that was never assigned, so every episode keyed on the literal
# string "na" and two episodes of the same task received the same fallback action at the same
# substitution index. v2 binds the identity the environment was actually constructed with.
FALLBACK_RNG_VERSION = os.environ.get("HA_FALLBACK_RNG_VERSION", "v2")


def episode_identity(self):
    """The environment seed this wrapper was actually built with, or None if unbound.

    Read from the attribute stamped in `_stamp_identity` at construction, so it cannot drift from
    the seed the environment used: both come from the same config object at the same moment.
    """
    return getattr(self, "_ha_episode_seed", None)


def _rng(self, candidate):
    # Episode identity is part of the key so two episodes do not receive the same fallback action
    # sequence merely because they are at the same substitution index.
    episode = episode_identity(self)
    if FALLBACK_RNG_VERSION == "v1":
        episode = "na"                      # reproduce the legacy stream exactly, on request only
    elif episode is None:
        if EPISODE_SEED_BASE:
            # Fail rather than silently fall back to a shared stream: a seeded measurement whose
            # fallback randomness does not vary by episode is not the measurement it claims to be.
            raise MissingEpisodeIdentity(
                f"seeded run ({EPISODE_SEED_BASE}) reached a {POLICY} fallback on "
                f"{getattr(self, 'env_name', '?')}/{getattr(self, 'task_name', '?')} with no bound "
                "episode identity; refusing to draw from an episode-independent stream")
        episode = "unseeded"                # historical fixed-seed runs never had an identity
    key = (f"{FALLBACK_RNG_VERSION}/{POLICY}/{SEED}/{episode}/{GENERATION_REPLICATE}/"
           f"{getattr(self, 'env_name', '?')}/{getattr(self, 'task_name', '?')}/"
           f"{len(self.failed_candidates)}/{candidate}")
    return np.random.default_rng(int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "little"))


# Expert fallback accounting. A deliberately chosen expert action and an exception-triggered
# fallback-of-the-fallback are different events; the previous implementation swallowed exceptions
# silently, so their frequency could not be recovered afterwards.
EXPERT_STATS = {"invocations": 0, "exceptions": 0, "types": {}}
# Serving order. Greedy decoding did not reproduce across nominally identical runs, and the
# saved artifacts recorded nothing about the order episodes were dispatched in, so the
# hypothesis that batch composition drives it could not be examined. These fields make the
# per-worker dispatch order and wall-clock span recoverable from the episode records.
_DISPATCH = {"n": 0}
# Negative control for the verifier-corruption claim; see evidence_audit/env_replay.py and
# reports/.../EXPERT_LIVE_PLANNING.md. Off in every reported run.
EXPERT_LIVE_PLANNING = os.environ.get("HA_EXPERT_LIVE_PLANNING", "0") == "1"
# Marking the whole visibility map explored was intended to strengthen the expert. It does the
# opposite on most states: with nothing left to explore, BabyAIBot's explore subgoal asserts
# ("nothing left to explore") and the fallback silently degrades to the benchmark default.
# Default stays 1 so historical runs reproduce; 0 measures the unmodified bot.
EXPERT_VIS_MASK = os.environ.get("HA_EXPERT_VIS_MASK", "1") == "1"


def _expert_action(self, space):
    """BabyAI's built-in bot as a strong default, planned on a COPY of the environment.

    Planning on a deep copy keeps the intervention confined to the substituted action, which is the point
    of the experiment: the fallback must change what the agent does, never the world it acts in or the
    verifier that scores it.

    WITHDRAWN CLAIM. An earlier version of this docstring asserted that planning on the LIVE environment
    corrupts the success verifier -- the bot holds the environment's own ObjDesc instances and re-matches
    them through find_matching_objs(env, use_location=True), so episodes the agent had solved would stop
    being recognised as solved. That is not reproducible on the minigrid version installed here.
    evidence_audit/env_replay.py check D plans on the live environment across 40 seeded worlds and
    observes no change to the instruction descriptors, to the trajectory, or to whether the mission is
    recognised as solved. The claim is withdrawn.

    The deep copy is kept as defensive isolation: it makes the confinement true by construction rather
    than by the planner happening to be free of side effects. It is not a fix for a demonstrated fault,
    and should not be cited as one. Because the copy carries the current state, the bot is constructed
    fresh each time and needs no cross-step synchronisation.
    """
    import copy

    from minigrid.utils.baby_ai_bot import BabyAIBot

    EXPERT_STATS["invocations"] += 1
    try:
        # HA_EXPERT_LIVE_PLANNING reinstates the pre-fix behaviour ON PURPOSE, so the claim that
        # planning on the live environment inflated the floor can be measured rather than
        # asserted. It must never be set in a reported run.
        mirror = (self.env.unwrapped if EXPERT_LIVE_PLANNING
                  else copy.deepcopy(self.env.unwrapped))
        bot = BabyAIBot(mirror)
        # The bot is rebuilt from the current state on each substitution, so it starts with an empty visibility
        # map and would otherwise re-explore ground it has already seen. A harness author installing an expert
        # fallback would give it the map it already has; marking everything visible does that and makes this the
        # strongest default we can construct from the benchmark's own code.
        if EXPERT_VIS_MASK:
            bot.vis_mask[:] = True
        suggestion = bot.replan(None)
        return space[int(suggestion)]
    except Exception as exc:
        # Record the sanitized exception type so a systematic planner failure cannot masquerade as
        # a deliberately chosen benchmark action. Only the type name is kept.
        EXPERT_STATS["exceptions"] += 1
        name = type(exc).__name__
        EXPERT_STATS["types"][name] = EXPERT_STATS["types"].get(name, 0) + 1
        if LOG:
            with open(LOG, "a") as fh:
                fh.write(json.dumps({"event": "expert_exception", "exception_type": name,
                                     "env": getattr(self, "env_name", None),
                                     "task": getattr(self, "task_name", None)}) + "\n")
        return self.env.default_action


def check_action_validity(self, candidate_action):
    space = list(self.env.language_action_space)
    forced = False
    if CORRUPT_P > 0 and candidate_action in space:
        self._ha_corrupt_n = getattr(self, "_ha_corrupt_n", 0) + 1
        key = f"corrupt/{SEED}/{getattr(self, 'env_name', '?')}/{getattr(self, 'task_name', '?')}/{self._ha_corrupt_n}"
        draw = np.random.default_rng(int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "little")).random()
        forced = draw < CORRUPT_P
    if candidate_action in space and not forced:
        self._ha_last_valid = candidate_action
        return candidate_action
    self.failed_candidates.append(candidate_action)
    if POLICY == "benchmark":
        chosen = self.env.default_action
    elif POLICY == "random_valid":
        chosen = str(_rng(self, candidate_action).choice(space))
    elif POLICY == "sticky":
        chosen = getattr(self, "_ha_last_valid", None) or self.env.default_action
    elif POLICY == "expert":
        chosen = (_expert_action(self, space) if getattr(self, "env_name", None) == "babyai"
                  else self.env.default_action)
    else:
        raise ValueError(f"unknown default policy: {POLICY}")
    if LOG:
        with open(LOG, "a") as f:
            f.write(json.dumps({"env": getattr(self, "env_name", None), "task": getattr(self, "task_name", None),
                                "policy": POLICY, "candidate": str(candidate_action)[:200], "substituted": str(chosen),
                                "benchmark_default": str(self.env.default_action), "forced_invalid": forced}) + "\n")
    return chosen


def episode_seed(env_name: str, task: str, episode_idx: int, replicate: int, base: str) -> int:
    """Stable 32-bit environment seed for one episode, independent of worker and wall clock."""
    key = f"{base}/{env_name}/{task}/{int(episode_idx)}/{int(replicate)}"
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big")


if EPISODE_SEED_BASE:
    from balrog import evaluator as _balrog_evaluator

    _orig_run_episode = _balrog_evaluator.Evaluator.run_episode

    def _seeded_run_episode(self, task, agent, process_num=None, position=0, episode_idx=0):
        """Force a reproducible per-episode seed before the evaluator reads it.

        BALROG takes the seed from `config.envs.env_kwargs.seed`, falling back to a
        wall-clock-derived value when it is None: a fixed value makes every episode the same world,
        and the fallback is irreproducible. Setting it per episode makes episodes both distinct and
        reproducible, and pairs episode i across conditions.
        """
        seed = episode_seed(self.env_name, task, episode_idx, GENERATION_REPLICATE,
                            EPISODE_SEED_BASE)
        self.config.envs.env_kwargs.seed = seed
        before_inv = EXPERT_STATS["invocations"]
        before_exc = EXPERT_STATS["exceptions"]
        before_types = dict(EXPERT_STATS["types"])
        _DISPATCH["n"] += 1
        _dispatch_index = _DISPATCH["n"]
        _started = _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime())
        _t0 = _time.time()
        log = _orig_run_episode(self, task, agent, process_num=process_num, position=position,
                                episode_idx=episode_idx)
        # The evaluator writes the episode JSON *inside* run_episode, so fields added to the
        # returned dict never reach disk. Merge them into the written file instead.
        try:
            import os.path as _osp

            _jf = _osp.join(self.output_dir, self.env_name, task,
                            f"{task}_run_{episode_idx:02d}.json")
            if _osp.exists(_jf):
                with open(_jf) as _fh:
                    _saved = json.load(_fh)
                _saved.update({
                    "ha_dispatch_index": _dispatch_index,
                    "ha_worker_pid": os.getpid(),
                    "ha_started_utc": _started,
                    "ha_wall_seconds": round(_time.time() - _t0, 3),
                    "ha_episode_seed": seed,
                    "ha_episode_idx": episode_idx,
                    "ha_generation_replicate": GENERATION_REPLICATE,
                    "ha_seed_base": EPISODE_SEED_BASE,
                    "ha_default_policy": POLICY,
                    "ha_expert_invocations": EXPERT_STATS["invocations"] - before_inv,
                    "ha_expert_exceptions": EXPERT_STATS["exceptions"] - before_exc,
                    "ha_expert_exception_types": {k: v - before_types.get(k, 0)
                                                for k, v in EXPERT_STATS["types"].items()
                                                if v - before_types.get(k, 0) > 0},
                })
                with open(_jf, "w") as _fh:
                    json.dump(_saved, _fh, indent=4)
        except Exception:
            pass
        try:
            log["ha_dispatch_index"] = _dispatch_index
            log["ha_worker_pid"] = os.getpid()
            log["ha_started_utc"] = _started
            log["ha_wall_seconds"] = round(_time.time() - _t0, 3)
            log["ha_episode_seed"] = seed
            log["ha_episode_idx"] = episode_idx
            log["ha_generation_replicate"] = GENERATION_REPLICATE
            log["ha_seed_base"] = EPISODE_SEED_BASE
            log["ha_default_policy"] = POLICY
            log["ha_expert_invocations"] = EXPERT_STATS["invocations"] - before_inv
            log["ha_expert_exceptions"] = EXPERT_STATS["exceptions"] - before_exc
            log["ha_expert_exception_types"] = {
                k: v - before_types.get(k, 0) for k, v in EXPERT_STATS["types"].items()
                if v - before_types.get(k, 0) > 0}
        except Exception:
            pass
        return log

    _balrog_evaluator.Evaluator.run_episode = _seeded_run_episode


env_wrapper.EnvWrapper.check_action_validity = check_action_validity


# --------------------------------------------------------------------------- episode identity
# The fallback RNG needs the identity of the episode it is acting in. Binding it here -- at the
# moment the environment is constructed, from the same config object the environment reads its
# seed from -- means the identity cannot drift from the seed actually used: there is no second
# source to disagree with. Stamping it in `run_episode` instead would leave the window between
# construction and the first substitution unbound, and stamping it from the result record would
# bind it after the fact, which is what the previous version effectively failed to do at all.

def _stamp_identity(env, config):
    """Attach the environment's own seed to the wrapper (and to any wrapper it nests)."""
    seed = None
    try:
        seed = config.envs.env_kwargs.seed
    except Exception:
        seed = None
    seed = int(seed) if seed is not None else None
    node, depth = env, 0
    while node is not None and depth < 16:
        try:
            node._ha_episode_seed = seed
        except Exception:
            pass
        node = getattr(node, "env", None)
        depth += 1
    return env


from balrog import evaluator as _balrog_evaluator  # noqa: E402

_orig_make_env = _balrog_evaluator.make_env


# Crafter does not take its episode seed from the evaluator. `crafter.Env.__init__` draws
#   seed = np.random.randint(0, 2**31 - 1) if seed is None else seed
# and BALROG constructs it without a seed, so the world is keyed on whatever the GLOBAL numpy
# stream happened to hold at construction -- which the evaluator only seeds afterwards. Every
# condition runs in its own process, so that draw differs per process and Crafter conditions never
# shared worlds, however carefully the harness recorded an episode seed. `env.reset(seed=...)` does
# not help: crafter's own `reset()` takes no seed and re-keys from `hash((self._seed, self._episode))`.
#
# Injecting the configured seed at construction makes the recorded identity the world's real
# identity. Without this, per-episode seeding is bookkeeping that the environment ignores.
_CURRENT_ENV_SEED = [None]

try:
    import crafter as _crafter

    _orig_crafter_init = _crafter.Env.__init__

    def _seeded_crafter_init(self, *args, **kwargs):
        if kwargs.get("seed") is None and _CURRENT_ENV_SEED[0] is not None:
            kwargs["seed"] = int(_CURRENT_ENV_SEED[0])
        return _orig_crafter_init(self, *args, **kwargs)

    _crafter.Env.__init__ = _seeded_crafter_init
    CRAFTER_SEED_PATCHED = True
except Exception:  # pragma: no cover - crafter absent in some environments
    CRAFTER_SEED_PATCHED = False


def _make_env_with_identity(env_name, task, config, *args, **kwargs):
    try:
        _CURRENT_ENV_SEED[0] = config.envs.env_kwargs.seed
    except Exception:
        _CURRENT_ENV_SEED[0] = None
    try:
        env = _orig_make_env(env_name, task, config, *args, **kwargs)
    finally:
        _CURRENT_ENV_SEED[0] = None
    return _stamp_identity(env, config)


_balrog_evaluator.make_env = _make_env_with_identity


# --------------------------------------------------------------------------- non-thinking decoding
# Reasoning-capable families (Qwen3, Qwen3.5, SmolLM3) open a <think> block by default, which would make every
# action invalid for reasons unrelated to the harness. We disable it exactly as in the controlled arm and strip any
# residual tags. This changes decoding only, identically across default policies.

DISABLE_THINKING = os.environ.get("HA_DISABLE_THINKING", "0") == "1"


def _strip_think(text):
    if text is None:
        return text
    if "</think>" in text:
        return text.split("</think>", 1)[1].strip()
    return text


if DISABLE_THINKING:
    from balrog import client as balrog_client

    _orig_initialize = balrog_client.OpenAIWrapper._initialize_client

    def _initialize(self):
        _orig_initialize(self)
        if getattr(self, "_ha_wrapped", False):
            return
        original_create = self.client.chat.completions.create

        def create(**kwargs):
            body = dict(kwargs.pop("extra_body", None) or {})
            template = dict(body.get("chat_template_kwargs") or {})
            template["enable_thinking"] = False
            body["chat_template_kwargs"] = template
            response = original_create(extra_body=body, **kwargs)
            for choice in getattr(response, "choices", []) or []:
                message = getattr(choice, "message", None)
                if message is not None and getattr(message, "content", None):
                    message.content = _strip_think(message.content)
            return response

        self.client.chat.completions.create = create
        self._ha_wrapped = True

    balrog_client.OpenAIWrapper._initialize_client = _initialize


# --------------------------------------------------------------------------- harness floor (null agent)
# With HA_NULL_AGENT=1 the client is replaced by a stub that always returns a string outside the action space, so
# every step is a harness substitution. The resulting score is the default policy's own score: the harness floor.
# It needs no model and no GPU.

if os.environ.get("HA_NULL_AGENT", "0") == "1":
    from balrog import client as balrog_client

    class NullClient:
        """Always returns a completion that is outside every action space, so the harness substitutes at every step."""

        def __init__(self, *args, **kwargs):
            self.model_id = "null-agent"
            self.client_kwargs = {}

        def generate(self, messages):
            return balrog_client.LLMResponse(model_id="null-agent", completion="zzz no valid action zzz",
                                             stop_reason="stop", input_tokens=0, output_tokens=0, reasoning=None)

    _null_factory = lambda cfg: (lambda: NullClient())  # noqa: E731
    balrog_client.create_llm_client = _null_factory
    # `balrog.agents` does `from balrog.client import create_llm_client` at import time, so it
    # holds its own reference. Any module already imported before this point keeps the original
    # unless we rebind it there too. This matters because the per-episode seeding block above
    # imports balrog.evaluator (and therefore balrog.agents) earlier than this patch runs.
    import sys as _sys

    for _mod_name in ("balrog.agents", "balrog.evaluator"):
        _mod = _sys.modules.get(_mod_name)
        if _mod is not None and hasattr(_mod, "create_llm_client"):
            _mod.create_llm_client = _null_factory
