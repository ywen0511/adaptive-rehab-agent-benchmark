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
    """BabyAI expert bot as a strong default. The bot is re-synced every step with the executed action."""
    from minigrid.utils.baby_ai_bot import BabyAIBot

    env = self.env.unwrapped
    if getattr(self, "_ha_bot_env", None) is not env:
        self._ha_bot = BabyAIBot(env)
        self._ha_bot_env = env
        self._ha_last_executed = None
    try:
        suggestion = self._ha_bot.replan(self._ha_last_executed)
        return space[int(suggestion)]
    except Exception:  # a desynchronised or impossible mission falls back to the benchmark default
        self._ha_bot_env = None
        return self.env.default_action


def check_action_validity(self, candidate_action):
    space = list(self.env.language_action_space)
    if POLICY == "expert" and getattr(self, "env_name", None) == "babyai":
        self._ha_expert = _expert_action(self, space)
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
        chosen = getattr(self, "_ha_expert", None) or self.env.default_action
    else:
        raise ValueError(f"unknown default policy: {POLICY}")
    if LOG:
        with open(LOG, "a") as f:
            f.write(json.dumps({"env": getattr(self, "env_name", None), "task": getattr(self, "task_name", None),
                                "policy": POLICY, "candidate": str(candidate_action)[:200], "substituted": str(chosen),
                                "benchmark_default": str(self.env.default_action), "forced_invalid": forced}) + "\n")
    return chosen


def step(self, action):
    space = list(getattr(self.env, "language_action_space", []) or [])
    if POLICY == "expert" and action in space:
        self._ha_last_executed = space.index(action)
    return _original_step(self, action)


env_wrapper.EnvWrapper.check_action_validity = check_action_validity
env_wrapper.EnvWrapper.step = step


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
