from __future__ import annotations

import json

import pytest

from rehab_benchmark import publication as pub
from rehab_benchmark import runtime, transports
from rehab_benchmark.data import sha256

LIMITS = {"attempts": 4, "request_bytes": 32768, "response_bytes": 65536, "total_tokens": 100}


class Fake:
    identity = {"backend": "injected_fake_v1"}
    calls = 0

    def reserve_tokens(self, request):
        return 10

    def __call__(self, request):
        self.calls += 1
        return transports.envelope('{"normalized_dose":0.25}', 3, 2)


def journal(tmp_path, plan=None, limits=None):
    return runtime.Journal(
        tmp_path / "journal.sqlite",
        Fake.identity,
        plan or [{"id": "a"}, {"id": "b"}],
        limits or LIMITS,
    )


def test_resume_never_calls_backend_twice(tmp_path):
    fake = Fake()
    j = journal(tmp_path)
    first = j.dispatch("a", {"x": 1}, fake)
    j.close()
    j = journal(tmp_path)
    assert j.dispatch("a", {"x": 1}, fake) == first
    assert fake.calls == 1
    j.close()


def test_uncertain_dispatch_is_retained_and_not_retried(tmp_path):
    class Broken(Fake):
        def __call__(self, request):
            raise ConnectionError("simulated connection lost")

    j = journal(tmp_path)
    with pytest.raises(ConnectionError):
        j.dispatch("a", {}, Broken())
    assert j.events()[0]["state"] == "dispatched"
    j.close()
    j = journal(tmp_path)
    with pytest.raises(runtime.StopRun, match="uncertain"):
        j.dispatch("a", {}, Fake())
    with pytest.raises(runtime.StopRun, match="uncertain"):
        j.dispatch("b", {}, Fake())
    j.close()


@pytest.mark.parametrize("usage", [(None, None), (999, 2), (-1, 1)])
def test_usage_failure_saves_response_and_stops_next(tmp_path, usage):
    class Usage(Fake):
        def __call__(self, request):
            return transports.envelope("invalid", *usage)

    j = journal(tmp_path)
    result = j.dispatch("a", {}, Usage())
    assert result["stop"]
    assert j.events()[0]["reply"]["reply"]["raw"] == "invalid"
    with pytest.raises(runtime.StopRun):
        j.dispatch("b", {}, Fake())
    j.close()


def test_changed_identity_plan_and_request_stop(tmp_path):
    j = journal(tmp_path)
    j.dispatch("a", {}, Fake())
    with pytest.raises(ValueError, match="request mismatch"):
        j.dispatch("a", {"changed": 1}, Fake())
    j.close()
    with pytest.raises(ValueError, match="identity"):
        runtime.Journal(
            tmp_path / "journal.sqlite", {"backend": "different"}, [{"id": "a"}], LIMITS
        )


def test_budget_and_request_limits_prevent_dispatch(tmp_path):
    j = journal(tmp_path, limits={**LIMITS, "total_tokens": 1})
    fake = Fake()
    with pytest.raises(runtime.StopRun, match="reservation"):
        j.dispatch("a", {}, fake)
    with pytest.raises(runtime.StopRun, match="byte"):
        j.dispatch("a", {"large": "x" * 40000}, fake)
    assert fake.calls == 0 and j.events() == []
    j.close()


def test_unplanned_request_stops(tmp_path):
    j = journal(tmp_path)
    with pytest.raises(ValueError, match="Unscheduled"):
        j.dispatch("unknown", {}, Fake())
    j.close()


@pytest.mark.parametrize(
    "factory",
    [
        lambda: transports.LocalTransformers({}),
        lambda: transports.SubscriptionCLI({}, None),
        pub.HuggingFaceStore,
    ],
)
def test_real_factories_stop_before_sdk_or_credential_access(factory):
    with pytest.raises(ValueError, match="ZERO-COST LOCK"):
        factory()


