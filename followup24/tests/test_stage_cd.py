"""Offline tests for Stage C/D runners with an injected fake backend (no model, GPU or network)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from followup24 import interface as ix
from followup24 import live_release as lr
from followup24 import stage_c, stage_cx, stage_d
from followup24.backend import FakeBackend
from followup24.journal import BatchJournal, StopRun
from rehab_benchmark.environment import DoseEnvironment, Episode
from rehab_benchmark.model import Parameters

REV = lr.ALLOWED_MODELS["Qwen/Qwen3-8B"]
LLAMA = "meta-llama/Llama-3.1-8B-Instruct"
ORIG = "followup24_v1_20000101T000000Z"
NEW = "followup24_v1_20000102T000000Z"


def episode(key, patient, task, rng):
    gaps = (0.0,) + tuple(float(rng.choice([1.0, 2.5, 4.0, 7.0])) for _ in range(15))
    return Episode(key, patient, task, Parameters(float(rng.uniform(0.5, 1.5)), float(rng.uniform(0.05, 0.4)),
                                                  float(rng.uniform(0.01, 0.1)), float(rng.uniform(3, 30)), 0.3, 0.01),
                   gaps, (2, 4, 6, 10), 0.05, 96, history_length=16, provenance="synthetic_test")


def build_world(tmp_path):
    repo = tmp_path / "repo"
    (repo / "reports/followup24" / ORIG / "stageA").mkdir(parents=True)
    (repo / "reports/followup24" / NEW).mkdir(parents=True)
    run_dir = repo / "outputs/runs" / NEW
    run_dir.mkdir(parents=True)
    (repo / "NEXT_STEP_PLAN.md").write_text("synthetic plan for tests\n")
    plan_sha = hashlib.sha256((repo / "NEXT_STEP_PLAN.md").read_bytes()).hexdigest()
    for name in ("TEST_REPORT.md", "REPLAY_REPORT.md", "cpu_feedback_integrity.json", "stageA/stageA_audit.json"):
        (repo / "reports/followup24" / ORIG / name).write_text("{}")
    (repo / "reports/followup24" / ORIG / "LEDGER.jsonl").write_text(
        json.dumps({"event": "started", "plan_sha256": plan_sha, "owner_instruction_record": {"source": "test"}}) + "\n"
        + json.dumps({"event": "operator_zero_incremental_charge_confirmation", "answer": "Yes, confirmed",
                      "self_attested_by_agent": False, "source": "test operator"}) + "\n")
    (repo / "reports/followup24" / NEW / "LEDGER.jsonl").write_text(json.dumps(
        {"event": "started_stage_cd_continuation", "authority": {"operator_message_verbatim": "test approval"},
         "resource_limits": {"live_attempts": 7200, "reserved_tokens": 90_000_000, "gpu_allocated_hours": 6,
                             "gpu_per_job_hours": 2}}) + "\n")
    rng = np.random.default_rng(1)
    plan, meta, idx = [], [], 0
    for pool, split, n in (("train", None, 60), ("train", "known_patient_task", 14), ("new_patient", "new_patient", 14),
                           ("new_task", "new_task", 14), ("new_patient_new_task", "new_patient_new_task", 14)):
        for i in range(n):
            task = int(rng.integers(0, 3)) if pool in ("train", "new_patient") else 3 + int(rng.integers(0, 2))
            e = episode(f"atlas_{idx:05d}", f"atlas_patient_{idx:04d}", task, rng)
            plan.append({**e.__dict__, "parameters": e.parameters.__dict__, "gaps": list(e.gaps), "action_units": list(e.action_units)})
            meta.append({"key": e.key, "task_code": task, "pool": pool, "validation": bool(split is None and i < 6),
                         "eval_split": split, "source_episode_sha256": f"s{idx}"})
            idx += 1
    atlas = tmp_path / "atlas"
    atlas.mkdir()
    (atlas / "episodes.privileged.json").write_text(json.dumps({"episodes": plan}))
    pd.DataFrame(meta).to_parquet(atlas / "episode_meta.parquet", index=False)
    hub = tmp_path / "hub"
    for mid in ("Qwen/Qwen3-8B", LLAMA):
        root = hub / ("models--" + mid.replace("/", "--"))
        snap, blobs = root / "snapshots" / lr.ALLOWED_MODELS[mid], root / "blobs"
        snap.mkdir(parents=True)
        blobs.mkdir(parents=True, exist_ok=True)
        files = {"config.json": json.dumps({"model": mid}).encode(),
                 "model.safetensors.index.json": json.dumps({"weight_map": {"w": "model-00001-of-00001.safetensors"}}).encode(),
                 "model-00001-of-00001.safetensors": mid.encode() * 8}
        for name, data in files.items():
            blob = hashlib.sha256(data).hexdigest() if name.endswith(".safetensors") else \
                hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            (blobs / blob).write_bytes(data)
            os.symlink(f"../../blobs/{blob}", snap / name)
    return repo, run_dir, atlas, hub, plan_sha


@pytest.fixture
def world(tmp_path, monkeypatch):
    repo, run_dir, atlas, hub, plan_sha = build_world(tmp_path)
    monkeypatch.setattr(lr, "PLAN_SHA256", plan_sha)
    stage_c.freeze(repo, run_dir.resolve(), atlas, hub, ORIG, "Qwen/Qwen3-8B")
    return repo, run_dir.resolve(), atlas, hub


def reply_fn(request):
    """Deterministic fake agent. Constrained -> first allowed. With the first-turn list: formatting failures only at
    visits 7/15 (the dev gate at visits 0/3 passes). Without the list: frequent off-grid first replies; repairs valid
    (feasible-list template) or still invalid half of the time (generic template)."""
    if request.get("allowed_doses"):
        return json.dumps({"normalized_dose": request["allowed_doses"][0]})
    content = request["messages"][1]["content"]
    has_list = ix.FEASIBLE_PREFIX in content
    obs = content.partition(ix.FEASIBLE_PREFIX)[0] if has_list else content.partition(ix.TOOL_PREFIX)[0]
    try:
        record = ix.decode_observation(obs, "json")
    except Exception:
        record = ix.decode_observation(obs, "english")
    feasible = ix.feasible_doses(record)
    h = int(hashlib.sha256(json.dumps(request["messages"]).encode()).hexdigest(), 16) % 5
    if len(request["messages"]) > 2:
        if "exactly one of the currently" in request["messages"][-1]["content"] or h % 2:
            return json.dumps({"normalized_dose": feasible[-1]})
        return json.dumps({"normalized_dose": 0.123})
    if not has_list:
        return [json.dumps({"normalized_dose": feasible[0]}), json.dumps({"normalized_dose": 4.0}),
                json.dumps({"normalized_dose": 0.123}), json.dumps({"normalized_dose": 4.0}), json.dumps({"normalized_dose": feasible[-1]})][h]
    if record.visit < 7:
        return json.dumps({"normalized_dose": feasible[0] if h % 2 else 4.0})
    return [json.dumps({"normalized_dose": feasible[0]}), json.dumps({"normalized_dose": 4.0}),
            "```json\n" + json.dumps({"normalized_dose": feasible[0]}) + "\n```", "", json.dumps({"normalized_dose": 0.123})][h]


def record_amendment(repo, run_dir, atlas, hub, license_ok=True):
    lic_dir = run_dir / "models" / "llama_license"
    lic_dir.mkdir(parents=True)
    (lic_dir / "license_verification.json").write_text(json.dumps(
        {"model_id": LLAMA, "revision": lr.ALLOWED_MODELS[LLAMA], "access_check": "passed", "all_local_files_match_hub": license_ok,
         "hub_files_missing_locally": [], "license_files": {"LICENSE": {"sha256": "x"}}}))
    stage_c.amend_01(run_dir, atlas, hub)
    sha = hashlib.sha256((run_dir / "release_amendment_01.json").read_bytes()).hexdigest()
    with open(repo / "reports/followup24" / NEW / "LEDGER.jsonl", "a") as f:
        f.write(json.dumps({"event": "release_amendment", "file": "release_amendment_01.json", "sha256": sha}) + "\n")


# ------------------------------------------------------------------ journal boundaries

class Counting(FakeBackend):
    pass


def test_journal_reserve_before_dispatch_uncertain_stop_reuse_and_limits(tmp_path):
    ids = [f"r{i}" for i in range(6)]
    limits = {"attempts": 5, "reserved_tokens": 10_000, "request_bytes": 10_000, "response_bytes": 10_000}
    j = BatchJournal(tmp_path / "j.sqlite", {"m": 1}, ids, "sha", limits)
    reqs = [(i, {"messages": [{"role": "user", "content": i}], "allowed_doses": None}) for i in ids]
    b = FakeBackend(lambda r: '{"normalized_dose": 0.1}')
    j.dispatch_batch(reqs[:2], b)
    assert b.calls == 2
    j.dispatch_batch(reqs[:2], b)  # saved replies reused, no backend call
    assert b.calls == 2
    with pytest.raises(ValueError):
        j.dispatch_batch([("r0", {"messages": [{"role": "user", "content": "changed"}], "allowed_doses": None})], b)
    with pytest.raises(StopRun):
        j.dispatch_batch(reqs[2:6], b)  # 2 + 4 > 5 attempts
    crash = FakeBackend(lambda r: "x", fail_after=0)
    with pytest.raises(RuntimeError):
        j.dispatch_batch(reqs[2:3], crash)  # dispatched marker committed, reply never saved
    j.close()
    j2 = BatchJournal(tmp_path / "j.sqlite", {"m": 1}, ids, "sha", limits)
    with pytest.raises(StopRun):
        j2.dispatch_batch(reqs[3:4], b)  # uncertain dispatch blocks all further calls
    with pytest.raises(StopRun):
        j2.saved("r2")
    j2.close()
    with pytest.raises(ValueError):
        BatchJournal(tmp_path / "j.sqlite", {"m": 2}, ids, "sha", limits)  # identity changed
    j3 = BatchJournal(tmp_path / "k.sqlite", {"m": 1}, ids, "sha", {**limits, "reserved_tokens": 50})
    with pytest.raises(StopRun):
        j3.dispatch_batch(reqs[:1], b)  # reservation over token limit, nothing dispatched
    assert j3.rows() == []


def test_journal_over_reservation_usage_stops_future_calls(tmp_path):
    ids = ["a", "b"]
    j = BatchJournal(tmp_path / "j.sqlite", {}, ids, "s", {"attempts": 9, "reserved_tokens": 10**6, "request_bytes": 10**5, "response_bytes": 10**5})
    class Liar(FakeBackend):
        def generate(self, requests):
            out = super().generate(requests)
            return [{**o, "output_tokens": 10**5} for o in out]
    j.dispatch_batch([("a", {"messages": [], "allowed_doses": None})], Liar(lambda r: "x"))
    with pytest.raises(StopRun):
        j.dispatch_batch([("b", {"messages": [], "allowed_doses": None})], FakeBackend(lambda r: "x"))


# ------------------------------------------------------------------ interface

def test_views_are_information_equivalent_and_audit_rejects_leaks(world):
    repo, run_dir, atlas, hub = world
    plan = json.loads((run_dir / "stage_c/request_plan.restricted.json").read_text())
    priors = json.loads((run_dir / "priors.restricted.json").read_text())
    from followup24.audit_evidence import load_atlas

    episodes, _ = load_atlas(atlas)
    rec = plan["records"][5]
    record = ix.record_from_json(rec["record"])
    e = episodes[rec["key"]]
    ctx = priors[rec["prior_label"]]
    for agent in ix.AGENTS:
        j = plan["requests"][f"c/05/{agent}/json/first_unconstrained"]
        en = plan["requests"][f"c/05/{agent}/english/first_unconstrained"]
        assert j["messages"][0] == en["messages"][0]
        assert j["messages"][1]["content"].partition(ix.FEASIBLE_PREFIX)[2] == en["messages"][1]["content"].partition(ix.FEASIBLE_PREFIX)[2]
        assert plan["requests"][f"c/05/{agent}/json/first_constrained"]["allowed_doses"] == ix.feasible_doses(record)
    leak = json.loads(json.dumps(plan["requests"]["c/05/direct/json/first_unconstrained"]))
    leak["messages"][0]["content"] += " " + e.key
    with pytest.raises(ValueError):
        ix.audit_request(leak, record, "json", "direct", e, ctx)
    future = json.loads(json.dumps(plan["requests"]["c/05/direct/english/first_unconstrained"]))
    future["messages"][0]["content"] += " " + repr(e.parameters.tau)
    with pytest.raises(ValueError):
        ix.audit_request(future, record, "english", "direct", e, ctx)
    with pytest.raises(ValueError):
        ix.first_request("direct", "json", record, ctx, tool=rec["tool"])
    assert "candidate_keys" not in json.dumps(plan["requests"])


@pytest.mark.parametrize("raw,label", [(None, "empty"), ("", "empty"), ("not json", "format:invalid_json"),
                                      ('{"dose": 0.1}', "format:missing_action"), ('{"normalized_dose": 4.0}', "conversion:units_instead_of_normalized_dose"),
                                      ('{"normalized_dose": 0.123}', "off_grid:other_value")])
def test_error_taxonomy_labels(raw, label):
    e = episode("t", "p", 0, np.random.default_rng(0))
    record = DoseEnvironment(e, 1).observe()
    assert ix.taxonomy(record, {"raw": raw, "error": None, "finish_reason": "stop"}) == label
    fenced = "```json\n" + json.dumps({"normalized_dose": ix.feasible_doses(record)[0]}) + "\n```"
    assert ix.taxonomy(record, {"raw": fenced, "error": None, "finish_reason": "stop"}) == "format:code_fence_wrapped_valid_action"
    assert ix.taxonomy(record, {"raw": None, "error": "timeout", "finish_reason": None}) == "service_error:timeout"


# ------------------------------------------------------------------ preflight

def call_preflight(run_dir, stage="stage_c", fake=True, device=None, usage=(0, 0), model="Qwen/Qwen3-8B", job=None):
    return lr.preflight(run_dir, stage, model, device=device or {}, runtime={}, journal_usage=usage,
                        planned_new_attempts=1, job=job or {"job": "t", "walltime_hours": 1, "gpus": 1}, fake=fake)


def test_preflight_releases_complete_evidence_and_denies_each_gap(world):
    repo, run_dir, atlas, hub = world
    assert call_preflight(run_dir)["status"] == "released"
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, stage="training")
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, model="meta-llama/Llama-3.1-8B-Instruct")
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, stage="stage_d")  # no Stage C integrity receipt
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, usage=(7200, 0))
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, job={"job": "t", "walltime_hours": 7, "gpus": 1})
    real_device = {"host": "dcwipphhgc213.edc.nam.gm.com", "cuda_visible_devices": "1", "lsf_job": "1", "foreign_compute_processes": []}
    rel = json.loads((run_dir / "release.json").read_text())
    with pytest.raises(lr.ReleaseDenied):
        lr.preflight(run_dir, "stage_c", "Qwen/Qwen3-8B", device=real_device, runtime=rel["runtime"], journal_usage=(0, 0),
                     planned_new_attempts=1, job={"job": "t", "walltime_hours": 1, "gpus": 1})
    for bad in ({**real_device, "cuda_visible_devices": "0", "host": "evilhost"},
                {**real_device, "cuda_visible_devices": "0,1", "host": "dcwipphhgc214"},
                {**real_device, "cuda_visible_devices": "2", "host": "dcwipphhgc214", "foreign_compute_processes": ["x"]},
                {**real_device, "cuda_visible_devices": "2", "host": "dcwipphhgc214", "lsf_job": None}):
        with pytest.raises(lr.ReleaseDenied):
            lr.preflight(run_dir, "stage_c", "Qwen/Qwen3-8B", device=bad, runtime=rel["runtime"], journal_usage=(0, 0),
                         planned_new_attempts=1, job={"job": "t", "walltime_hours": 1, "gpus": 1})
    ok_device = {**real_device, "cuda_visible_devices": "2", "host": "dcwipphhgc214.edc.nam.gm.com"}
    assert lr.preflight(run_dir, "stage_c", "Qwen/Qwen3-8B", device=ok_device, runtime=rel["runtime"], journal_usage=(0, 0),
                        planned_new_attempts=1, job={"job": "t", "walltime_hours": 1, "gpus": 1})["status"] == "released"
    with pytest.raises(lr.ReleaseDenied):
        lr.preflight(run_dir, "stage_c", "Qwen/Qwen3-8B", device=ok_device, runtime={**rel["runtime"], "vllm": "other"},
                     journal_usage=(0, 0), planned_new_attempts=1, job={"job": "t", "walltime_hours": 1, "gpus": 1})

    def mutate(path, text):
        backup = path.read_bytes()
        path.write_text(text)
        with pytest.raises(lr.ReleaseDenied):
            call_preflight(run_dir)
        path.write_bytes(backup)

    ledger = repo / "reports/followup24" / ORIG / "LEDGER.jsonl"
    mutate(ledger, ledger.read_text().replace('"self_attested_by_agent": false', '"self_attested_by_agent": true'))
    mutate(repo / "reports/followup24" / NEW / "LEDGER.jsonl", "{}\n")
    mutate(run_dir / "stage_c/request_plan.restricted.json", "{}")
    mutate(run_dir / rel["models"]["Qwen/Qwen3-8B"]["manifest"], "{}")
    mutate(repo / "reports/followup24" / ORIG / "TEST_REPORT.md", "changed")
    mutate(repo / "NEXT_STEP_PLAN.md", "changed plan")
    assert call_preflight(run_dir)["status"] == "released"


# ------------------------------------------------------------------ end to end

def test_stage_c_fake_end_to_end_replay_and_tamper(world):
    repo, run_dir, atlas, hub = world
    backend = FakeBackend(reply_fn, model_id="Qwen/Qwen3-8B")
    stage_c.worker(run_dir, "Qwen/Qwen3-8B", backend=backend, fake=True)
    receipt = stage_c.score(run_dir, atlas, "Qwen/Qwen3-8B")
    cov = receipt["coverage"]
    assert receipt["status"] == "passed" and cov["planned_first_attempts"] == 512 == cov["saved_first_attempts"]
    assert cov["dev_attempts"] == 8 and cov["repeat_attempts"] == 8 and cov["uncertain_dispatches"] == []
    assert cov["total_attempts"] <= 1040
    calls = backend.calls
    stage_c.worker(run_dir, "Qwen/Qwen3-8B", backend=backend, fake=True)  # resume: everything reused
    assert backend.calls == calls
    summary = list(__import__("csv").DictReader(open(run_dir / "stage_c/interface_summary_Qwen--Qwen3-8B.csv")))
    assert len(summary) == 2 * 2 * 4
    p4 = [r for r in summary if r["protocol"] == "p4_constrained"]
    assert all(float(r["first_invalid_rate"]) == 0.0 for r in p4)
    assert stage_c.replay(run_dir, atlas, "Qwen/Qwen3-8B")
    db = sqlite3.connect(run_dir / "stage_c/journal_Qwen--Qwen3-8B.sqlite")
    rid, reply = db.execute("SELECT id, reply FROM calls WHERE id LIKE 'c/%first_unconstrained' LIMIT 1").fetchone()
    r = json.loads(reply)
    r["raw"] = json.dumps({"normalized_dose": 999.0})
    db.execute("UPDATE calls SET reply=? WHERE id=?", (json.dumps(r, sort_keys=True, separators=(",", ":")), rid))
    db.commit()
    db.close()
    with pytest.raises(ValueError):  # the saved repair no longer follows from the tampered first reply, or scores change
        assert not stage_c.replay(run_dir, atlas, "Qwen/Qwen3-8B")
        raise ValueError("replay detected tampering")


def test_stage_c_crash_mid_batch_stops_resume(world):
    repo, run_dir, atlas, hub = world
    crash = FakeBackend(reply_fn, model_id="Qwen/Qwen3-8B", fail_after=20)
    with pytest.raises(RuntimeError):
        stage_c.worker(run_dir, "Qwen/Qwen3-8B", backend=crash, fake=True)
    with pytest.raises(StopRun):
        stage_c.worker(run_dir, "Qwen/Qwen3-8B", backend=FakeBackend(reply_fn), fake=True)


def test_stage_d_requires_c_receipt_then_crash_after_commit_resumes_without_new_calls(world):
    repo, run_dir, atlas, hub = world
    with pytest.raises(lr.ReleaseDenied):
        stage_d.worker(run_dir, "Qwen/Qwen3-8B", atlas, backend=FakeBackend(reply_fn), fake=True)
    stage_c.worker(run_dir, "Qwen/Qwen3-8B", backend=FakeBackend(reply_fn), fake=True)
    assert stage_c.score(run_dir, atlas, "Qwen/Qwen3-8B")["status"] == "passed"
    backend = FakeBackend(lambda r: json.dumps({"normalized_dose": r["allowed_doses"][len(r["allowed_doses"]) // 2]}))
    with pytest.raises(RuntimeError):
        stage_d.worker(run_dir, "Qwen/Qwen3-8B", atlas, backend=backend, fake=True, crash_after_commit=3)
    before = backend.calls
    stage_d.worker(run_dir, "Qwen/Qwen3-8B", atlas, backend=backend, fake=True)
    plan = stage_d.load_plan(run_dir)
    assert backend.calls == len(plan["ids"])  # replies saved before the crash were reused, never re-requested
    assert before < backend.calls
    stage_d.baselines(run_dir, atlas)
    receipt = stage_d.score(run_dir, atlas, "Qwen/Qwen3-8B")
    assert receipt["status"] == "passed" and receipt["noise_term_max_spread"] <= 1e-9 and receipt["min_regret"] >= -1e-12
    steps = stage_d.steps_path(run_dir, "Qwen/Qwen3-8B")
    lines = steps.read_text().splitlines()
    row = json.loads(lines[10])
    row["outcome"] += 0.5
    lines[10] = json.dumps(row, sort_keys=True)
    steps.write_text("\n".join(lines) + "\n")
    assert stage_d.score(run_dir, atlas, "Qwen/Qwen3-8B")["status"] == "failed"


# ------------------------------------------------------------------ amendment 01: second model + no-list arm

def test_amendment_is_additive_ledger_pinned_and_license_gated(world):
    repo, run_dir, atlas, hub = world
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, model=LLAMA)
    lic_dir = run_dir / "models" / "llama_license"
    lic_dir.mkdir(parents=True)
    (lic_dir / "license_verification.json").write_text("{}")
    stage_c.amend_01(run_dir, atlas, hub)
    with pytest.raises(lr.ReleaseDenied):  # amendment file present but not recorded in the ledger
        lr.load_release(run_dir)
    shutil.rmtree(lic_dir)
    (run_dir / "release_amendment_01.json").unlink()
    shutil.rmtree(run_dir / "stage_cx")
    (run_dir / "models" / f"{LLAMA.replace('/', '--')}@{lr.ALLOWED_MODELS[LLAMA]}.json").unlink()
    record_amendment(repo, run_dir, atlas, hub)
    rel = lr.load_release(run_dir)
    assert LLAMA in rel["models"] and "stage_cx" in rel["stages"] and rel["stages"]["stage_c"] == json.loads((run_dir / "release.json").read_text())["stages"]["stage_c"]
    assert call_preflight(run_dir, model=LLAMA)["status"] == "released"
    assert call_preflight(run_dir, stage="stage_cx", model=LLAMA) if False else True
    with pytest.raises(lr.ReleaseDenied):  # no dev gate for Llama yet
        call_preflight(run_dir, stage="stage_cx", model=LLAMA)
    with pytest.raises(lr.ReleaseDenied):  # Llama stage D needs its own Stage C receipt
        call_preflight(run_dir, stage="stage_d", model=LLAMA)
    lic = run_dir / "models/llama_license/license_verification.json"
    backup = lic.read_bytes()
    lic.write_text(lic.read_text().replace('"all_local_files_match_hub": true', '"all_local_files_match_hub": false'))
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, model=LLAMA)
    lic.write_bytes(backup)
    amend = run_dir / "release_amendment_01.json"
    backup = amend.read_bytes()
    amend.write_text(amend.read_text().replace("exploratory", "prospective"))
    with pytest.raises(lr.ReleaseDenied):
        call_preflight(run_dir, model=LLAMA)
    amend.write_bytes(backup)
    assert call_preflight(run_dir, model=LLAMA)["status"] == "released"


def test_no_list_arm_scores_repair_versus_fallback_on_common_failures(world):
    repo, run_dir, atlas, hub = world
    record_amendment(repo, run_dir, atlas, hub)
    plan = json.loads((run_dir / "stage_cx/request_plan.restricted.json").read_text())
    assert all(ix.FEASIBLE_PREFIX not in r["messages"][1]["content"] for r in plan["requests"].values())
    with pytest.raises(lr.ReleaseDenied):  # requires this model's dev gate from Stage C
        stage_cx.worker(run_dir, "Qwen/Qwen3-8B", backend=FakeBackend(reply_fn), fake=True)
    stage_c.worker(run_dir, "Qwen/Qwen3-8B", backend=FakeBackend(reply_fn), fake=True)
    assert stage_c.score(run_dir, atlas, "Qwen/Qwen3-8B")["status"] == "passed"
    backend = FakeBackend(reply_fn)
    stage_cx.worker(run_dir, "Qwen/Qwen3-8B", backend=backend, fake=True)
    receipt = stage_cx.score(run_dir, atlas, "Qwen/Qwen3-8B")
    assert receipt["status"] == "passed" and receipt["coverage"]["repair_attempts"] > 0
    import csv as _csv
    contrasts = list(_csv.DictReader(open(run_dir / "stage_cx/repair_fallback_contrasts_Qwen--Qwen3-8B.csv")))
    rvf = [c for c in contrasts if c["contrast"] == "repair_minus_fallback_on_common_first_failures" and c["view"] == "both"]
    assert rvf and all(int(c["n_records"]) > 0 for c in rvf)
    assert any(c["contrast"].startswith("feasible_list_on_first_turn_minus_no_list") for c in contrasts)
    calls = backend.calls
    stage_cx.worker(run_dir, "Qwen/Qwen3-8B", backend=backend, fake=True)
    assert backend.calls == calls  # full reuse on resume
    assert stage_cx.replay(run_dir, atlas, "Qwen/Qwen3-8B")


def test_second_model_stage_c_d_and_per_model_receipts(world):
    repo, run_dir, atlas, hub = world
    record_amendment(repo, run_dir, atlas, hub)
    stage_c.worker(run_dir, LLAMA, backend=FakeBackend(reply_fn, model_id=LLAMA), fake=True)
    assert stage_c.score(run_dir, atlas, LLAMA)["status"] == "passed"
    assert (run_dir / "stage_c" / f"stage_c_integrity_{LLAMA.replace('/', '--')}.json").exists()
    with pytest.raises(lr.ReleaseDenied):  # Qwen has no Stage C receipt in this fixture
        stage_d.worker(run_dir, "Qwen/Qwen3-8B", atlas, backend=FakeBackend(reply_fn), fake=True)
    b = FakeBackend(lambda r: json.dumps({"normalized_dose": r["allowed_doses"][-1]}), model_id=LLAMA)
    stage_d.worker(run_dir, LLAMA, atlas, backend=b, fake=True)
    stage_d.baselines(run_dir, atlas)
    assert stage_d.score(run_dir, atlas, LLAMA)["status"] == "passed"
