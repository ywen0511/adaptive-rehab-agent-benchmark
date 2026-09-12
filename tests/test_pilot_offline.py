"""Offline pilot invariants; fake responses are not LLM competence measurements."""

from __future__ import annotations

import itertools
import json
import math
import os
import shutil
from dataclasses import replace

import numpy as np
import pytest

from rehab_benchmark import pilot_offline as pilot
from rehab_benchmark.artifacts import file_inventory, write_json
from rehab_benchmark.environment import DoseEnvironment, Episode
from rehab_benchmark.model import Parameters
from rehab_benchmark.pilot_adapter import (
    ARMS,
    Reply,
    ReservationLedger,
    audit_request,
    build_request,
    decode_request,
    require_live,
)
from rehab_benchmark.policies import action_value, learning_weights


@pytest.fixture(scope="module")
def prepared():
    config, family = pilot.load_inputs()
    worlds = pilot.prepare(config, family)
    return config, worlds


def history(world, step=9):
    episode, prior = pilot.unpack(world)
    env = DoseEnvironment(episode, world["seed"])
    for _ in range(step):
        env.step({"normalized_dose": 0.25})
    return episode, prior, env


@pytest.mark.parametrize("world_index", [0, 3, 8, 15, 23])
def test_complete_request_information_parity(prepared, world_index):
    _, worlds = prepared
    _, prior, env = history(worlds[world_index])
    record = env.observe()
    views = {}
    for arm in ARMS:
        request = build_request(record, prior, arm, 819)
        audit_request(request, record, prior, arm, 819)
        assert worlds[world_index]["episode"]["key"] not in json.dumps(request)
        views[arm] = decode_request(request, arm)
    for arm in ("L0", "L-label", "L-order", "L-number"):
        assert views[arm] == views["J0"]
    assert views["J-round"] == views["L-round"]
    assert views["J-missing"] == views["L-missing"]
    rows = [r for r, p in zip(views["J-missing"]["history"], record.padding_mask) if p]
    assert sum(row[3] is None for row in rows) == 5


def test_mask_does_not_leak_canonical_original(prepared):
    _, worlds = prepared
    _, prior, env = history(worlds[0])
    record = env.observe()
    request = build_request(record, prior, "L-missing", 23)
    damaged = json.loads(json.dumps(request))
    damaged["messages"][0]["content"] += " Original: " + str(record.history)
    with pytest.raises(ValueError, match="privacy"):
        audit_request(damaged, record, prior, "L-missing", 23)
    damaged = {**request, "canonical_record": "leak"}
    with pytest.raises(ValueError):
        audit_request(damaged, record, prior, "L-missing", 23)
    with pytest.raises(ValueError):
        build_request({"canonical_record": record}, prior, "J0", 0)
    with pytest.raises(ValueError):
        build_request(record, worlds[0], "J0", 0)


def test_corrupt_budget_history_rejected(prepared):
    _, worlds = prepared
    _, prior, env = history(worlds[0])
    record = env.observe()
    for bad in [
        replace(record, action_mask=(True,) * 4),
        replace(record, remaining_budget_units=12),
        replace(record, elapsed_days=100000),
        replace(record, padding_mask=(True,) * 12),
    ]:
        with pytest.raises(ValueError):
            build_request(bad, prior, "J0", 0)


def test_seed_independence_and_prefix(prepared):
    config, worlds = prepared
    assert len(worlds) == 24
    assert len({w["seed"] for w in worlds}) == 24
    assert len({w["schedule_seed"] for w in worlds}) == 24
    assert not set(w["seed"] for w in worlds) & set(w["schedule_seed"] for w in worlds)
    for w in worlds:
        assert "not_scientific_test" in w["episode"]["key"]
    assert pilot.seed_for(config, "dev/0", "environment") not in [w["seed"] for w in worlds]


