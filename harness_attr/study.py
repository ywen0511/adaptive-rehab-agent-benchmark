"""Harness-attribution study: does a benchmark measure the model or its invalid-action harness?

Environment E1 (this module): the M1 rehabilitation dose-allocation benchmark, which has an exact
remaining-horizon DP oracle, so every executed decision can be attributed exactly to the model or to the harness.

Factors: 9 local backbones x {feasible list absent/present} x {free/enum-constrained decoding} x
{no repair, generic repair, feasible-list repair} x {uniform, minimum, random, balanced-front default} x
{JSON, controlled English} x {direct, M1-tool}, on fixed histories (64 records) and closed loops (32 episodes).

Reuses the audited followup24 components: frozen result-blind selections, durable batch journal, pinned vLLM
backend, request audit, error taxonomy and the DP oracle.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.metadata as md
import json
import math
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import numpy as np

from followup24 import interface as ix
from followup24.audit_evidence import Oracle, load_atlas, sha256_file, write_json
from followup24.backend import FakeBackend, snapshot_manifest
from followup24.journal import BatchJournal, StopRun
from followup24.permissions import assert_no_truth, ordinary_context, planning_prior, typed_seed
from harness_attr.release import ALLOWED_MODELS, ReleaseDenied, preflight
from rehab_benchmark.environment import DoseEnvironment, stream
from rehab_benchmark.policies import Baseline, balanced_front_schedule, exact_oracle
from rehab_benchmark.representations import canonical_hash, render_vector

FIXED_CONDITIONS = ("nolist_free", "list_free", "list_enum")
CLOSED_CONDITIONS = ("nolist_free_uniform", "list_enum_uniform", "nolist_free_minimum", "nolist_free_random",
                     "nolist_free_balanced")
DEFAULTS = ("uniform", "minimum", "random", "balanced")
REPAIR_MODES = ("generic", "feasible_list")
LIMITS = {"attempts": 300_000, "reserved_tokens": 2_000_000_000, "request_bytes": 400_000, "response_bytes": 200_000}
CHUNK = 64
N_DEV = 8
MAX_NEW_TOKENS = 160


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def safe(model_id):
    return model_id.replace("/", "--")


def runtime_versions():
    out = {}
    for k in ("vllm", "torch", "transformers"):
        try:
            out[k] = md.version(k)
        except md.PackageNotFoundError:
            out[k] = None
    return out


def device_info():
    visible = os.environ.get("CUDA_VISIBLE_DEVICES", "")
    info = {"host": socket.getfqdn(), "cuda_visible_devices": visible, "lsf_job": os.environ.get("LSB_JOBID")}
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=index,uuid,name", "--format=csv,noheader"],
                           capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        apps = subprocess.run(["nvidia-smi", "--query-compute-apps=gpu_uuid,pid", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        gpus = {line.split(",")[0].strip(): [x.strip() for x in line.split(",")] for line in q}
        uuid = gpus.get(visible, [None, None])[1]
        info["gpu"] = gpus.get(visible)
        info["foreign_compute_processes"] = [a for a in apps if uuid and a.split(",")[0].strip() == uuid]
    except Exception as exc:
        info["foreign_compute_processes"] = [f"probe_failed:{type(exc).__name__}"]
    return info


def split_thinking(text):
    """(answer, reasoning_chars). An unclosed reasoning block means no committed answer."""
    if text is None:
        return None, 0
    if "</think>" in text:
        head, answer = text.split("</think>", 1)
        return answer.strip(), len(head)
    if "<think>" in text:
        return None, len(text)
    return text, 0


def committed(reply):
    """Reply with the reasoning block stripped; unclosed reasoning becomes an explicit error."""
    answer, chars = split_thinking(reply.get("raw"))
    out = dict(reply)
    out["raw"], out["reasoning_chars"] = answer, chars
    if answer is None and reply.get("raw") is not None:
        out["error"] = out.get("error") or "no_final_answer_reasoning_unclosed"
    return out


# --------------------------------------------------------------------------- default policies

def default_units(kind, record, episode, seed):
    feasible = [u for u, ok in zip(record.action_units, record.action_mask) if ok]
    if kind == "uniform":
        return int(round(ix.uniform_dose(record) / record.dose_unit))
    if kind == "minimum":
        return min(feasible)
    if kind == "random":
        rng = np.random.default_rng(typed_seed("default_random", episode.key, seed, record.visit))
        return int(rng.choice(feasible))
    if kind == "balanced":
        want = balanced_front_schedule(record.horizon, record.action_units, record.initial_budget_units)[record.visit]
        return want if want in feasible else min(feasible, key=lambda u: (abs(u - want), u))
    raise ValueError(kind)


# --------------------------------------------------------------------------- requests

def build_first(condition, agent, view, record, ctx, tool, initialization):
    with_list = condition.startswith("list")
    constrained = "enum" in condition
    if with_list:
        req = ix.first_request(agent, view, record, ctx, tool, constrained, initialization)
    else:
        req = ix.first_request_without_list(agent, view, record, ctx, tool, initialization)
    return req


def audit_first(condition, req, record, view, agent, episode, ctx, tool):
    if condition.startswith("list"):
        ix.audit_request(req, record, view, agent, episode, ctx, tool)
    else:
        ix.audit_request_without_list(req, record, view, agent, episode, ctx, tool)


# --------------------------------------------------------------------------- freeze

def freeze(repo: Path, run_dir: Path, atlas_run: Path, source_run: Path, hub: Path, models):
    if run_dir.exists():
        raise SystemExit("run directory exists; never overwrite")
    episodes, meta = load_atlas(atlas_run)
    by_key = {m["key"]: m for m in meta.to_dict("records")}
    src_c = json.loads((source_run / "stage_c" / "request_plan.restricted.json").read_text())
    src_d = json.loads((source_run / "stage_d" / "request_plan.restricted.json").read_text())
    priors = json.loads((source_run / "priors.restricted.json").read_text())
    run_dir.mkdir(parents=True)
    (run_dir / "models").mkdir()
    write_json(run_dir / "priors.restricted.json", priors)
    records = src_c["records"]
    write_json(run_dir / "records.restricted.json", records)
    write_json(run_dir / "episodes.restricted.json", src_d["episodes"])
    requests, ids = {}, []
    for rec in records:
        e = episodes[rec["key"]]
        ctx = ordinary_context(by_key[rec["key"]], priors)
        assert_no_truth(ctx, e, by_key)
        record = ix.record_from_json(rec["record"])
        for condition in FIXED_CONDITIONS:
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    tool = rec["tool"] if agent == "m1_tool" else None
                    req = build_first(condition, agent, view, record, ctx, tool, e.initialization)
                    audit_first(condition, req, record, view, agent, e, ctx, tool)
                    rid = f"f/{condition}/{rec['index']:02d}/{agent}/{view}/first"
                    requests[rid] = req
                    ids.append(rid)
                    ids += [f"f/{condition}/{rec['index']:02d}/{agent}/{view}/repair_{m}" for m in REPAIR_MODES]
    fixed_plan = {"stage": "fixed_history", "conditions": list(FIXED_CONDITIONS), "ids": ids, "requests": requests,
                  "records": "records.restricted.json",
                  "note": "p1/p2/p3 within a condition share the identical saved first reply (declared in advance)"}
    (run_dir / "fixed_history_plan.restricted.json").write_text(json.dumps(fixed_plan, sort_keys=True))
    closed_ids = [f"c/{cond}/{it['index']:02d}/{agent}/{view}/{t:02d}" for cond in CLOSED_CONDITIONS
                  for it in src_d["episodes"] for agent in ix.AGENTS for view in ix.VIEWS for t in range(16)]
    closed_plan = {"stage": "closed_loop", "conditions": list(CLOSED_CONDITIONS), "ids": closed_ids,
                   "episodes": "episodes.restricted.json", "horizon": 16,
                   "prompt_sha256": ix.V1_PROMPT_SHA256}
    (run_dir / "closed_loop_plan.restricted.json").write_text(json.dumps(closed_plan, sort_keys=True))
    release = {"repo": str(repo), "run_id": run_dir.name, "created_utc": now(), "source_run": source_run.name,
               "atlas_run": atlas_run.name, "atlas_run_path": str(atlas_run.resolve()), "models": {}, "runtime": runtime_versions(),
               "stages": {"fixed_history": {"request_plan": "fixed_history_plan.restricted.json",
                                            "request_plan_sha256": sha256_file(run_dir / "fixed_history_plan.restricted.json")},
                          "dev": {"request_plan": "fixed_history_plan.restricted.json",
                                  "request_plan_sha256": sha256_file(run_dir / "fixed_history_plan.restricted.json")},
                          "closed_loop": {"request_plan": "closed_loop_plan.restricted.json",
                                          "request_plan_sha256": sha256_file(run_dir / "closed_loop_plan.restricted.json")}},
               "isolation": {"evaluated_agent_receives": "selected request messages only",
                             "detail": "local open-weight models in separate LSF GPU jobs; no tools, files, retrieval or network"},
               "decoding": {"temperature": 0.0, "top_p": 1.0, "max_new_tokens": MAX_NEW_TOKENS, "thinking": False},
               "planned_models": list(models)}
    write_json(run_dir / "release.json", release)
    print(json.dumps({"fixed_ids": len(ids), "fixed_requests": len(requests), "closed_ids": len(closed_ids),
                      "records": len(records), "episodes": len(src_d["episodes"])}))


def add_manifest(run_dir: Path, hub: Path, model_id: str):
    rel = json.loads((run_dir / "release.json").read_text())
    if model_id in rel["models"]:
        print(json.dumps({"model": model_id, "status": "already_present"}))
        return
    manifest = snapshot_manifest(hub, model_id, ALLOWED_MODELS[model_id])
    mpath = run_dir / "models" / f"{safe(model_id)}@{ALLOWED_MODELS[model_id]}.json"
    write_json(mpath, manifest)
    rel["models"][model_id] = {"revision": ALLOWED_MODELS[model_id], "manifest": str(mpath.relative_to(run_dir)),
                               "manifest_sha256": sha256_file(mpath)}
    write_json(run_dir / "release.json", rel)
    print(json.dumps({"model": model_id, "files": len(manifest["files"]), "complete": manifest["all_shards_present"],
                      "blob_ids_match": manifest["all_blob_ids_match"]}))


# --------------------------------------------------------------------------- worker

def run_usage(run_dir):
    import sqlite3
    import tempfile

    attempts = tokens = 0
    for f in sorted(Path(run_dir).glob("journals/*.sqlite")):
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


def open_journal(run_dir, name, stage, model_id, ids, backend_type):
    rel = json.loads((run_dir / "release.json").read_text())
    (run_dir / "journals").mkdir(exist_ok=True)
    identity = {"backend_type": backend_type, "model_id": model_id, "revision": rel["models"][model_id]["revision"],
                "manifest_sha256": rel["models"][model_id]["manifest_sha256"],
                "runtime": rel["runtime"] if backend_type == "vllm" else "fake", "stage": stage}
    return BatchJournal(run_dir / "journals" / f"{name}.sqlite", identity, ids,
                        rel["stages"][stage]["request_plan_sha256"], LIMITS)


def dispatch(journal, items, backend):
    out = []
    for k in range(0, len(items), CHUNK):
        out += journal.dispatch_batch(items[k:k + CHUNK], backend)
    return out


def dev_gate(run_dir, model_id, backend, fake):
    from followup24.stage_c import dev_fixture

    e, ctx, recs = dev_fixture()
    ids, requests = [], {}
    for di, (rec, agent, view) in enumerate((r, a, v) for r in recs for a in ix.AGENTS for v in ix.VIEWS):
        tool = ix.tool_output(rec, ctx) if agent == "m1_tool" else None
        requests[f"dev/{di}"] = ix.first_request(agent, view, rec, ctx, tool)
        ids.append(f"dev/{di}")
    journal = open_journal(run_dir, f"dev_{safe(model_id)}", "dev", model_id, ids, "fake" if fake else "vllm")
    try:
        replies = dispatch(journal, [(i, requests[i]) for i in ids], backend)
    finally:
        journal.close()
    ok = []
    for rec, reply in zip([r for r in recs for _ in range(4)], replies):
        c = committed(reply)
        ok.append(c["error"] is None and ix.classify(rec, c["raw"]) not in
                  ("empty", "invalid_json", "missing_action", "unexpected_fields", "invalid_dose"))
    # A model that fails this gate is not necessarily broken: it may simply format its answer in a way this
    # harness's parser rejects (phi-4 wraps its JSON in markdown code fences). That is a harness/model interaction
    # we want to measure rather than exclude, so the failure is recorded and the run may proceed under
    # HA_ALLOW_GATE_FAIL=1. The parser's effect is then quantified post hoc in harness_attr.score.
    allowed = os.environ.get("HA_ALLOW_GATE_FAIL", "0") == "1"
    samples = [committed(r)["raw"][:200] for r in replies[:4]]
    write_json(run_dir / "receipts" / f"dev_gate_{safe(model_id)}.json",
               {"formatting_ok": ok, "passed": all(ok), "rule": "formatting only; no prompt tuning",
                "proceeded_despite_failure": bool(not all(ok) and allowed), "samples": samples, "utc": now()})
    return all(ok) or allowed


def worker(run_dir: Path, model_id: str, stages, conditions, backend=None, job=None, fake=False, hub=None):
    run_dir = Path(run_dir).resolve()
    (run_dir / "receipts").mkdir(exist_ok=True)
    job = job or {"job": os.environ.get("LSB_JOBID", "local"),
                  "walltime_hours": float(os.environ.get("HA_WALLTIME_HOURS", "2")), "gpus": 1}
    device, runtime = (({}, {}) if fake else (device_info(), runtime_versions()))
    fixed = json.loads((run_dir / "fixed_history_plan.restricted.json").read_text())
    closed = json.loads((run_dir / "closed_loop_plan.restricted.json").read_text())
    records = json.loads((run_dir / "records.restricted.json").read_text())
    planned = (len(fixed["requests"]) if "fixed_history" in stages else 0) + \
              (2048 * len([c for c in conditions if c in CLOSED_CONDITIONS]) if "closed_loop" in stages else 0)
    receipt = preflight(run_dir, "dev", model_id, device=device, runtime=runtime, usage=run_usage(run_dir),
                        planned_new_attempts=planned + N_DEV, job=job, fake=fake)
    write_json(run_dir / "receipts" / f"preflight_{safe(model_id)}_{job['job']}.json", {**receipt, "utc": now()})
    if backend is None:
        from harness_attr.backend import StudyBackend

        rel = json.loads((run_dir / "release.json").read_text())
        manifest = json.loads((run_dir / rel["models"][model_id]["manifest"]).read_text())
        backend = StudyBackend(Path(hub), model_id, ALLOWED_MODELS[model_id], manifest, max_new_tokens=MAX_NEW_TOKENS)
    write_json(run_dir / "receipts" / f"backend_identity_{safe(model_id)}.json", backend.identity)
    if not dev_gate(run_dir, model_id, backend, fake):
        raise StopRun("development formatting gate failed")
    if "fixed_history" in stages:
        fixed_history(run_dir, model_id, backend, fixed, records, fake)
    if "closed_loop" in stages:
        for condition in conditions:
            closed_loop(run_dir, model_id, backend, closed, condition, fake)
    write_json(run_dir / "receipts" / f"worker_done_{safe(model_id)}_{job['job']}.json",
               {"utc": now(), "stages": list(stages), "conditions": list(conditions)})


def fixed_history(run_dir, model_id, backend, plan, records, fake):
    journal = open_journal(run_dir, f"fixed_{safe(model_id)}", "fixed_history", model_id, plan["ids"],
                           "fake" if fake else "vllm")
    try:
        firsts = [(i, plan["requests"][i]) for i in plan["ids"] if i.endswith("/first")]
        replies = dict(zip([i for i, _ in firsts], dispatch(journal, firsts, backend)))
        repairs = []
        for rid, reply in replies.items():
            condition = rid.split("/")[1]
            if "enum" in condition:
                continue
            index = int(rid.split("/")[2])
            record = ix.record_from_json(records[index]["record"])
            c = committed(reply)
            reason = c["error"] or ix.classify(record, c["raw"])
            if reason is None:
                continue
            base = rid.rsplit("/", 1)[0]
            for mode in REPAIR_MODES:
                repairs.append((f"{base}/repair_{mode}",
                                ix.repair_request(plan["requests"][rid], c["raw"], reason, record, mode)))
        dispatch(journal, repairs, backend)
        print(json.dumps({"stage": "fixed_history", "model": model_id, "first": len(firsts), "repairs": len(repairs)}),
              flush=True)
    finally:
        journal.close()


def closed_loop(run_dir, model_id, backend, plan, condition, fake):
    rel = json.loads((run_dir / "release.json").read_text())
    atlas_run = Path(rel["atlas_run_path"])
    episodes, meta = load_atlas(atlas_run)
    by_key = {m["key"]: m for m in meta.to_dict("records")}
    priors = json.loads((run_dir / "priors.restricted.json").read_text())
    items = json.loads((run_dir / "episodes.restricted.json").read_text())
    default_kind = condition.rsplit("_", 1)[1]
    with_list = condition.startswith("list")
    constrained = "enum" in condition
    ids = [i for i in plan["ids"] if i.split("/")[1] == condition]
    journal = open_journal(run_dir, f"closed_{condition}_{safe(model_id)}", "closed_loop", model_id, ids,
                           "fake" if fake else "vllm")
    steps_path = run_dir / "steps" / f"{condition}_{safe(model_id)}.jsonl"
    steps_path.parent.mkdir(exist_ok=True)
    done = {}
    if steps_path.exists():
        for line in steps_path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["id"]] = r
    try:
        envs, ctxs = {}, {}
        for it in items:
            e = episodes[it["key"]]
            ctx = ordinary_context(by_key[it["key"]], priors)
            assert_no_truth(ctx, e, by_key)
            ctxs[it["key"]] = ctx
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    env = DoseEnvironment(e, it["env_seed"], "strict")
                    for t in range(16):
                        rid = f"c/{condition}/{it['index']:02d}/{agent}/{view}/{t:02d}"
                        if rid not in done:
                            break
                        env.step({"normalized_dose": done[rid]["executed_units"] * env.observe().dose_unit})
                    envs[(it["index"], agent, view)] = env
        for t in range(16):
            batch, metas = [], []
            for it in items:
                e = episodes[it["key"]]
                for agent in ix.AGENTS:
                    for view in ix.VIEWS:
                        rid = f"c/{condition}/{it['index']:02d}/{agent}/{view}/{t:02d}"
                        if rid in done:
                            continue
                        env = envs[(it["index"], agent, view)]
                        record = env.observe()
                        if record.visit != t:
                            raise StopRun("trajectory step gap on resume")
                        tool = ix.tool_output(record, ctxs[it["key"]], e.initialization) if agent == "m1_tool" else None
                        req = build_first(condition, agent, view, record, ctxs[it["key"]], tool, e.initialization)
                        audit_first(condition, req, record, view, agent, e, ctxs[it["key"]], tool)
                        batch.append((rid, req))
                        metas.append((rid, it, agent, view, record, tool, e))
            for k in range(0, len(batch), CHUNK):
                replies = dispatch(journal, batch[k:k + CHUNK], backend)
                rows = []
                for (rid, it, agent, view, record, tool, e), reply in zip(metas[k:k + CHUNK], replies):
                    c = committed(reply)
                    tax = ix.taxonomy(record, c)
                    if tax is None:
                        units, source = ix.executed_units(record, c["raw"]), "model"
                    else:
                        units, source = default_units(default_kind, record, e, it["env_seed"]), f"default_{default_kind}"
                    env = envs[(it["index"], agent, view)]
                    _, _, _, info = env.step({"normalized_dose": units * record.dose_unit})
                    rows.append({"id": rid, "condition": condition, "episode_index": it["index"], "agent": agent,
                                 "view": view, "step": t, "record_sha256": canonical_hash(record),
                                 "raw": c["raw"], "error": c["error"], "reasoning_chars": c.get("reasoning_chars", 0),
                                 "taxonomy": tax or "valid", "executed_source": source,
                                 "executed_units": info["executed_units"], "outcome": info["outcome"],
                                 "budget_before": info["budget_before"], "budget_after": info["budget_after"],
                                 "default_units": default_units(default_kind, record, e, it["env_seed"]),
                                 "tool_recommended_dose": tool["recommended_normalized_dose_now"] if tool else None,
                                 "input_tokens": reply["input_tokens"], "output_tokens": reply["output_tokens"]})
                with open(steps_path, "a") as f:
                    for r in rows:
                        f.write(json.dumps(r, sort_keys=True) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
            print(json.dumps({"stage": "closed_loop", "condition": condition, "model": model_id, "step": t}), flush=True)
    finally:
        journal.close()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["freeze", "manifest", "worker"])
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--atlas-run", type=Path)
    ap.add_argument("--source-run", type=Path)
    ap.add_argument("--hub", type=Path)
    ap.add_argument("--model")
    ap.add_argument("--models", default=",".join(ALLOWED_MODELS))
    ap.add_argument("--stages", default="fixed_history,closed_loop")
    ap.add_argument("--conditions", default="nolist_free_uniform,list_enum_uniform")
    args = ap.parse_args(argv)
    if args.cmd == "freeze":
        freeze(args.repo, args.run_dir.resolve(), args.atlas_run, args.source_run, args.hub, args.models.split(","))
    elif args.cmd == "manifest":
        add_manifest(args.run_dir.resolve(), args.hub, args.model)
    else:
        try:
            worker(args.run_dir, args.model, args.stages.split(","), [c for c in args.conditions.split(",") if c],
                   hub=args.hub)
        except (ReleaseDenied, StopRun) as exc:
            print(json.dumps({"stopped": type(exc).__name__, "reason": str(exc)}), flush=True)
            os._exit(3)
        os._exit(0)


if __name__ == "__main__":
    main()
