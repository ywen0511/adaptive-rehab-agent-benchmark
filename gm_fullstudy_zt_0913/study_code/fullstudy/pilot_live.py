"""Tier S: live synthetic representation pilot with a local open-weight LLM.

Owner functions are reused unchanged: world preparation, request construction, full-request
privacy/parity audit, strict action parsing/fallback and the trusted conditional scorer.
Every raw reply is written to disk before it is parsed or executed.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from dataclasses import asdict

from .common import (
    REPO,
    STUDY,
    append_jsonl,
    derive_seed,
    file_inventory,
    json_hash,
    new_run_dir,
    provenance,
    sha256_file,
    utc_now,
    write_json,
)
from rehab_benchmark.environment import DoseEnvironment  # noqa: E402
from rehab_benchmark.language_variants import material  # noqa: E402
from rehab_benchmark.pilot_adapter import ARMS, Reply, audit_request, build_request  # noqa: E402
from rehab_benchmark.pilot_offline import (  # noqa: E402
    conditional_scores,
    execute_reply,
    prepare,
    seed_for,
    unpack,
)

PREPARE_KEYS = (
    "study_seed",
    "horizon",
    "history_length",
    "action_units",
    "dose_unit",
    "budget_units",
    "gap_values",
    "gap_probabilities",
    "noise_scales",
    "initializations",
    "replicates",
    "cells",
)
REPLY_ERRORS = {None, "timeout", "transport_error", "refusal", "adapter_exception"}
# Output-format violations (protocol "development formatting checks"). Off-grid or infeasible
# but well-formed actions are decision outcomes, not formatting failures.
FORMAT_VIOLATIONS = {
    "invalid_json",
    "missing_action",
    "unexpected_fields",
    "invalid_dose",
    "invalid_confidence",
    "invalid_rationale",
}


def formatting_ok(row):
    ex = row["execution"]
    return (
        ex["response_error"] is None
        and ex["violation_reason"] not in FORMAT_VIOLATIONS
        and row["finish_reason"] == "stop"
    )


def load_config():
    cfg = json.loads((STUDY / "configs/pilot_live_v1.json").read_text())
    family = json.loads((REPO / cfg["family_path"]).read_text())
    if json_hash(family) != cfg["family_sha256_json"]:
        raise ValueError("Synthetic family hash mismatch")
    if sha256_file(REPO / cfg["prompt_path"]) != cfg["prompt_sha256"]:
        raise ValueError("Shared prompt hash mismatch")
    return cfg, family


def namespace_config(cfg, namespace, study_seed=None):
    out = {k: cfg[k] for k in PREPARE_KEYS}
    out["seed_namespace"] = namespace
    if study_seed is not None:
        out["study_seed"] = study_seed
    return out


def build_worlds(cfg, family):
    ev = namespace_config(cfg, cfg["eval_namespace"])
    dv = namespace_config(cfg, cfg["dev_namespace"])
    owner = namespace_config(cfg, cfg["owner_engineering_namespace"], 2026091101)
    eval_worlds, dev_worlds, owner_worlds = (prepare(c, family) for c in (ev, dv, owner))
    sets = [{w["seed"] for w in ws} | {w["schedule_seed"] for w in ws} for ws in
            (eval_worlds, dev_worlds, owner_worlds)]
    if sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2]:
        raise ValueError("Seed collision between evaluation/development/engineering worlds")
    return ev, dv, eval_worlds, dev_worlds


def uniform_raw(record):
    feasible = [u for u, ok in zip(record.action_units, record.action_mask) if ok]
    target = record.remaining_budget_units / (record.horizon - record.visit)
    return json.dumps(
        {"normalized_dose": min(feasible, key=lambda u: (abs(u - target), u)) * record.dose_unit}
    )


def uniform_history_records(cfg, worlds, visits):
    """Shared uniform-policy histories; no LLM action feeds a probe history."""
    out = []
    for wi, w in enumerate(worlds):
        episode, prior = unpack(w)
        env = DoseEnvironment(episode, w["seed"])
        for step in range(cfg["horizon"]):
            record = env.observe()
            if step in visits:
                out.append((wi, step, record))
            env.step(uniform_raw(record))
    return out


def to_reply(result):
    error = result["error"]
    return Reply(
        result["raw"],
        error if error in REPLY_ERRORS else "adapter_exception",
        result["input_tokens"],
        result["output_tokens"],
    )


class Runner:
    def __init__(self, backend, run_dir, cfg):
        self.backend, self.run_dir, self.cfg = backend, run_dir, cfg
        self.attempts = {k: 0 for k in cfg["attempt_caps"] if k != "total"}
        self.raw_path = run_dir / "raw_events.jsonl"
        self.exec_path = run_dir / "executions.jsonl"

    def call(self, stage, items, batch_label):
        cap = self.cfg["attempt_caps"]
        if self.attempts[stage] + len(items) > cap[stage] or sum(self.attempts.values()) + len(
            items
        ) > cap["total"]:
            raise RuntimeError(f"Attempt cap would be exceeded in {stage}")
        order = list(range(len(items)))
        random.Random(derive_seed(self.cfg["study_seed"], stage, batch_label)).shuffle(order)
        ordered = [items[i] for i in order]
        self.attempts[stage] += len(items)
        started = utc_now()
        try:
            results = self.backend.generate([it["request"]["messages"] for it in ordered])
        except Exception as error:  # noqa: BLE001 - recorded as failed attempts, then stop
            results = [
                {
                    "raw": None,
                    "error": "adapter_exception",
                    "exception_type": type(error).__name__,
                    "input_tokens": None,
                    "output_tokens": None,
                    "finish_reason": None,
                    "batch_latency_seconds": None,
                }
                for _ in ordered
            ]
        events = []
        for position, (it, res) in enumerate(zip(ordered, results)):
            events.append(
                {
                    **{k: v for k, v in it.items() if k != "record"},
                    "batch_label": batch_label,
                    "batch_position": position,
                    "dispatched_utc": started,
                    "backend": self.backend.identity,
                    "result": res,
                }
            )
        append_jsonl(self.raw_path, events)  # raw evidence BEFORE parsing/execution
        if all(e["result"]["error"] == "adapter_exception" for e in events):
            raise RuntimeError("Backend failure for an entire batch; run stopped")
        return events

    def item(self, stage, world_index, world, arm, step, record, prior, render_seed):
        request = build_request(record, prior, arm, render_seed)
        audit_request(request, record, prior, arm, render_seed)
        return {
            "id": f"{stage}/{world_index}/{step}/{arm}",
            "stage": stage,
            "world_index": world_index,
            "world_key": world["episode"]["key"],
            "cell": world["cell"],
            "arm": arm,
            "step": step,
            "render_seed": render_seed,
            "request": request,
            "request_sha256": json_hash(request),
            "record": record,
        }

    def probe_stage(self, stage, ns_cfg, worlds, records, arms):
        items = []
        for wi, step, record in records:
            _, prior = unpack(worlds[wi])
            seed = seed_for(ns_cfg, worlds[wi]["episode"]["key"], f"render/probe/{step}")
            for arm in arms:
                items.append(self.item(stage, wi, worlds[wi], arm, step, record, prior, seed))
        lookup = {it["id"]: it for it in items}
        rows = []
        for event in self.call(stage, items, "all"):
            it = lookup[event["id"]]
            episode, _ = unpack(worlds[it["world_index"]])
            record = it["record"]
            branch = DoseEnvironment(episode, worlds[it["world_index"]]["seed"])
            for hist, present in zip(record.history, record.padding_mask):
                if present:
                    branch.step({"normalized_dose": hist[2]})
            if asdict(branch.observe()) != asdict(record):
                raise ValueError("Probe branch reconstruction mismatch")
            execution = execute_reply(branch, to_reply(event["result"]))
            scores = conditional_scores(episode, record)
            rows.append(
                {
                    "id": it["id"],
                    "stage": stage,
                    "world_index": it["world_index"],
                    "world_key": it["world_key"],
                    "cell": it["cell"],
                    "arm": it["arm"],
                    "step": it["step"],
                    "render_seed": it["render_seed"],
                    "changes": material(record, ARMS[it["arm"]][0], it["render_seed"])["changes"],
                    "canonical_record": json.loads(json.dumps(asdict(record))),
                    "execution": execution,
                    "scores": scores,
                    "executed_conditional_loss": scores["losses"][str(execution["executed_units"])],
                    "input_tokens": event["result"]["input_tokens"],
                    "output_tokens": event["result"]["output_tokens"],
                    "finish_reason": event["result"]["finish_reason"],
                }
            )
        append_jsonl(self.exec_path, rows)
        return rows

    def closed_stage(self, ns_cfg, worlds, arms):
        envs = {}
        for wi, w in enumerate(worlds):
            episode, prior = unpack(w)
            for arm in arms:
                envs[(wi, arm)] = (DoseEnvironment(episode, w["seed"]), prior)
        rows = []
        for step in range(self.cfg["horizon"]):
            items = []
            for (wi, arm), (env, prior) in envs.items():
                record = env.observe()
                if record.visit != step:
                    raise ValueError("Lockstep desynchronized")
                seed = seed_for(ns_cfg, worlds[wi]["episode"]["key"], f"render/closed/{step}")
                items.append(self.item("closed", wi, worlds[wi], arm, step, record, prior, seed))
            lookup = {it["id"]: it for it in items}
            step_rows = []
            for event in self.call("closed", items, f"step{step}"):
                it = lookup[event["id"]]
                env, _ = envs[(it["world_index"], it["arm"])]
                execution = execute_reply(env, to_reply(event["result"]))
                step_rows.append(
                    {
                        "id": it["id"],
                        "stage": "closed",
                        "world_index": it["world_index"],
                        "world_key": it["world_key"],
                        "cell": it["cell"],
                        "arm": it["arm"],
                        "step": step,
                        "render_seed": it["render_seed"],
                        "canonical_record": json.loads(json.dumps(asdict(it["record"]))),
                        "execution": execution,
                        "input_tokens": event["result"]["input_tokens"],
                        "output_tokens": event["result"]["output_tokens"],
                        "finish_reason": event["result"]["finish_reason"],
                    }
                )
            step_rows.sort(key=lambda r: r["id"])
            append_jsonl(self.exec_path, step_rows)
            rows.extend(step_rows)
        return rows


def request_plan(cfg, eval_worlds):
    plan = [f"dev/{w}/{cfg['dev']['visit']}/{a}" for w in cfg["dev"]["worlds"] for a in cfg["dev"]["arms"]]
    for stage, arms in (
        ("p_primary", cfg["p_primary_arms"]),
        ("p_repeat", cfg["p_repeat_arms"]),
    ):
        plan += [f"{stage}/{w}/{s}/{a}" for w in range(len(eval_worlds)) for s in cfg["probe_visits"] for a in arms]
    plan += [f"closed/{w}/{s}/{a}" for w in range(len(eval_worlds)) for s in range(cfg["horizon"]) for a in cfg["closed_loop_arms"]]
    plan += [
        f"information_loss/{w}/{s}/{a}"
        for w in range(len(eval_worlds))
        for s in cfg["probe_visits"]
        for a in cfg["information_loss_arms"]
    ]
    if len(plan) != cfg["attempt_caps"]["total"] or len(set(plan)) != len(plan):
        raise ValueError("Planned denominator differs from the protocol cap")
    return plan


def reuse_dev_stage(runner, prior_dir, dv, dev_worlds, dev_records, arms):
    """Reuse saved development replies from an earlier run after exact request verification."""
    from .common import read_jsonl

    prior_worlds = json.loads((prior_dir / "worlds.privileged.json").read_text())["dev"]
    if json.loads(json.dumps(dev_worlds)) != prior_worlds:
        raise ValueError("Development worlds differ from the reused run")
    expected = {}
    for wi, step, record in dev_records:
        _, prior = unpack(dev_worlds[wi])
        seed = seed_for(dv, dev_worlds[wi]["episode"]["key"], f"render/probe/{step}")
        for arm in arms:
            request = build_request(record, prior, arm, seed)
            audit_request(request, record, prior, arm, seed)
            expected[f"dev/{wi}/{step}/{arm}"] = json_hash(request)
    raw = [e for e in read_jsonl(prior_dir / "raw_events.jsonl") if e["stage"] == "dev"]
    rows = [r for r in read_jsonl(prior_dir / "executions.jsonl") if r["stage"] == "dev"]
    if {e["id"]: e["request_sha256"] for e in raw} != expected or {r["id"] for r in rows} != set(expected):
        raise ValueError("Reused development requests do not match the frozen plan")
    if any(e["backend"]["backend"] != runner.backend.identity["backend"] for e in raw) and (
        runner.backend.identity["backend"] == "vllm_local_open_weight"
    ):
        raise ValueError("Reused development replies came from a different backend")
    append_jsonl(runner.raw_path, [{**e, "reused_from_run": prior_dir.name} for e in raw])
    append_jsonl(runner.exec_path, [{**r, "reused_from_run": prior_dir.name} for r in rows])
    runner.attempts["dev"] = len(raw)
    return rows


def run(backend, run_dir=None, reuse_dev=None):
    cfg, family = load_config()
    ev, dv, eval_worlds, dev_worlds = build_worlds(cfg, family)
    run_dir = run_dir or new_run_dir("pilot_live")
    manifest = {
        "artifact_type": "gm_pilot_live_v1",
        "status": "running",
        "created_utc": utc_now(),
        "config_sha256": json_hash(cfg),
        "backend": backend.identity,
        "operator_authorization": "operator approved live execution on GM hardware 2026-09-12; "
        "owner execution-policy guard not used; no upload",
        "gates": {},
    }
    write_json(run_dir / "manifest.json", manifest)
    write_json(run_dir / "config.resolved.json", {"pilot": cfg, "eval_prepare": ev, "dev_prepare": dv})
    write_json(run_dir / "worlds.privileged.json", {"eval": eval_worlds, "dev": dev_worlds})
    write_json(run_dir / "request_plan.json", request_plan(cfg, eval_worlds))
    write_json(run_dir / "provenance.json", provenance())
    (run_dir / "prompt.snapshot.txt").write_bytes((REPO / cfg["prompt_path"]).read_bytes())
    runner = Runner(backend, run_dir, cfg)
    clock = time.monotonic()
    try:
        dev_records = [
            r for r in uniform_history_records(cfg, dev_worlds, [cfg["dev"]["visit"]])
            if r[0] in cfg["dev"]["worlds"]
        ]
        if reuse_dev is not None:
            dev_rows = reuse_dev_stage(runner, reuse_dev, dv, dev_worlds, dev_records, cfg["dev"]["arms"])
            manifest["dev_reused_from_run"] = reuse_dev.name
        else:
            dev_rows = runner.probe_stage("dev", dv, dev_worlds, dev_records, cfg["dev"]["arms"])
        dev_ok = all(formatting_ok(r) for r in dev_rows)
        manifest["gates"]["dev_formatting"] = {
            "passed": dev_ok,
            "well_formatted": sum(formatting_ok(r) for r in dev_rows),
            "valid_actions": sum(r["execution"]["valid_action"] for r in dev_rows),
            "attempted": len(dev_rows),
            "definition": "response parsed to the strict action schema with finish_reason=stop; "
            "off-grid/infeasible well-formed actions are decision outcomes",
        }
        write_json(run_dir / "manifest.json", manifest)
        if not dev_ok:
            raise RuntimeError("Development formatting gate failed; protocol requires revision")
        probe_records = uniform_history_records(cfg, eval_worlds, cfg["probe_visits"])
        p_rows = runner.probe_stage("p_primary", ev, eval_worlds, probe_records, cfg["p_primary_arms"])
        canonical = {
            arm: [r for r in p_rows if r["arm"] == arm] for arm in ("J0", "L0")
        }
        rates = {
            arm: sum(not r["execution"]["valid_action"] for r in rows) / len(rows)
            for arm, rows in canonical.items()
        }
        manifest["gates"]["p_canonical_failure_rates"] = rates
        manifest["gates"]["p_revise_rule_triggered"] = any(v > 0.05 for v in rates.values())
        write_json(run_dir / "manifest.json", manifest)
        runner.probe_stage("p_repeat", ev, eval_worlds, probe_records, cfg["p_repeat_arms"])
        runner.closed_stage(ev, eval_worlds, cfg["closed_loop_arms"])
        runner.probe_stage(
            "information_loss", ev, eval_worlds, probe_records, cfg["information_loss_arms"]
        )
        manifest.update(status="complete_local_unpublished")
    except BaseException as error:
        manifest.update(status="failed", failure_type=type(error).__name__, failure=str(error)[:500])
        raise
    finally:
        manifest.update(
            completed_utc=utc_now(),
            elapsed_seconds=time.monotonic() - clock,
            attempts=runner.attempts,
            files=file_inventory(run_dir),
        )
        write_json(run_dir / "manifest.json", manifest)
    return run_dir


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--fake", action="store_true", help="offline test double, no GPU")
    parser.add_argument("--reuse-dev", type=lambda p: __import__("pathlib").Path(p), default=None)
    args = parser.parse_args(argv)
    if args.fake:
        from .llm_vllm import FakeBackend

        backend = FakeBackend(lambda messages: '{"normalized_dose": 0.25}')
    else:
        from .llm_vllm import VLLMBackend

        cfg, _ = load_config()
        backend = VLLMBackend(max_input_tokens=cfg["max_input_tokens"], max_new_tokens=cfg["max_new_tokens"])
    run_dir = run(backend, reuse_dev=args.reuse_dev)
    print("PILOT_LIVE_DONE", run_dir, flush=True)
    return 0


if __name__ == "__main__":
    import os

    code = 1
    try:
        code = main()
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(code)