@pytest.mark.parametrize("grid,budget", [((0, 1, 2), 4), ((1, 2), 5)])
def test_conditional_action_scores_exhaustive(grid, budget):
    e = Episode(
        "tiny",
        "tiny",
        0,
        Parameters(0.6, 0.4, 0.1, 10, 0.1, 0.001),
        (0.0, 2.0, 9.0),
        grid,
        0.25,
        budget,
        3,
        zero_is_research_action=(grid[0] == 0),
    )
    env = DoseEnvironment(e, 811)
    env.step({"normalized_dose": grid[0] * 0.25})
    r = env.observe()
    result = pilot.conditional_scores(e, r)
    weights = learning_weights(e)
    schedules = list(itertools.product(grid, repeat=2))
    for u, loss in result["losses"].items():
        values = [
            (s, sum(action_value(e, t + 1, a, weights) for t, a in enumerate(s)) / 3)
            for s in schedules
            if sum(s) <= r.remaining_budget_units
        ]
        constrained = max(v for s, v in values if s[0] == int(u))
        assert loss == pytest.approx(max(v for _, v in values) - constrained, abs=1e-12)


def test_ties_final_visit_and_no_future_noise():
    e = Episode(
        "ties",
        "ties",
        0,
        Parameters(0.6, 0, 0, 10, 0.1, 0.001),
        (0.0, 1.0),
        (0, 1, 2),
        0.25,
        3,
        2,
        zero_is_research_action=True,
    )
    env = DoseEnvironment(e, 4)
    assert pilot.conditional_scores(e, env.observe())["optimal_units"] == [0, 1, 2]
    env.step({"normalized_dose": 0.25})
    assert pilot.conditional_scores(e, env.observe())["optimal_units"] == [0, 1, 2]


@pytest.mark.parametrize(
    "raw,reason",
    [
        ('{"normalized_dose":true}', "invalid_dose"),
        ('{"normalized_dose":NaN}', "invalid_dose"),
        ('{"normalized_dose":0,"normalized_dose":1}', "invalid_json"),
        ('{"normalized_dose":0.375}', "off_grid"),
        ('{"normalized_dose":-1}', "invalid_dose"),
        ("", "invalid_json"),
    ],
)
def test_raw_invalids_fallback_without_repair(prepared, raw, reason):
    _, worlds = prepared
    e, _ = pilot.unpack(worlds[0])
    result = pilot.execute_reply(DoseEnvironment(e, 2), Reply(raw))
    assert result["violation_reason"] == reason
    assert result["executed_action"] == 0
    assert result["repair_attempts"] == 0
    assert result["fallback_used"]


def test_budget_failure_and_transport_body_not_executed(prepared):
    _, worlds = prepared
    e, _ = pilot.unpack(worlds[0])
    e = replace(e, budget_units=0)
    result = pilot.execute_reply(DoseEnvironment(e, 4), Reply('{"normalized_dose":1}'))
    assert result["violation_reason"] == "budget_or_future_minimum"
    result = pilot.execute_reply(DoseEnvironment(e, 4), Reply('{"normalized_dose":0}', "timeout"))
    assert not result["valid_action"] and result["response_error"] == "timeout"


def ledger(**changes):
    return ReservationLedger(
        **{
            **dict(
                max_attempts=10,
                max_input_tokens=20,
                max_output_tokens=10,
                total_tokens=300,
                max_cost_micro=300,
            ),
            **changes,
        }
    )


def test_reservation_pessimism_double_settlement_and_no_retry():
    book = ledger()
    i = book.reserve(20)
    assert book.attempts[0]["charged_tokens"] == 30
    with pytest.raises(ValueError):
        book.reserve(1)
    book.settle(i, Reply(None, "timeout", 20, 0))
    with pytest.raises(ValueError):
        book.settle(i, Reply("", input_tokens=20, output_tokens=0))
    assert len(book.attempts) == 1
    for _ in range(4):
        book.settle(book.reserve(20), Reply(None, "transport_error", 20, 0))
    assert book.stopped == "five_consecutive_transport_failures"
    with pytest.raises(ValueError):
        book.reserve(1)