def test_official_commands_are_not_shell_or_api_routes():
    messages = [{"role": "system", "content": "shared"}, {"role": "user", "content": "visible"}]
    command, stdin = transports.cli_command("claude", "claude", "owner-selected", messages)
    assert "--bare" not in command and "--tools" in command and stdin == "visible"
    command, stdin = transports.cli_command("codex", "codex", "owner-selected", messages)
    assert "--json" in command and "--ephemeral" in command
    assert json.loads(stdin) == messages


def test_codex_usage_and_tools_are_distinguished():
    rows = [
        {"type": "item.completed", "item": {"type": "agent_message", "text": "bad json"}},
        {"type": "turn.completed", "usage": {"input_tokens": 5, "output_tokens": 2}},
    ]
    result = transports.parse_cli("codex", "\n".join(map(json.dumps, rows)), "", 0)
    assert result["reply"]["raw"] == "bad json"
    assert result["reply"]["input_tokens"] == 5
    rows.insert(0, {"type": "item.completed", "item": {"type": "command_execution"}})
    assert transports.parse_cli("codex", "\n".join(map(json.dumps, rows)), "", 0)["stop"]


@pytest.mark.parametrize("body", ["not-json", '{"is_error":true}', '{"subtype":"error_max_turns"}'])
def test_cli_failures_are_not_success(body):
    assert transports.parse_cli("claude", body, "", 0)["stop"]


def test_claude_counts_cache_tokens_without_using_estimated_dollars():
    result = transports.parse_cli(
        "claude",
        json.dumps(
            {
                "subtype": "success",
                "result": "{}",
                "usage": {
                    "input_tokens": 1,
                    "cache_creation_input_tokens": 2,
                    "cache_read_input_tokens": 3,
                    "output_tokens": 4,
                },
                "total_cost_usd": 99,
            }
        ),
        "",
        0,
    )
    assert result["reply"]["input_tokens"] == 6 and "actual_cost" not in result


class MockStore:
    is_remote = False

    def __init__(self):
        self.versions = {"a" * 40: {}}
        self.current = "a" * 40
        self.commits = 0
        self.private = True
        self.lose_ack = False
        self.corrupt = False

    def head(self, repo):
        return self.current, self.private

    def paths(self, repo, commit):
        return set(self.versions[commit])

    def commit(self, repo, parent, additions):
        assert parent == self.current
        self.commits += 1
        files = {**self.versions[parent], **{k: p.read_bytes() for k, p in additions.items()}}
        self.current = f"{self.commits:040x}"
        self.versions[self.current] = files
        if self.lose_ack:
            self.lose_ack = False
            raise ConnectionError("mock lost acknowledgment after commit")
        return self.current

    def download(self, repo, commit, name, target):
        target.write_bytes(b"corrupt" if self.corrupt else self.versions[commit][name])


def publish(tmp_path, store, allowance=1000, validator=lambda root: None):
    root = tmp_path / "payload"
    root.mkdir(exist_ok=True)
    (root / "metrics.json").write_text('{"utility":1}')
    return pub.publish_verified(
        root,
        "ywen0511/adaptive-rehab-runs",
        "runs/unit",
        store,
        tmp_path / "receipt.json",
        allowance,
        validator,
    )


def test_upload_verify_idempotent_and_mock_labeled(tmp_path):
    store = MockStore()
    first = publish(tmp_path, store)
    second = publish(tmp_path, store)
    assert store.commits == 1 and first["revision"] == second["revision"]
    assert second["status"] == "verified_mock_only" and not second["remote_verified"]


@pytest.mark.parametrize("kind", ["inputs", "runs"])
def test_organization_destinations_use_same_verified_algorithm(tmp_path, kind):
    root = tmp_path / "payload"
    root.mkdir()
    (root / "evidence.txt").write_text("synthetic test only")
    result = pub.publish_verified(
        root,
        "adaptive-rehab-research/adaptive-rehab-" + kind,
        "runs/unit" if kind == "runs" else "",
        MockStore(),
        tmp_path / "receipt.json",
        1000,
        lambda _: None,
    )
    assert result["status"] == "verified_mock_only"
    assert not result["remote_verified"]


