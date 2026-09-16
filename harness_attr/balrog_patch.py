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
# Compliance sweep: independently drop a fraction of the model's VALID actions, as if the model had emitted an
# unparseable string. This varies the valid-action rate v while holding the model, prompts, tasks and seeds fixed,
# which is exactly the comparison Proposition 2 describes.
CORRUPT_P = float(os.environ.get("HA_CORRUPT_P", "0"))
SEED = int(os.environ.get("HA_DEFAULT_SEED", "12345"))
LOG = os.environ.get("HA_SUBSTITUTION_LOG")
_original = env_wrapper.EnvWrapper.check_action_validity
_original_step = env_wrapper.EnvWrapper.step


def _rng(self, candidate):
    key = f"{POLICY}/{SEED}/{getattr(self, 'env_name', '?')}/{getattr(self, 'task_name', '?')}/{len(self.failed_candidates)}/{candidate}"
    return np.random.default_rng(int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "little"))


def _expert_action(self, space):
    """BabyAI's built-in bot as a strong default, planned on a COPY of the environment.

    The bot keeps a reference to the environment's own ObjDesc instances and, while planning, calls
    find_matching_objs(env, use_location=True) on them. On the live environment that re-matches the target object
    set against the agent's current position and so corrupts the environment's success verifier: episodes the
    agent had solved stop being recognised as solved. Planning on a deep copy keeps the intervention confined to
    the substituted action, which is the whole point of the experiment. Because the copy carries the current
    state, the bot is constructed fresh each time and needs no cross-step synchronisation.
    """
    import copy

    from minigrid.utils.baby_ai_bot import BabyAIBot

    try:
        mirror = copy.deepcopy(self.env.unwrapped)
        bot = BabyAIBot(mirror)
        # The bot is rebuilt from the current state on each substitution, so it starts with an empty visibility
        # map and would otherwise re-explore ground it has already seen. A harness author installing an expert
        # fallback would give it the map it already has; marking everything visible does that and makes this the
        # strongest default we can construct from the benchmark's own code.
        bot.vis_mask[:] = True
        suggestion = bot.replan(None)
        return space[int(suggestion)]
    except Exception:  # an impossible or unsupported mission falls back to the benchmark default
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


env_wrapper.EnvWrapper.check_action_validity = check_action_validity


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

    balrog_client.create_llm_client = lambda cfg: (lambda: NullClient())