@pytest.mark.parametrize(
    "limits", [{"max_attempts": 0}, {"total_tokens": 29}, {"max_cost_micro": 29}]
)
def test_zero_attempt_and_limits(limits):
    book = ledger(**limits)
    with pytest.raises(ValueError):
        book.reserve(20)
    assert book.attempts == []


@pytest.mark.parametrize("usage", [(None, None), (True, 0), (20, 11), (21, 0)])
def test_usage_unknown_or_overrun_stops(usage):
    book = ledger()
    i = book.reserve(20)
    book.settle(i, Reply("", input_tokens=usage[0], output_tokens=usage[1]))
    assert book.stopped
    assert book.attempts[0]["charged_tokens"] >= 30
    with pytest.raises(ValueError):
        book.reserve(0)


def test_reserve_happens_before_fake_and_exception_retained(prepared, monkeypatch):
    _, worlds = prepared
    _, prior, env = history(worlds[0], 0)
    request = build_request(env.observe(), prior, "J0", 0)
    book = ledger(max_input_tokens=32768, total_tokens=40000, max_cost_micro=40000)

    def throwing(*args):
        assert len(book.attempts) == 1 and book.attempts[0]["status"] == "reserved"
        raise RuntimeError("deliberate internal failure")

    monkeypatch.setattr(pilot, "fake_reply", throwing)
    i, reply = pilot.invoke_fake(request, "J0", "uniform", 0, book)
    assert reply.error == "adapter_exception" and reply.raw is None
    book.settle(i, reply)


def test_live_path_unconditional_stop(monkeypatch):
    def forbidden(*args):
        raise AssertionError("Credential or network access attempted")

    monkeypatch.setattr("os.getenv", forbidden)
    with pytest.raises(RuntimeError, match="not implemented or authorized"):
        require_live()


def test_missing_and_corrupt_config_stop(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "ROOT", tmp_path)
    with pytest.raises(FileNotFoundError):
        pilot.load_inputs()
    (tmp_path / "configs/experiments").mkdir(parents=True)
    (tmp_path / pilot.CONFIG_PATH).write_text("{}")
    (tmp_path / pilot.FAMILY_PATH).write_text("{}")
    with pytest.raises(ValueError, match="mismatch"):
        pilot.load_inputs()


@pytest.fixture(scope="module")
def bundle():
    if os.environ.get("REHAB_PILOT_OFFLINE_SUPERVISED") != "offline_v1":
        pytest.skip("Run scripts/pilot_offline.py tests for budget-supervised integration fixtures")
    return pilot.run()


def test_saved_bundle_semantic_replay(bundle):
    receipt = pilot.replay(bundle)
    assert receipt["probes"] == 432
    assert receipt["trajectory_steps"] == 1152
    assert receipt["live_calls"] == 0
    rows = pilot.read_jsonl(bundle / "trajectories.jsonl")
    assert sum(not r["execution"]["valid_action"] for r in rows) == 480
    events = pilot.read_jsonl(bundle / "raw_events.jsonl")
    assert len(events) == 1584
    assert any(r["reply"]["error"] == "adapter_exception" for r in events)


@pytest.mark.parametrize(
    "name",
    [
        "metrics.json",
        "errors.jsonl",
        "probes.jsonl",
        "trajectories.jsonl",
        "scheduled.json",
        "worlds.json",
    ],
)
def test_rehashed_semantic_tampering_detected(bundle, tmp_path, name):
    target = tmp_path / "tampered"
    shutil.copytree(bundle, target)
    path = target / name
    if name.endswith("jsonl"):
        rows = pilot.read_jsonl(path)
        if name == "errors.jsonl":
            rows.pop()
        elif name == "probes.jsonl":
            rows[0]["executed_conditional_loss"] += 0.123
        else:
            rows[0]["execution"]["outcome"] += 0.123
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    else:
        value = json.loads(path.read_text())
        if name == "metrics.json":
            value["episode_metrics"][0]["utility"] += 0.123
        elif name == "scheduled.json":
            value.pop()
        else:
            value[0]["seed"] += 1
        write_json(path, value)
    manifest = json.loads((target / "manifest.json").read_text())
    manifest["files"] = file_inventory(target)
    write_json(target / "manifest.json", manifest)
    with pytest.raises(ValueError):
        pilot.replay(target)