def test_organization_allowlist_does_not_unlock_live_upload():
    with pytest.raises(ValueError, match="ZERO-COST LOCK"):
        pub.HuggingFaceStore()


def test_lost_commit_ack_reconciles_without_second_upload(tmp_path):
    store = MockStore()
    store.lose_ack = True
    with pytest.raises(ConnectionError):
        publish(tmp_path, store)
    assert (
        json.loads((tmp_path / "receipt.json").read_text())["status"]
        == "commit_pending_or_uncertain"
    )
    assert publish(tmp_path, store)["status"] == "verified_mock_only" and store.commits == 1


def test_collision_never_overwrites(tmp_path):
    store = MockStore()
    store.versions[store.current]["runs/unit/metrics.json"] = b"old evidence"
    with pytest.raises(ValueError, match="collision"):
        publish(tmp_path, store)
    assert store.commits == 0


@pytest.mark.parametrize("condition", ["public", "quota", "corrupt", "semantic"])
def test_publication_failed_gates(tmp_path, condition):
    store = MockStore()
    if condition == "public":
        store.private = False
    if condition == "corrupt":
        store.corrupt = True

    def validate(root):
        if condition == "semantic":
            raise ValueError("semantic failure")

    with pytest.raises(ValueError):
        publish(tmp_path, store, 0 if condition == "quota" else 1000, validate)
    if condition != "corrupt":
        assert store.commits == 0


def test_closed_loop_resume_and_saved_response_replay(tmp_path):
    from rehab_benchmark.pilot_offline import load_inputs, prepare

    config, family = load_inputs()
    worlds = prepare(config, family)[:1]
    fake = Fake()
    limits = {**LIMITS, "attempts": 24, "total_tokens": 1000}
    path = tmp_path / "run.sqlite"
    first = runtime.run_closed(worlds, fake, path, limits)
    second = runtime.run_closed(worlds, fake, path, limits, replay_only=True)
    assert first == second and fake.calls == 24
    assert first["attempted"] == first["scheduled"] == 24
    # Recompute metrics from raw execution outcomes, not cached summaries.
    for arm in ("J0", "L0"):
        rows = [r for r in first["rows"] if r["arm"] == arm]
        assert first["metrics"][arm]["utility"] == sum(r["execution"]["outcome"] for r in rows) / 12
    assert sha256(path)


@pytest.mark.parametrize("stage", ["probes", "closed"])
def test_complete_workflow_upload_and_semantic_tamper(tmp_path, stage):
    from rehab_benchmark import runtime_workflow as workflow
    from rehab_benchmark.delivery import inventory
    from rehab_benchmark.pilot_offline import load_inputs, prepare

    config, family = load_inputs()
    run = tmp_path / "run"
    worlds = prepare(config, family)[:1]
    workflow.execute(run, worlds, Fake(), {**LIMITS, "attempts": 24, "total_tokens": 1000}, stage)
    assert workflow.validate(run)["new_model_calls"] == 0
    store = MockStore()
    result = pub.publish_verified(
        run,
        "ywen0511/adaptive-rehab-runs",
        "runs/unit",
        store,
        tmp_path / "receipt.json",
        10000000,
        workflow.validate,
    )
    assert result["status"] == "verified_mock_only"
    output = json.loads((run / "result.json").read_text())
    output["rows"][0]["execution"]["outcome"] += 1
    (run / "result.json").write_text(json.dumps(output))
    manifest = json.loads((run / "manifest.json").read_text())
    manifest["files"] = [r for r in inventory(run) if r["path"] != "manifest.json"]
    (run / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="semantic"):
        workflow.validate(run)


