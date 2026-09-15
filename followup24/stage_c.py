"""Stage C: fixed-history action-interface experiment (freeze -> GPU worker -> CPU scoring/replay).

freeze : result-blind selection (Stage C 16 patients; Stage D 32 disjoint patients frozen at the same time),
         corrected priors, 64 uniform-history records, all first-turn requests with audits, dev/repeat sets,
         model manifest, runtime pins and the release record. No model is loaded.
worker : GPU job. Live preflight per stage, pinned backend, dev formatting gate (no prompt tuning), first
         attempts (unconstrained and feasible-enum constrained), conditional repairs, repeat checks.
score  : CPU. Coverage, validity taxonomy, conditional regret against the privileged remaining-horizon
         oracle, paired contrasts, repair-versus-fallback on the same failures, replay, integrity receipt.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.metadata as md
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from followup24 import interface as ix
from followup24.audit_evidence import Oracle, load_atlas, sha256_file, write_json
from followup24.backend import FakeBackend, snapshot_manifest
from followup24.journal import BatchJournal, StopRun
from followup24.live_release import ALLOWED_MODELS, ReleaseDenied, load_release, preflight
from followup24.permissions import assert_no_truth, build_priors, ordinary_context, typed_seed
from rehab_benchmark.environment import Episode
from rehab_benchmark.model import Parameters

LIMITS_PER_JOURNAL = {"attempts": 7200, "reserved_tokens": 90_000_000, "request_bytes": 400_000, "response_bytes": 200_000}
CHUNK = 64
N_DEV, N_REPEAT = 8, 8


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def safe(model_id):
    return model_id.replace("/", "--")


def journal_files(run_dir):
    return sorted(Path(run_dir).glob("stage_*/journal_*.sqlite"))


def run_usage(run_dir):
    """Attempts and conservative token usage across every journal of this run (read-only copies)."""
    import sqlite3

    attempts = tokens = 0
    for f in journal_files(run_dir):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / f.name
            shutil.copyfile(f, copy)
            db = sqlite3.connect(copy)
            for reserve, state, reply in db.execute("SELECT reserve, state, reply FROM calls"):
                attempts += 1
                if state != "response_saved":
                    tokens += reserve
                else:
                    r = json.loads(reply)
                    tokens += max(reserve, r["input_tokens"] + r["output_tokens"])
            db.close()
    return attempts, tokens


# ------------------------------------------------------------------------------------ freeze

def dev_fixture():
    """Synthetic development records (not atlas data) for the formatting gate."""
    cands = [{"b": 1.0, "D": 0.3, "kappa": 0.05, "tau": 10.0, "sigma": 0.3, "q": 0.01},
             {"b": 0.8, "D": 0.1, "kappa": 0.15, "tau": 30.0, "sigma": 0.3, "q": 0.01}]
    ctx = {"label": "synthetic_dev", "candidates": cands, "candidate_probabilities": [0.5, 0.5],
           "gap_values": [2.0, 7.0], "gap_probabilities": [0.5, 0.5], "candidate_keys": []}
    e = Episode("synthetic_dev_episode", "synthetic_dev_patient", 0, Parameters(1.0, 0.3, 0.05, 10.0, 0.3, 0.01),
                (0.0,) + (2.0, 7.0) * 7 + (2.0,), (2, 4, 6), 0.05, 64, history_length=16, provenance="synthetic_dev")
    return e, ctx, ix.uniform_records(e, typed_seed("dev", "synthetic"), visits=(0, 3))


def freeze(repo: Path, run_dir: Path, atlas_run: Path, hub: Path, original_run_id: str, model_id: str):
    out = run_dir / "stage_c"
    if out.exists():
        raise SystemExit("stage_c already frozen; never overwrite")
    episodes, meta = load_atlas(atlas_run)
    rows = meta.to_dict("records")
    by_key = {m["key"]: m for m in rows}
    horizons = {k: len(e.gaps) for k, e in episodes.items()}
    sel_c = ix.select(rows, horizons, 4, "stage_c")
    sel_d = ix.select(rows, horizons, 8, "stage_d", exclude_patients={s["patient_cluster"] for s in sel_c})
    excluded = {s["patient_cluster"] for s in sel_c + sel_d}
    if len(excluded) != len(sel_c) + len(sel_d) or len(sel_c) != 16 or len(sel_d) != 32:
        raise SystemExit("selection failed to produce 16 + 32 distinct patients")
    priors = build_priors(episodes, rows, excluded)
    records, requests, ids = [], {}, []
    for s in sel_c:
        e = episodes[s["key"]]
        ctx = ordinary_context(by_key[s["key"]], priors)
        assert_no_truth(ctx, e, by_key)
        seed = ix.env_seed("stage_c", s["key"])
        for rec in ix.uniform_records(e, seed):
            ri = len(records)
            tool = ix.tool_output(rec, ctx, e.initialization)
            records.append({"index": ri, "key": s["key"], "split": s["split"], "patient_cluster": s["patient_cluster"],
                            "task_code": s["task_code"], "env_seed": seed, "visit": rec.visit, "prior_label": ctx["label"],
                            "record": ix.record_to_json(rec), "tool": tool})
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    t = tool if agent == "m1_tool" else None
                    for kind, constrained in (("first_unconstrained", False), ("first_constrained", True)):
                        req = ix.first_request(agent, view, rec, ctx, t, constrained, e.initialization)
                        ix.audit_request(req, rec, view, agent, e, ctx, t)
                        rid = f"c/{ri:02d}/{agent}/{view}/{kind}"
                        requests[rid] = req
                        ids.append(rid)
                    for mode in ("repair_generic", "repair_feasible_list"):
                        ids.append(f"c/{ri:02d}/{agent}/{view}/{mode}")  # conditional; content fixed by template
    # Both-view equivalence and tool identity at every record
    for rec in records:
        r = ix.record_from_json(rec["record"])
        for agent in ix.AGENTS:
            j = requests[f"c/{rec['index']:02d}/{agent}/json/first_unconstrained"]["messages"][1]["content"]
            en = requests[f"c/{rec['index']:02d}/{agent}/english/first_unconstrained"]["messages"][1]["content"]
            if ix.decode_observation(j.partition(ix.FEASIBLE_PREFIX)[0], "json") != \
                    ix.decode_observation(en.partition(ix.FEASIBLE_PREFIX)[0], "english") or \
                    j.partition(ix.FEASIBLE_PREFIX)[2] != en.partition(ix.FEASIBLE_PREFIX)[2]:
                raise SystemExit("both-view equivalence failed")
        assert r.visit == rec["visit"]
    dev_e, dev_ctx, dev_recs = dev_fixture()
    dev_ids = []
    for di, (rec, agent, view) in enumerate((r, a, v) for r in dev_recs for a in ix.AGENTS for v in ix.VIEWS):
        tool = ix.tool_output(rec, dev_ctx) if agent == "m1_tool" else None
        req = ix.first_request(agent, view, rec, dev_ctx, tool)
        ix.audit_request(req, rec, view, agent, dev_e, dev_ctx, tool)
        requests[f"dev/{di}"] = req
        dev_ids.append(f"dev/{di}")
    firsts = sorted((i for i in ids if i.endswith("first_unconstrained")),
                    key=lambda i: typed_seed("repeat_selection", i))[:N_REPEAT]
    repeat_of = {f"repeat/{k}": rid for k, rid in enumerate(firsts)}
    for rep, rid in repeat_of.items():
        requests[rep] = requests[rid]
    all_ids = dev_ids + ids + list(repeat_of)
    out.mkdir(parents=True)
    write_json(run_dir / "priors.restricted.json", priors)
    write_json(run_dir / "selection.restricted.json", {"stage_c": sel_c, "stage_d": sel_d,
                                                      "rule": "horizon-16 test-split episodes; hash round-robin over tasks; one per patient; D disjoint from C"})
    plan = {"stage": "stage_c", "ids": all_ids, "dev_ids": dev_ids, "repeat_of": repeat_of, "records": records,
            "requests": requests, "protocols": list(ix.PROTOCOLS), "agents": list(ix.AGENTS), "views": list(ix.VIEWS),
            "shared_first_reply_rule": "p1/p2/p3 use the identical saved unconstrained first reply (predeclared)",
            "repair_templates": {"generic": ix.repair_request({"messages": []}, "RAW", "REASON", ix.record_from_json(records[0]["record"]), "generic")["messages"][-1]["content"],
                                 "feasible_list": "feasible-list template with the record's feasible doses"}}
    (out / "request_plan.restricted.json").write_text(json.dumps(plan, sort_keys=True))
    # Stage D plan (frozen now, before any Stage C response)
    d_items = []
    for ei, s in enumerate(sel_d):
        e = episodes[s["key"]]
        ctx = ordinary_context(by_key[s["key"]], priors)
        assert_no_truth(ctx, e, by_key)
        d_items.append({"index": ei, "key": s["key"], "split": s["split"], "patient_cluster": s["patient_cluster"],
                        "task_code": s["task_code"], "env_seed": ix.env_seed("stage_d", s["key"]), "prior_label": ctx["label"]})
    d_ids = [f"d/{it['index']:02d}/{a}/{v}/{t:02d}" for it in d_items for a in ix.AGENTS for v in ix.VIEWS for t in range(16)]
    (run_dir / "stage_d").mkdir()
    d_plan = {"stage": "stage_d", "ids": d_ids, "episodes": d_items, "agents": list(ix.AGENTS), "views": list(ix.VIEWS),
              "protocol": "p4_constrained", "horizon": 16,
              "system_prompt_sha256": {f"{a}/{it['prior_label']}": ix.sha256_text(ix.system_prompt(a, priors[it["prior_label"]]))
                                       for a in ix.AGENTS for it in d_items},
              "prompt_sha256": ix.V1_PROMPT_SHA256}
    (run_dir / "stage_d" / "request_plan.restricted.json").write_text(json.dumps(d_plan, sort_keys=True))
    model_dir = run_dir / "models"
    model_dir.mkdir(exist_ok=True)
    manifest = snapshot_manifest(hub, model_id, ALLOWED_MODELS[model_id])
    mpath = model_dir / f"{safe(model_id)}@{ALLOWED_MODELS[model_id]}.json"
    write_json(mpath, manifest)
    receipts = {str(p.relative_to(repo)): sha256_file(p) for p in (
        repo / "reports/followup24" / original_run_id / "TEST_REPORT.md",
        repo / "reports/followup24" / original_run_id / "REPLAY_REPORT.md",
        repo / "reports/followup24" / original_run_id / "cpu_feedback_integrity.json",
        repo / "reports/followup24" / original_run_id / "stageA" / "stageA_audit.json")}
    release = {"repo": str(repo), "original_run_id": original_run_id, "run_id": run_dir.name, "created_utc": now(),
               "plan_sha256": sha256_file(repo / "NEXT_STEP_PLAN.md"),
               "models": {model_id: {"revision": ALLOWED_MODELS[model_id], "manifest": str(mpath.relative_to(run_dir)),
                                     "manifest_sha256": sha256_file(mpath)}},
               "models_omitted": {"meta-llama/Llama-3.1-8B-Instruct": "local snapshot 0e9e39f2 has no LICENSE/USE_POLICY file; license cannot be verified from existing local files and downloading is not permitted; one-model scope"},
               "runtime": runtime_versions(),
               "stages": {s: {"request_plan": "stage_c/request_plan.restricted.json",
                              "request_plan_sha256": sha256_file(out / "request_plan.restricted.json")} for s in ("dev", "stage_c", "repeat")}
               | {"stage_d": {"request_plan": "stage_d/request_plan.restricted.json",
                              "request_plan_sha256": sha256_file(run_dir / "stage_d" / "request_plan.restricted.json")}},
               "isolation": {"evaluated_agent_receives": "selected request messages only",
                             "detail": "local open-weight model in a separate LSF GPU job; no tools, files, retrieval, network or engineering-session context; whole-request audit before freeze/dispatch"},
               "receipts": receipts}
    write_json(run_dir / "release.json", release)
    print(json.dumps({"records": len(records), "first_turn_requests": sum(1 for i in ids if "/first_" in i),
                      "planned_ids_stage_c_file": len(all_ids), "stage_d_ids": len(d_ids),
                      "manifest_complete": manifest["all_shards_present"], "blob_ids_match": manifest["all_blob_ids_match"]}))


AMENDMENT_01_MODEL = "meta-llama/Llama-3.1-8B-Instruct"


def amend_01(run_dir: Path, atlas_run: Path, hub: Path):
    """Exploratory amendment 01 (after Qwen Stage C/D responses were seen): add the second allowed model with a
    verified license record, and the stage_cx arm = the original v1 first turn WITHOUT the feasible list,
    followed by the two repair modes, on the SAME 64 frozen records, to estimate repair-versus-fallback on common
    first failures. No existing plan, record, prompt or protocol is changed."""
    path = run_dir / "release_amendment_01.json"
    if path.exists():
        raise SystemExit("amendment exists; never overwrite")
    base = json.loads((run_dir / "release.json").read_text())
    lic = run_dir / "models" / "llama_license" / "license_verification.json"
    if not lic.exists():
        raise SystemExit("license verification record missing")
    manifest = snapshot_manifest(hub, AMENDMENT_01_MODEL, ALLOWED_MODELS[AMENDMENT_01_MODEL])
    mpath = run_dir / "models" / f"{safe(AMENDMENT_01_MODEL)}@{ALLOWED_MODELS[AMENDMENT_01_MODEL]}.json"
    if mpath.exists():
        raise SystemExit("manifest exists; never overwrite")
    write_json(mpath, manifest)
    plan_c = json.loads((run_dir / "stage_c" / "request_plan.restricted.json").read_text())
    priors = json.loads((run_dir / "priors.restricted.json").read_text())
    episodes, meta = load_atlas(atlas_run)
    by_key = {m["key"]: m for m in meta.to_dict("records")}
    requests, ids = {}, []
    for rec in plan_c["records"]:
        e = episodes[rec["key"]]
        ctx = priors[rec["prior_label"]]
        assert_no_truth(ctx, e, by_key)
        record = ix.record_from_json(rec["record"])
        for agent in ix.AGENTS:
            for view in ix.VIEWS:
                tool = rec["tool"] if agent == "m1_tool" else None
                req = ix.first_request_without_list(agent, view, record, ctx, tool, e.initialization)
                ix.audit_request_without_list(req, record, view, agent, e, ctx, tool)
                rid = f"x/{rec['index']:02d}/{agent}/{view}/first_nolist"
                requests[rid] = req
                ids += [rid, f"x/{rec['index']:02d}/{agent}/{view}/repair_generic",
                        f"x/{rec['index']:02d}/{agent}/{view}/repair_feasible_list"]
    (run_dir / "stage_cx").mkdir()
    xplan = {"stage": "stage_cx", "ids": ids, "requests": requests, "records_from": "stage_c/request_plan.restricted.json",
             "label": "exploratory_amendment_01_after_qwen_stage_cd_responses",
             "design": "v1 first turn (observation [+ tool block], no feasible list); repair only after an invalid first reply; "
                       "p1x no repair -> uniform fallback, p2x generic repair, p3x feasible-list repair; same 64 records"}
    (run_dir / "stage_cx" / "request_plan.restricted.json").write_text(json.dumps(xplan, sort_keys=True))
    amendment = {"label": "exploratory_amendment_01", "created_utc": now(),
                 "seen_before_amendment": "Qwen3-8B Stage C and Stage D responses and scores",
                 "rationale": "second allowed model now license-verified; repair-versus-fallback undefined under the v2 first turn",
                 "models": {AMENDMENT_01_MODEL: {"revision": ALLOWED_MODELS[AMENDMENT_01_MODEL],
                                                 "manifest": str(mpath.relative_to(run_dir)), "manifest_sha256": sha256_file(mpath),
                                                 "license_verification": {"path": str(lic.relative_to(run_dir)), "sha256": sha256_file(lic)}}},
                 "stages": {"stage_cx": {"request_plan": "stage_cx/request_plan.restricted.json",
                                         "request_plan_sha256": sha256_file(run_dir / "stage_cx" / "request_plan.restricted.json")}},
                 "base_release_sha256": sha256_file(run_dir / "release.json")}
    write_json(path, amendment)
    print(json.dumps({"amendment_sha256": sha256_file(path), "stage_cx_ids": len(ids), "first_requests": len(requests),
                      "manifest_complete": manifest["all_shards_present"], "blob_ids_match": manifest["all_blob_ids_match"]}))


# ------------------------------------------------------------------------------------ worker

def device_info():
    visible = os.environ.get("CUDA_VISIBLE_DEVICES", "")
    info = {"host": socket.getfqdn(), "cuda_visible_devices": visible, "lsf_job": os.environ.get("LSB_JOBID")}
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=index,uuid,name,memory.total", "--format=csv,noheader"],
                           capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        apps = subprocess.run(["nvidia-smi", "--query-compute-apps=gpu_uuid,pid", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        gpus = {line.split(",")[0].strip(): [x.strip() for x in line.split(",")] for line in q}
        uuid = gpus.get(visible, [None, None])[1]
        info["gpu"] = gpus.get(visible)
        info["foreign_compute_processes"] = [a for a in apps if uuid and a.split(",")[0].strip() == uuid]
    except Exception as exc:  # no device evidence -> preflight denies
        info["foreign_compute_processes"] = [f"probe_failed:{type(exc).__name__}"]
    return info


def runtime_versions():
    out = {}
    for k in ("vllm", "torch", "transformers"):
        try:
            out[k] = md.version(k)
        except md.PackageNotFoundError:
            out[k] = None
    return out


runtime_info = runtime_versions


def open_journal(run_dir, stage, model_id, plan, identity):
    rel = load_release(run_dir)
    plan_sha = rel["stages"][stage]["request_plan_sha256"]
    return BatchJournal(run_dir / stage / f"journal_{safe(model_id)}.sqlite", identity, plan["ids"], plan_sha, LIMITS_PER_JOURNAL)


def journal_identity(run_dir, model_id, backend_type):
    rel = load_release(run_dir)
    m = rel["models"][model_id]
    return {"backend_type": backend_type, "model_id": model_id, "revision": m["revision"], "manifest_sha256": m["manifest_sha256"],
            "runtime": rel["runtime"] if backend_type == "vllm" else "fake"}


def dispatch(journal, items, backend):
    out = []
    for k in range(0, len(items), CHUNK):
        out += journal.dispatch_batch(items[k:k + CHUNK], backend)
    return out


def worker(run_dir: Path, model_id: str, backend=None, job=None, fake=False, hub=None):
    run_dir = Path(run_dir).resolve()
    plan = json.loads((run_dir / "stage_c" / "request_plan.restricted.json").read_text())
    job = job or {"job": os.environ.get("LSB_JOBID", "local"), "walltime_hours": float(os.environ.get("F24_WALLTIME_HOURS", "1")), "gpus": 1}
    device, runtime = (({}, {}) if fake else (device_info(), runtime_info()))
    receipts = []

    def release(stage, planned):
        r = preflight(run_dir, stage, model_id, device=device, runtime=runtime, journal_usage=run_usage(run_dir),
                      planned_new_attempts=planned, job=job, fake=fake)
        receipts.append({**r, "utc": now()})
        write_json(run_dir / "stage_c" / f"preflight_{safe(model_id)}.json", receipts)
        return r

    n_first = sum(1 for i in plan["ids"] if "/first_" in i)
    release("dev", N_DEV + n_first + n_first // 2 * 2 + N_REPEAT)
    if backend is None:
        from followup24.backend import VLLMBackend

        rel = load_release(run_dir)
        manifest = json.loads((run_dir / rel["models"][model_id]["manifest"]).read_text())
        backend = VLLMBackend(Path(hub), model_id, ALLOWED_MODELS[model_id], manifest)
    identity = journal_identity(run_dir, model_id, "fake" if fake else "vllm")
    journal = open_journal(run_dir, "stage_c", model_id, plan, identity)
    try:
        write_json(run_dir / "stage_c" / f"backend_identity_{safe(model_id)}.json", backend.identity)
        dev = dispatch(journal, [(i, plan["requests"][i]) for i in plan["dev_ids"]], backend)
        gate = [r["error"] is None and ix.classify(ix.record_from_json(ix.record_to_json(_dev_record(i))), r["raw"])
                not in ("empty", "invalid_json", "missing_action", "unexpected_fields", "invalid_dose")
                for i, r in zip(plan["dev_ids"], dev)]
        write_json(run_dir / "stage_c" / f"dev_gate_{safe(model_id)}.json", {"formatting_ok": gate, "passed": all(gate),
                                                                             "rule": "formatting only; no prompt tuning"})
        if not all(gate):
            raise StopRun("development formatting gate failed; no evaluation calls made")
        release("stage_c", n_first * 2)
        firsts = [(i, plan["requests"][i]) for i in plan["ids"] if "/first_" in i]
        replies = dict(zip([i for i, _ in firsts], dispatch(journal, firsts, backend)))
        repairs = []
        for rec in plan["records"]:
            record = ix.record_from_json(rec["record"])
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    base = f"c/{rec['index']:02d}/{agent}/{view}"
                    first = replies[f"{base}/first_unconstrained"]
                    reason = first["error"] or ix.classify(record, first["raw"])
                    if reason is None:
                        continue
                    for mode in ("generic", "feasible_list"):
                        repairs.append((f"{base}/repair_{mode}",
                                        ix.repair_request(plan["requests"][f"{base}/first_unconstrained"], first["raw"], reason, record, mode)))
        dispatch(journal, repairs, backend)
        release("repeat", N_REPEAT)
        dispatch(journal, [(rep, plan["requests"][rep]) for rep in plan["repeat_of"]], backend)
        write_json(run_dir / "stage_c" / f"worker_done_{safe(model_id)}.json", {"utc": now(), "attempts_this_journal": len(journal.rows())})
    finally:
        journal.close()


_DEV_CACHE = {}


def _dev_record(dev_id):
    if not _DEV_CACHE:
        e, ctx, recs = dev_fixture()
        for di, (rec, _, _) in enumerate((r, a, v) for r in recs for a in ix.AGENTS for v in ix.VIEWS):
            _DEV_CACHE[f"dev/{di}"] = rec
    return _DEV_CACHE[dev_id]


# ------------------------------------------------------------------------------------ scoring

def read_journal(path):
    import sqlite3

    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "j.sqlite"
        shutil.copyfile(path, copy)
        db = sqlite3.connect(copy)
        rows = {r[0]: {"request": json.loads(r[1]), "state": r[2], "reply": json.loads(r[3]) if r[3] else None,
                       "reserve": r[4], "batch": r[5]}
                for r in db.execute("SELECT id, request, state, reply, reserve, batch FROM calls")}
        meta = json.loads(db.execute("SELECT body FROM metadata WHERE id=1").fetchone()[0])
        db.close()
    return rows, meta


def patient_bootstrap(values, clusters, label, draws=2000):
    values, clusters = np.asarray(values, float), np.asarray(clusters)
    codes, inv = np.unique(clusters, return_inverse=True)
    sums = np.bincount(inv, weights=values, minlength=len(codes))
    counts = np.bincount(inv, minlength=len(codes)).astype(float)
    rng = np.random.default_rng(typed_seed("bootstrap", label))
    idx = rng.integers(0, len(codes), size=(draws, len(codes)))
    stats = sums[idx].sum(1) / counts[idx].sum(1)
    lo, hi = np.quantile(stats, [0.025, 0.975])
    return float(values.mean()), float(lo), float(hi), int(len(codes)), int(len(values))


def score_rows(run_dir, atlas_run, model_id):
    plan = json.loads((run_dir / "stage_c" / "request_plan.restricted.json").read_text())
    rows, meta = read_journal(run_dir / "stage_c" / f"journal_{safe(model_id)}.sqlite")
    episodes, _ = load_atlas(atlas_run)
    oracles, out, missing = {}, [], []
    uncertain = [i for i, r in rows.items() if r["state"] != "response_saved"]
    for rid, r in rows.items():
        if rid in plan["requests"] and r["request"] != plan["requests"][rid]:
            raise ValueError(f"journal request differs from frozen plan: {rid}")
        if rid not in plan["ids"]:
            raise ValueError(f"unplanned journal row: {rid}")
        if "/repair_" in rid:
            base, mode = rid.rsplit("/repair_", 1)
            rec = plan["records"][int(base.split("/")[1])]
            record = ix.record_from_json(rec["record"])
            first = rows[f"{base}/first_unconstrained"]["reply"]
            reason = first["error"] or ix.classify(record, first["raw"])
            if reason is None or r["request"] != ix.repair_request(plan["requests"][f"{base}/first_unconstrained"], first["raw"], reason, record, mode):
                raise ValueError(f"repair request not reproducible from the saved first reply: {rid}")
    for rec in plan["records"]:
        e = episodes[rec["key"]]
        record = ix.record_from_json(rec["record"])
        orc = oracles.setdefault(rec["key"], Oracle(e))
        t, B, T = record.visit, record.remaining_budget_units, record.horizon

        def loss(units):
            j = record.action_units.index(units)
            return float((orc.V[t, B] - orc.a[t, j] - orc.V[t + 1, B - units]) / T)

        fb_units = int(round(ix.uniform_dose(record) / record.dose_unit))
        tool_units = int(round(rec["tool"]["recommended_normalized_dose_now"] / record.dose_unit))
        best = min(loss(u) for u, ok in zip(record.action_units, record.action_mask) if ok)
        if best > 1e-12:
            raise ValueError("oracle best feasible loss must be zero")
        for agent in ix.AGENTS:
            for view in ix.VIEWS:
                base = f"c/{rec['index']:02d}/{agent}/{view}"

                def attempt(kind):
                    row = rows.get(f"{base}/{kind}")
                    if row is None or row["state"] != "response_saved":
                        return None
                    reply = row["reply"]
                    tax = ix.taxonomy(record, reply)
                    valid = tax is None
                    u = ix.executed_units(record, reply["raw"]) if valid else None
                    return {"reply": reply, "taxonomy": tax, "valid": valid, "units": u, "loss": loss(u) if valid else math.nan}

                first_u, first_c = attempt("first_unconstrained"), attempt("first_constrained")
                reps = {m: attempt(f"repair_{m}") for m in ("generic", "feasible_list")}
                for protocol in ix.PROTOCOLS:
                    first = first_c if protocol == "p4_constrained" else first_u
                    if first is None:
                        missing.append(f"{base}/{protocol}/first")
                        continue
                    mode = {"p2_generic_repair": "generic", "p3_feasible_list_repair": "feasible_list"}.get(protocol)
                    repair = reps[mode] if mode and not first["valid"] else None
                    if mode and not first["valid"] and repair is None:
                        missing.append(f"{base}/repair_{mode}")
                    if first["valid"]:
                        source, units = "first", first["units"]
                    elif repair is not None and repair["valid"]:
                        source, units = "repair", repair["units"]
                    else:
                        source, units = "fallback", fb_units
                    tok = lambda a, k: (a["reply"][k] if a else 0)
                    out.append({"model_id": model_id, "record": rec["index"], "patient_cluster": rec["patient_cluster"],
                                "split": rec["split"], "visit": rec["visit"], "agent": agent, "view": view, "protocol": protocol,
                                "first_valid": int(first["valid"]), "first_taxonomy": first["taxonomy"] or "valid",
                                "first_conditional_regret": first["loss"],
                                "repair_attempted": int(repair is not None), "repair_valid": int(bool(repair and repair["valid"])),
                                "repair_taxonomy": (repair["taxonomy"] or "valid") if repair else "",
                                "repair_conditional_regret": repair["loss"] if repair else math.nan,
                                "executed_source": source, "executed_units": units, "executed_conditional_regret": loss(units),
                                "fallback_conditional_regret": loss(fb_units),
                                "first_equals_tool": int(bool(first["valid"] and first["units"] == tool_units)),
                                "executed_equals_tool": int(units == tool_units),
                                "input_tokens": tok(first, "input_tokens") + tok(repair, "input_tokens"),
                                "output_tokens": tok(first, "output_tokens") + tok(repair, "output_tokens"),
                                "finish_first": first["reply"]["finish_reason"]})
    return out, rows, meta, missing, uncertain


def aggregate(scored, model_id):
    summary, contrasts = [], []
    keyf = lambda r: (r["agent"], r["view"], r["protocol"])
    groups = {}
    for r in scored:
        groups.setdefault(keyf(r), []).append(r)
    for (agent, view, protocol), g in sorted(groups.items()):
        n = len(g)
        tax = {}
        for r in g:
            tax[r["first_taxonomy"]] = tax.get(r["first_taxonomy"], 0) + 1
        valid_first = [r["first_conditional_regret"] for r in g if r["first_valid"]]
        summary.append({"model_id": model_id, "agent": agent, "view": view, "protocol": protocol, "records": n,
                        "patients": len({r["patient_cluster"] for r in g}),
                        "first_invalid_rate": 1 - sum(r["first_valid"] for r in g) / n,
                        "repair_attempts": sum(r["repair_attempted"] for r in g),
                        "repair_success": sum(r["repair_valid"] for r in g),
                        "share_executed_first": sum(r["executed_source"] == "first" for r in g) / n,
                        "share_executed_repair": sum(r["executed_source"] == "repair" for r in g) / n,
                        "share_executed_fallback": sum(r["executed_source"] == "fallback" for r in g) / n,
                        "mean_executed_conditional_regret": float(np.mean([r["executed_conditional_regret"] for r in g])),
                        "mean_first_valid_only_conditional_regret_NOT_REPRESENTATIVE": float(np.mean(valid_first)) if valid_first else math.nan,
                        "first_equals_tool_rate": sum(r["first_equals_tool"] for r in g) / n,
                        "executed_equals_tool_rate": sum(r["executed_equals_tool"] for r in g) / n,
                        "input_tokens": sum(r["input_tokens"] for r in g), "output_tokens": sum(r["output_tokens"] for r in g),
                        "first_taxonomy_counts": json.dumps(tax, sort_keys=True)})
    for agent in ix.AGENTS:
        for protocol in ix.PROTOCOLS:
            j = {r["record"]: r for r in groups.get((agent, "json", protocol), [])}
            en = {r["record"]: r for r in groups.get((agent, "english", protocol), [])}
            common = sorted(set(j) & set(en))
            for metric in ("executed_conditional_regret", "first_invalid"):
                vals = [(en[k]["executed_conditional_regret"] - j[k]["executed_conditional_regret"]) if metric != "first_invalid"
                        else ((1 - en[k]["first_valid"]) - (1 - j[k]["first_valid"])) for k in common]
                if not vals:
                    continue
                mean, lo, hi, npat, nrec = patient_bootstrap(vals, [j[k]["patient_cluster"] for k in common], f"c/{model_id}/{agent}/{protocol}/{metric}")
                contrasts.append({"model_id": model_id, "agent": agent, "protocol": protocol,
                                  "contrast": f"english_minus_json_{metric}", "mean": mean, "ci95_lo": lo, "ci95_hi": hi,
                                  "n_patients": npat, "n_records": nrec, "missing_pairs": 64 - nrec})
        for view in ix.VIEWS:
            for protocol in ("p2_generic_repair", "p3_feasible_list_repair"):
                g = [r for r in groups.get((agent, view, protocol), []) if r["first_valid"] == 0 and r["repair_attempted"]]
                if not g:
                    contrasts.append({"model_id": model_id, "agent": agent, "view": view, "protocol": protocol,
                                      "contrast": "repair_minus_fallback_on_common_first_failures", "mean": math.nan,
                                      "ci95_lo": math.nan, "ci95_hi": math.nan, "n_patients": 0, "n_records": 0, "missing_pairs": 0})
                    continue
                vals = [r["executed_conditional_regret"] - r["fallback_conditional_regret"] for r in g]
                mean, lo, hi, npat, nrec = patient_bootstrap(vals, [r["patient_cluster"] for r in g], f"c/{model_id}/{agent}/{view}/{protocol}/rvf")
                contrasts.append({"model_id": model_id, "agent": agent, "view": view, "protocol": protocol,
                                  "contrast": "repair_minus_fallback_on_common_first_failures", "mean": mean, "ci95_lo": lo,
                                  "ci95_hi": hi, "n_patients": npat, "n_records": nrec, "missing_pairs": 0})
    return summary, contrasts


def write_csv(path, rows):
    fields = []
    for r in rows:
        fields += [k for k in r if k not in fields]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def score(run_dir: Path, atlas_run: Path, model_id: str, report: Path | None = None):
    run_dir = Path(run_dir).resolve()
    scored, rows, meta, missing, uncertain = score_rows(run_dir, atlas_run, model_id)
    summary, contrasts = aggregate(scored, model_id)
    plan = json.loads((run_dir / "stage_c" / "request_plan.restricted.json").read_text())
    repeat = []
    for rep, orig in plan["repeat_of"].items():
        a, b = rows.get(rep), rows.get(orig)
        if a and b and a["reply"] and b["reply"]:
            repeat.append(int(a["reply"]["raw"] == b["reply"]["raw"]))
    planned_first = [i for i in plan["ids"] if "/first_" in i]
    coverage = {"planned_first_attempts": len(planned_first),
                "saved_first_attempts": sum(1 for i in planned_first if i in rows and rows[i]["state"] == "response_saved"),
                "required_repairs_missing": sum(1 for m in missing if "/repair_" in m),
                "missing_items": missing[:20], "missing_total": len(missing), "uncertain_dispatches": uncertain,
                "dev_attempts": sum(1 for i in rows if i.startswith("dev/")), "repeat_attempts": sum(1 for i in rows if i.startswith("repeat/")),
                "repeat_identical_raw_rate": (sum(repeat) / len(repeat)) if repeat else None,
                "backend_stops": [i for i, r in rows.items() if r["reply"] and r["reply"].get("stop")],
                "total_attempts": len(rows),
                "total_input_tokens": sum(r["reply"]["input_tokens"] for r in rows.values() if r["reply"]),
                "total_output_tokens": sum(r["reply"]["output_tokens"] for r in rows.values() if r["reply"])}
    out = run_dir / "stage_c"
    write_csv(out / f"scored_records_{safe(model_id)}.restricted.csv", scored)
    write_csv(out / f"interface_summary_{safe(model_id)}.csv", summary)
    write_csv(out / f"paired_contrasts_{safe(model_id)}.csv", contrasts)
    write_json(out / f"coverage_{safe(model_id)}.json", coverage)
    # replay: recompute from the journal copy and compare with the files just written
    replay_ok = replay(run_dir, atlas_run, model_id, quiet=True)
    status = "passed" if (not uncertain and not missing and coverage["saved_first_attempts"] == len(planned_first)
                          and not coverage["backend_stops"] and replay_ok) else "failed"
    receipt = {"status": status, "utc": now(), "model_id": model_id, "coverage": coverage, "replay_passed": replay_ok,
               "journal_sha256": sha256_file(out / f"journal_{safe(model_id)}.sqlite"),
               "files": {p.name: sha256_file(p) for p in sorted(out.glob(f"*{safe(model_id)}*.csv"))}}
    write_json(out / f"stage_c_integrity_{safe(model_id)}.json", receipt)
    if report:
        report.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out / f"interface_summary_{safe(model_id)}.csv", report / f"interface_summary_{safe(model_id)}.csv")
        shutil.copyfile(out / f"paired_contrasts_{safe(model_id)}.csv", report / f"paired_contrasts_{safe(model_id)}.csv")
        write_json(report / f"stage_c_integrity_{safe(model_id)}.json", {k: v for k, v in receipt.items() if k != "coverage"} |
                   {"coverage": {k: v for k, v in coverage.items() if k not in ("missing_items",)}})
    print(json.dumps({"status": status, "coverage": {k: v for k, v in coverage.items() if k != "missing_items"}}))
    return receipt


def replay(run_dir: Path, atlas_run: Path, model_id: str, quiet=False):
    """Recompute every scored row and aggregate from the journal; compare with saved CSVs. 0 model calls."""
    out = run_dir / "stage_c"
    scored, _, _, _, _ = score_rows(run_dir, atlas_run, model_id)
    summary, contrasts = aggregate(scored, model_id)
    ok = True
    for name, rows_now in ((f"scored_records_{safe(model_id)}.restricted.csv", scored),
                           (f"interface_summary_{safe(model_id)}.csv", summary),
                           (f"paired_contrasts_{safe(model_id)}.csv", contrasts)):
        with open(out / name) as f:
            saved = list(csv.DictReader(f))
        if len(saved) != len(rows_now):
            ok = False
            continue
        for a, b in zip(rows_now, saved):
            for k, v in a.items():
                s = b.get(k)
                if isinstance(v, float):
                    if not ((math.isnan(v) and s == "nan") or (s not in (None, "", "nan") and abs(float(s) - v) <= 1e-12)):
                        ok = False
                elif str(v) != s:
                    ok = False
    if not quiet:
        print(json.dumps({"replay": "passed" if ok else "failed", "model_calls": 0}))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["freeze", "amend", "worker", "score", "replay"])
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--atlas-run", type=Path)
    ap.add_argument("--hub", type=Path)
    ap.add_argument("--original-run-id")
    ap.add_argument("--model", default="Qwen/Qwen3-8B")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "freeze":
        freeze(args.repo, args.run_dir.resolve(), args.atlas_run, args.hub, args.original_run_id, args.model)
    elif args.cmd == "amend":
        amend_01(args.run_dir.resolve(), args.atlas_run, args.hub)
    elif args.cmd == "worker":
        try:
            worker(args.run_dir, args.model, hub=args.hub)
        except (ReleaseDenied, StopRun) as exc:
            print(json.dumps({"stopped": type(exc).__name__, "reason": str(exc)}), flush=True)
            os._exit(3)
        os._exit(0)
    elif args.cmd == "score":
        score(args.run_dir, args.atlas_run, args.model, args.report)
    else:
        sys.exit(0 if replay(args.run_dir.resolve(), args.atlas_run, args.model) else 1)


if __name__ == "__main__":
    main()