def test_closed_loop_actions_can_diverge_but_noise_is_paired(prepared):
    _, worlds = prepared
    e, _ = pilot.unpack(worlds[0])
    env_a, env_b = DoseEnvironment(e, 67), DoseEnvironment(e, 67)
    differences = []
    actions_a, actions_b = [], []
    for t in range(12):
        a, b = 0.25, (0.5 if t < 6 else 0.0)
        _, _, _, ia = env_a.step({"normalized_dose": a})
        _, _, _, ib = env_b.step({"normalized_dose": b})
        differences.append(ia["outcome"] - ib["outcome"])
        actions_a.append(1)
        actions_b.append(2 if t < 6 else 0)
    weights = learning_weights(e)
    expected = sum(
        action_value(e, t, a, weights) - action_value(e, t, b, weights)
        for t, (a, b) in enumerate(zip(actions_a, actions_b))
    )
    assert math.fsum(differences) == pytest.approx(expected, abs=1e-12)
    assert env_a.observe().history != env_b.observe().history
    assert np.array_equal(env_a._process, env_b._process)


def test_cached_response_replay_never_invokes_provider(bundle, prepared, monkeypatch):
    def forbidden(*args):
        raise AssertionError("Provider invoked during cached replay")

    monkeypatch.setattr(pilot, "fake_reply", forbidden)
    config, worlds = prepared
    assert (
        pilot.replay_saved_responses(
            worlds, pilot.read_jsonl(bundle / "trajectories.jsonl"), config
        )
        == 1152
    )


def test_shared_prompt_corruption_stops(tmp_path, monkeypatch):
    root = pilot.ROOT
    (tmp_path / "configs/experiments").mkdir(parents=True)
    (tmp_path / "configs/prompts").mkdir()
    for path in (pilot.CONFIG_PATH, pilot.FAMILY_PATH):
        shutil.copyfile(root / path, tmp_path / path)
    (tmp_path / pilot.PROMPT_PATH).write_text("corrupted")
    monkeypatch.setattr(pilot, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="prompt hash"):
        pilot.load_inputs()


def test_network_guard_is_active():
    import sys

    if os.environ.get("REHAB_PILOT_OFFLINE_SUPERVISED") != "offline_v1":
        pytest.skip("Network audit is installed by scripts/pilot_offline.py")

    with pytest.raises(RuntimeError, match="network access forbidden"):
        sys.audit("socket.connect", None)


def test_interruption_preserves_unattempted_denominator(prepared, tmp_path):
    config, worlds = prepared
    plan = pilot.request_plan(config, worlds)
    assert len(plan) == 1584
    write_json(tmp_path / "request_plan.json", plan)
    pilot.record_interruption(tmp_path)
    value = json.loads((tmp_path / "interruption.json").read_text())
    assert value["not_attempted"] == 1584 and value["response_recorded"] == 0
    (tmp_path / "raw_events.jsonl").write_text(
        json.dumps({"id": 0, "reply": {"raw": "invalid"}}) + "\n"
    )
    pilot.record_interruption(tmp_path)
    value = json.loads((tmp_path / "interruption.json").read_text())
    assert value["not_attempted"] == 1583 and value["response_recorded"] == 1


def test_fixture_failure_flushes_raw_before_abort(prepared, monkeypatch):
    config, worlds = prepared
    events = []

    def failing_sink(event):
        events.append(event)
        raise RuntimeError("Simulated disk/pipeline interruption after raw capture")

    with pytest.raises(RuntimeError, match="interruption"):
        pilot.generate(config, worlds, failing_sink)
    assert len(events) == 1 and "request" in events[0] and "reply" in events[0]