def test_out_of_order_dispatch_rejected(tmp_path):
    j = journal(tmp_path)
    with pytest.raises(ValueError, match="order"):
        j.dispatch("b", {}, Fake())
    j.close()


def test_local_model_code_with_injected_objects_only(tmp_path, monkeypatch):
    import contextlib
    import sys
    from types import SimpleNamespace

    from rehab_benchmark.delivery import inventory

    class Tensor:
        shape = (1, 4)

        def to(self, device):
            assert device == "fake_device"
            return self

    class Output:
        shape = (1, 6)

        def __getitem__(self, key):
            return [1, 2]

    class Tokenizer:
        @classmethod
        def from_pretrained(cls, root, **kwargs):
            assert kwargs == {"local_files_only": True, "trust_remote_code": False}
            return cls()

        def apply_chat_template(self, messages, **kwargs):
            return Tensor()

        def decode(self, ids, **kwargs):
            return '{"normalized_dose":0.25}'

    class Model:
        @classmethod
        def from_pretrained(cls, root, **kwargs):
            assert kwargs["local_files_only"] and kwargs["use_safetensors"]
            assert not kwargs["trust_remote_code"]
            return cls()

        def to(self, device):
            pass

        def eval(self):
            pass

        def generate(self, ids, **kwargs):
            assert kwargs == {"do_sample": False, "num_beams": 1, "max_new_tokens": 2}
            return Output()

    monkeypatch.setattr(transports, "require_operation", lambda op: None)
    monkeypatch.setitem(
        sys.modules,
        "torch",
        SimpleNamespace(__version__="fake", inference_mode=contextlib.nullcontext),
    )
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(__version__="fake", AutoTokenizer=Tokenizer, AutoModelForCausalLM=Model),
    )
    (tmp_path / "config.json").write_text("{}")
    config = {
        "model_directory": str(tmp_path),
        "model_files": inventory(tmp_path),
        "zero_cost_allocation_verified": True,
        "torch_version": "fake",
        "transformers_version": "fake",
        "device": "fake_device",
        "model_id": "fixture",
        "model_revision": "a" * 40,
        "max_input_tokens": 4,
        "max_new_tokens": 2,
    }
    adapter = transports.LocalTransformers(config)
    response = adapter({"messages": []})
    assert response["reply"]["input_tokens"] == 4
    assert response["reply"]["output_tokens"] == 2
    config["max_input_tokens"] = 3
    with pytest.raises(runtime.StopRun, match="no_truncation"):
        adapter({"messages": []})


def test_process_transport_with_harmless_local_program(tmp_path, monkeypatch):
    import sys

    for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    stdout, stderr, code = transports.bounded_process(
        [sys.executable, "-c", "import sys; print(sys.stdin.read())"], "fixture", tmp_path
    )
    assert stdout.strip() == "fixture" and not stderr and code == 0


@pytest.mark.parametrize("condition", ["timeout", "output"])
def test_process_limits_keep_uncertain_state(tmp_path, monkeypatch, condition):
    import sys

    for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    command = "import time; time.sleep(0.2)" if condition == "timeout" else "print('x'*2000)"
    with pytest.raises(runtime.StopRun):
        transports.bounded_process(
            [sys.executable, "-c", command],
            "",
            tmp_path,
            seconds=0.02 if condition == "timeout" else 5,
            byte_limit=64,
        )


def test_api_override_stops_without_exposing_value(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-not-a-real-key")
    with pytest.raises(runtime.StopRun, match="override"):
        transports.bounded_process(["must-not-run"], "", tmp_path)
    assert not list(tmp_path.iterdir())


def test_process_secret_shape_redacted_before_disk(tmp_path, monkeypatch):
    import sys

    for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    out, _, _ = transports.bounded_process(
        [sys.executable, "-c", "print('hf_'+'x'*30)"], "", tmp_path
    )
    assert "[REDACTED_SECRET]" in out
    assert ("hf_" + "x" * 30) not in (tmp_path / "stdout.log").read_text()
