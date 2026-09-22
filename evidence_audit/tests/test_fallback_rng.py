"""Gate R: the fallback RNG must be bound to the episode the wrapper is actually acting in.

These tests drive the REAL wrapper obtained from BALROG's own `make_env`, not the hash helper in
isolation. That distinction is the whole point: the defect these tests exist to catch was that
`_rng()` read `self._ha_episode_seed`, nothing ever assigned it, and every episode therefore keyed
on the literal string "na" -- so two episodes of the same task received the same fallback action at
the same substitution index. A test of the hash function alone passes happily against that bug.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
BALROG = Path("/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src")
for p in (str(REPO), str(BALROG)):
    if p not in sys.path:
        sys.path.insert(0, p)

balrog_patch = pytest.importorskip("harness_attr.balrog_patch",
                                   reason="BALROG environment not importable here")
from omegaconf import OmegaConf  # noqa: E402

from balrog import evaluator as balrog_evaluator  # noqa: E402

CONFIG = BALROG / "balrog" / "config" / "config.yaml"
TASK = "BabyAI-MixedTrainLocal-v0/goto"
INVALID = "zzz no valid action zzz"


def build(seed, task=TASK):
    """An environment built through the patched make_env, exactly as the evaluator builds one."""
    cfg = OmegaConf.load(CONFIG)
    cfg.envs.env_kwargs.seed = int(seed)
    env = balrog_evaluator.make_env("babyai", task, cfg)
    env.reset(seed=int(seed))
    return env


def stream(env, n=12):
    """A vector from the fallback RNG, so two identities are compared as streams.

    Comparing a single drawn action would be a weak test: two distinct streams coincide on one
    discrete draw by chance far too often.
    """
    return balrog_patch._rng(env, INVALID).random(n).tolist()


@pytest.fixture(autouse=True)
def seeded_policy(monkeypatch):
    monkeypatch.setattr(balrog_patch, "POLICY", "random_valid")
    monkeypatch.setattr(balrog_patch, "EPISODE_SEED_BASE", "c-test")
    monkeypatch.setattr(balrog_patch, "FALLBACK_RNG_VERSION", "v2")
    monkeypatch.setattr(balrog_patch, "GENERATION_REPLICATE", 0)


# ------------------------------------------------------------------ identity is actually bound

def test_identity_is_bound_and_correct_at_the_first_substituted_action():
    seed = 424242
    env = build(seed)
    assert balrog_patch.episode_identity(env) == seed
    chosen = env.check_action_validity(INVALID)          # the real substitution path
    assert chosen in list(env.env.language_action_space)
    assert balrog_patch.episode_identity(env) == seed    # still bound after substituting
    env.close()


def test_identity_matches_the_seed_the_environment_actually_used():
    """Binding must come from the environment's own seed, not a parallel bookkeeping value."""
    for seed in (7, 424242, 20260921):
        env = build(seed)
        assert balrog_patch.episode_identity(env) == int(env.env.unwrapped._ha_episode_seed
                                                         if hasattr(env.env.unwrapped,
                                                                    "_ha_episode_seed") else seed)
        assert balrog_patch.episode_identity(env) == seed
        env.close()


# ------------------------------------------------------------------ stream behaviour

def test_identical_identity_reproduces_the_stream():
    a, b = build(424242), build(424242)
    assert stream(a) == stream(b)
    a.close(); b.close()


def test_distinct_identities_derive_distinct_streams():
    """The defect: under the old code these were identical because both keyed on "na"."""
    seeds = [11, 424242, 20260921, 98765]
    streams = []
    for s in seeds:
        e = build(s)
        streams.append(tuple(stream(e)))
        e.close()
    assert len(set(streams)) == len(seeds), "distinct episodes share a fallback stream"


def test_worker_order_and_resume_do_not_change_streams():
    """The key must contain no worker id, pid, file order or wall clock."""
    order_a = [11, 424242, 20260921]
    order_b = [20260921, 11, 424242]
    got = {}
    for s in order_a:
        e = build(s); got[s] = tuple(stream(e)); e.close()
    for s in order_b:                        # different construction order, same identities
        e = build(s)
        assert tuple(stream(e)) == got[s]
        e.close()


def test_generation_replicate_separates_streams(monkeypatch):
    e = build(424242)
    base = stream(e)
    monkeypatch.setattr(balrog_patch, "GENERATION_REPLICATE", 1)
    assert stream(e) != base
    e.close()


def test_substitution_index_advances_the_stream():
    """Successive substitutions in one episode must not repeat the same draw."""
    env = build(424242)
    first = stream(env)
    env.check_action_validity(INVALID)       # appends to failed_candidates
    assert stream(env) != first
    env.close()


# ------------------------------------------------------------------ failure and legacy modes

def test_missing_identity_fails_in_the_seeded_path():
    env = build(424242)
    node = env
    while node is not None:
        if hasattr(node, "_ha_episode_seed"):
            delattr(node, "_ha_episode_seed")
        node = getattr(node, "env", None)
    with pytest.raises(balrog_patch.MissingEpisodeIdentity):
        balrog_patch._rng(env, INVALID)
    env.close()


def test_unseeded_runs_do_not_raise(monkeypatch):
    """Historical fixed-seed artifacts had no identity; they must still replay."""
    monkeypatch.setattr(balrog_patch, "EPISODE_SEED_BASE", None)
    env = build(7)
    node = env
    while node is not None:
        if hasattr(node, "_ha_episode_seed"):
            delattr(node, "_ha_episode_seed")
        node = getattr(node, "env", None)
    assert len(balrog_patch._rng(env, INVALID).random(3)) == 3
    env.close()


def test_injected_legacy_behaviour_makes_the_distinctness_test_fail(monkeypatch):
    """The negative control. Under v1 every episode keyed on "na", so streams collide.

    If this test ever passes with distinct streams, v1 is not reproducing the legacy defect and
    `test_distinct_identities_derive_distinct_streams` has no demonstrated power.
    """
    monkeypatch.setattr(balrog_patch, "FALLBACK_RNG_VERSION", "v1")
    streams = []
    for s in (11, 424242, 20260921, 98765):
        e = build(s)
        streams.append(tuple(stream(e)))
        e.close()
    assert len(set(streams)) == 1, "v1 no longer reproduces the episode-independent legacy stream"


def test_v1_and_v2_streams_differ(monkeypatch):
    env = build(424242)
    v2 = stream(env)
    monkeypatch.setattr(balrog_patch, "FALLBACK_RNG_VERSION", "v1")
    assert stream(env) != v2
    env.close()
