"""Stage D: small closed loop (protocol 4 only), run only after the Stage C integrity receipt passed.

32 episodes from 32 patients disjoint from Stage C, one new environment seed each, horizon 16, unchanged grids
and budgets; direct and M1-tool agents; JSON and controlled English; feasible-enum constrained decoding with the
explicit feasible-dose list on every turn; logged uniform fallback on backend/validation failure. The raw reply
is committed in the journal before its action is applied; each executed step is then appended durably.
CPU baselines (uniform, balanced-front, corrected M1-MPC, privileged oracle) use the same plans and seeds.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
import shutil
from pathlib import Path

import numpy as np

from followup24 import interface as ix
from followup24.audit_evidence import Oracle, load_atlas, sha256_file, write_json
from followup24.journal import BatchJournal, StopRun
from followup24.live_release import ALLOWED_MODELS, ReleaseDenied, load_release, preflight
from followup24.permissions import assert_no_truth, ordinary_context, planning_prior
from followup24.stage_c import (CHUNK, LIMITS_PER_JOURNAL, device_info, journal_identity, now, patient_bootstrap,
                                read_journal, run_usage, runtime_versions, safe, write_csv)
from rehab_benchmark.environment import DoseEnvironment, stream
from rehab_benchmark.planning import FinitePriorPlanner
from rehab_benchmark.policies import Baseline, exact_oracle
from rehab_benchmark.representations import canonical_hash, render_vector


def load_plan(run_dir):
    return json.loads((run_dir / "stage_d" / "request_plan.restricted.json").read_text())


def contexts(run_dir, plan, episodes, by_key):
    priors = json.loads((run_dir / "priors.restricted.json").read_text())
    ctx = {}
    for it in plan["episodes"]:
        c = ordinary_context(by_key[it["key"]], priors)
        if c["label"] != it["prior_label"]:
            raise ValueError("prior label changed since freeze")
        assert_no_truth(c, episodes[it["key"]], by_key)
        ctx[it["key"]] = c
    for key, digest in plan["system_prompt_sha256"].items():
        agent, label = key.split("/", 1)
        if ix.sha256_text(ix.system_prompt(agent, priors[label])) != digest:
            raise ValueError("system prompt changed since freeze")
    return ctx


def steps_path(run_dir, model_id):
    return run_dir / "stage_d" / f"steps_{safe(model_id)}.jsonl"


def read_steps(path):
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def append_steps(path, rows):
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def build_items(plan):
    return [(it, agent, view) for it in plan["episodes"] for agent in ix.AGENTS for view in ix.VIEWS]


def apply_reply(env, record, reply):
    tax = ix.taxonomy(record, reply)
    if tax is None:
        units = ix.executed_units(record, reply["raw"])
        source = "model"
    else:
        units = int(round(ix.uniform_dose(record) / record.dose_unit))
        source = "fallback_uniform_budget"
    _, _, _, info = env.step({"normalized_dose": units * record.dose_unit})
    if info["executed_units"] != units or not info["valid_action"]:
        raise ValueError("environment did not execute the validated action")
    return tax, source, info


def worker(run_dir: Path, model_id: str, atlas_run: Path, backend=None, job=None, fake=False, hub=None, crash_after_commit=None):
    run_dir = Path(run_dir).resolve()
    plan = load_plan(run_dir)
    episodes, meta = load_atlas(atlas_run)
    by_key = {m["key"]: m for m in meta.to_dict("records")}
    ctx = contexts(run_dir, plan, episodes, by_key)
    job = job or {"job": os.environ.get("LSB_JOBID", "local"), "walltime_hours": float(os.environ.get("F24_WALLTIME_HOURS", "1.5")), "gpus": 1}
    device, runtime = (({}, {}) if fake else (device_info(), runtime_versions()))
    receipt = preflight(run_dir, "stage_d", model_id, device=device, runtime=runtime, journal_usage=run_usage(run_dir),
                        planned_new_attempts=len(plan["ids"]), job=job, fake=fake)
    write_json(run_dir / "stage_d" / f"preflight_{safe(model_id)}.json", {**receipt, "utc": now()})
    if backend is None:
        from followup24.backend import VLLMBackend

        rel = load_release(run_dir)
        manifest = json.loads((run_dir / rel["models"][model_id]["manifest"]).read_text())
        backend = VLLMBackend(Path(hub), model_id, ALLOWED_MODELS[model_id], manifest)
    rel = load_release(run_dir)
    journal = BatchJournal(run_dir / "stage_d" / f"journal_{safe(model_id)}.sqlite",
                           journal_identity(run_dir, model_id, "fake" if fake else "vllm"), plan["ids"],
                           rel["stages"]["stage_d"]["request_plan_sha256"], LIMITS_PER_JOURNAL)
    path = steps_path(run_dir, model_id)
    done = {(r["id"]): r for r in read_steps(path)}
    try:
        write_json(run_dir / "stage_d" / f"backend_identity_{safe(model_id)}.json", backend.identity)
        items = build_items(plan)
        envs = {}
        for it, agent, view in items:
            env = DoseEnvironment(episodes[it["key"]], it["env_seed"], "strict")
            for t in range(16):
                rid = f"d/{it['index']:02d}/{agent}/{view}/{t:02d}"
                if rid not in done:
                    break
                _, _, _, info = env.step({"normalized_dose": done[rid]["executed_units"] * env.observe().dose_unit})
                if abs(info["outcome"] - done[rid]["outcome"]) > 1e-12:
                    raise StopRun("saved trajectory does not replay")
            envs[(it["index"], agent, view)] = env
        for t in range(16):
            batch, meta_rows = [], []
            for it, agent, view in items:
                rid = f"d/{it['index']:02d}/{agent}/{view}/{t:02d}"
                if rid in done:
                    continue
                env = envs[(it["index"], agent, view)]
                if env.observe().visit != t:
                    raise StopRun("trajectory step gap on resume")
                record = env.observe()
                e = episodes[it["key"]]
                tool = ix.tool_output(record, ctx[it["key"]], e.initialization) if agent == "m1_tool" else None
                req = ix.first_request(agent, view, record, ctx[it["key"]], tool, True, e.initialization)
                ix.audit_request(req, record, view, agent, e, ctx[it["key"]], tool)
                batch.append((rid, req))
                meta_rows.append((rid, it, agent, view, record, tool))
            for k in range(0, len(batch), CHUNK):
                replies = journal.dispatch_batch(batch[k:k + CHUNK], backend)
                if crash_after_commit is not None and t == crash_after_commit:
                    raise RuntimeError("injected crash after durable reply commit, before applying actions")
                rows = []
                for (rid, it, agent, view, record, tool), reply in zip(meta_rows[k:k + CHUNK], replies):
                    env = envs[(it["index"], agent, view)]
                    tax, source, info = apply_reply(env, record, reply)
                    rows.append({"id": rid, "episode_index": it["index"], "agent": agent, "view": view, "step": t,
                                 "record_sha256": canonical_hash(record), "raw": reply["raw"], "error": reply["error"],
                                 "taxonomy": tax or "valid", "executed_source": source,
                                 "executed_units": info["executed_units"], "outcome": info["outcome"],
                                 "budget_before": info["budget_before"], "budget_after": info["budget_after"],
                                 "tool_recommended_dose": tool["recommended_normalized_dose_now"] if tool else None,
                                 "input_tokens": reply["input_tokens"], "output_tokens": reply["output_tokens"]})
                append_steps(path, rows)
        write_json(run_dir / "stage_d" / f"worker_done_{safe(model_id)}.json", {"utc": now(), "steps": len(read_steps(path))})
    finally:
        journal.close()


# -------------------------------------------------------------------------------- CPU baselines

def baselines(run_dir: Path, atlas_run: Path):
    run_dir = Path(run_dir).resolve()
    plan = load_plan(run_dir)
    episodes, meta = load_atlas(atlas_run)
    by_key = {m["key"]: m for m in meta.to_dict("records")}
    ctx = contexts(run_dir, plan, episodes, by_key)
    rows = []
    for it in plan["episodes"]:
        e = episodes[it["key"]]
        for pol in ("uniform_budget", "balanced_front", "m1_mpc_corrected_prior", "privileged_oracle"):
            env = DoseEnvironment(e, it["env_seed"], "strict")
            if pol == "m1_mpc_corrected_prior":
                policy = FinitePriorPlanner("posterior_unknown_schedule", planning_prior(ctx[it["key"]], e.initialization))
            elif pol == "privileged_oracle":
                policy = Baseline(pol, stream(it["env_seed"], e.key, "unused"), 0.0, exact_oracle(e)[0])
            else:
                policy = Baseline(pol, stream(it["env_seed"], e.key, pol), 0.0)
            units, outcomes = [], []
            while not env.terminated:
                _, _, _, info = env.step(policy.act(render_vector(env.observe()), "vector"))
                units.append(info["executed_units"])
                outcomes.append(info["outcome"])
            rows.append({"episode_index": it["index"], "policy": pol, "units": units, "outcomes": outcomes})
    with gzip.open(run_dir / "stage_d" / "cpu_baselines.restricted.jsonl.gz", "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(json.dumps({"baseline_trajectories": len(rows)}))


# -------------------------------------------------------------------------------- scoring

def trajectories(run_dir, model_id, atlas_run):
    plan = load_plan(run_dir)
    episodes, _ = load_atlas(atlas_run)
    steps = read_steps(steps_path(run_dir, model_id))
    by = {}
    for r in steps:
        by.setdefault((r["episode_index"], r["agent"], r["view"]), []).append(r)
    trajs = []
    for it in plan["episodes"]:
        for agent in ix.AGENTS:
            for view in ix.VIEWS:
                rows = sorted(by.get((it["index"], agent, view), []), key=lambda r: r["step"])
                trajs.append({"it": it, "system": f"llm/{agent}/{view}", "units": [r["executed_units"] for r in rows],
                              "outcomes": [r["outcome"] for r in rows], "rows": rows})
    base = [json.loads(l) for l in gzip.open(run_dir / "stage_d" / "cpu_baselines.restricted.jsonl.gz", "rt")]
    items = {it["index"]: it for it in plan["episodes"]}
    for b in base:
        trajs.append({"it": items[b["episode_index"]], "system": f"cpu/{b['policy']}", "units": b["units"],
                      "outcomes": b["outcomes"], "rows": []})
    return plan, episodes, trajs


def replay_trajectory(e, seed, rows, reply_rows):
    """Re-simulate an LLM trajectory from saved journal replies only (no step file values used for actions)."""
    env = DoseEnvironment(e, seed, "strict")
    for t, r in enumerate(rows):
        record = env.observe()
        if canonical_hash(record) != r["record_sha256"]:
            return False
        reply = reply_rows[r["id"]]
        _, _, info = apply_reply(env, record, reply)
        if info["executed_units"] != r["executed_units"] or abs(info["outcome"] - r["outcome"]) > 1e-12:
            return False
    return True


def score(run_dir: Path, atlas_run: Path, model_id: str, report: Path | None = None):
    run_dir = Path(run_dir).resolve()
    plan, episodes, trajs = trajectories(run_dir, model_id, atlas_run)
    journal_rows, _ = read_journal(run_dir / "stage_d" / f"journal_{safe(model_id)}.sqlite")
    replies = {i: r["reply"] for i, r in journal_rows.items() if r["state"] == "response_saved"}
    uncertain = [i for i, r in journal_rows.items() if r["state"] != "response_saved"]
    oracles, per = {}, []
    replay_ok, complete = True, True
    noise = {}
    for tr in trajs:
        it = tr["it"]
        e = episodes[it["key"]]
        orc = oracles.setdefault(it["key"], Oracle(e))
        T = len(e.gaps)
        if len(tr["units"]) != T:
            complete = False
            continue
        if tr["rows"] and not replay_trajectory(e, it["env_seed"], tr["rows"], replies):
            replay_ok = False
        value = sum(orc.a[t, e.action_units.index(u)] for t, u in enumerate(tr["units"]))
        eu = e.parameters.b + value / T
        realized = float(np.mean(tr["outcomes"]))
        noise.setdefault(it["index"], []).append(realized - eu)
        per.append({"episode_index": it["index"], "patient_cluster": it["patient_cluster"], "split": it["split"],
                    "system": tr["system"], "expected_utility": eu, "regret": (orc.value - value) / T,
                    "realized_utility": realized,
                    "fallback_steps": sum(r["executed_source"] != "model" for r in tr["rows"]) if tr["rows"] else 0,
                    "tool_copy_steps": sum(1 for r in tr["rows"] if r["tool_recommended_dose"] is not None and
                                           abs(r["executed_units"] * e.dose_unit - r["tool_recommended_dose"]) < 1e-9),
                    "input_tokens": sum(r["input_tokens"] for r in tr["rows"]), "output_tokens": sum(r["output_tokens"] for r in tr["rows"])})
    spread = max(max(v) - min(v) for v in noise.values()) if noise else math.nan
    summary = []
    systems = sorted({p["system"] for p in per})
    privileges = {"cpu/uniform_budget": "budget/grid/horizon only", "cpu/balanced_front": "budget/grid/horizon only",
                  "cpu/m1_mpc_corrected_prior": "M1 equations + corrected population prior + gap distribution + exact DP compute",
                  "cpu/privileged_oracle": "PRIVILEGED true parameters and full future schedule",
                  "llm/direct/json": "observation + feasible list", "llm/direct/english": "observation + feasible list",
                  "llm/m1_tool/json": "observation + feasible list + M1 equations + corrected prior + M1 planner output",
                  "llm/m1_tool/english": "observation + feasible list + M1 equations + corrected prior + M1 planner output"}
    for s in systems:
        g = [p for p in per if p["system"] == s]
        mean, lo, hi, npat, n = patient_bootstrap([p["regret"] for p in g], [p["patient_cluster"] for p in g], f"d/{model_id}/regret/{s}")
        summary.append({"model_id": model_id if s.startswith("llm") else "cpu", "system": s, "episodes": n, "patients": npat,
                        "mean_regret": mean, "ci95_lo": lo, "ci95_hi": hi,
                        "mean_expected_utility": float(np.mean([p["expected_utility"] for p in g])),
                        "fallback_step_share": sum(p["fallback_steps"] for p in g) / (16 * n) if s.startswith("llm") else 0.0,
                        "tool_copy_step_share": sum(p["tool_copy_steps"] for p in g) / (16 * n) if "m1_tool" in s else math.nan,
                        "input_tokens": sum(p["input_tokens"] for p in g), "output_tokens": sum(p["output_tokens"] for p in g),
                        "information_and_compute_privileges": privileges.get(s, "")})
    contrasts = []
    for agent in ix.AGENTS:
        j = {p["episode_index"]: p for p in per if p["system"] == f"llm/{agent}/json"}
        en = {p["episode_index"]: p for p in per if p["system"] == f"llm/{agent}/english"}
        common = sorted(set(j) & set(en))
        if common:
            vals = [en[k]["regret"] - j[k]["regret"] for k in common]
            mean, lo, hi, npat, n = patient_bootstrap(vals, [j[k]["patient_cluster"] for k in common], f"d/{model_id}/{agent}/eng_minus_json")
            contrasts.append({"model_id": model_id, "contrast": f"{agent}: english_minus_json_regret", "mean": mean, "ci95_lo": lo,
                              "ci95_hi": hi, "n_patients": npat, "n_episodes": n, "missing_pairs": 32 - n})
        for ref in ("cpu/uniform_budget", "cpu/m1_mpc_corrected_prior"):
            for view in ix.VIEWS:
                a = {p["episode_index"]: p for p in per if p["system"] == f"llm/{agent}/{view}"}
                r = {p["episode_index"]: p for p in per if p["system"] == ref}
                common = sorted(set(a) & set(r))
                if common:
                    vals = [a[k]["regret"] - r[k]["regret"] for k in common]
                    mean, lo, hi, npat, n = patient_bootstrap(vals, [r[k]["patient_cluster"] for k in common], f"d/{model_id}/{agent}/{view}/{ref}")
                    contrasts.append({"model_id": model_id, "contrast": f"llm/{agent}/{view} minus {ref} regret", "mean": mean,
                                      "ci95_lo": lo, "ci95_hi": hi, "n_patients": npat, "n_episodes": n, "missing_pairs": 32 - n})
    out = run_dir / "stage_d"
    write_csv(out / f"episode_metrics_{safe(model_id)}.restricted.csv", per)
    write_csv(out / f"closed_loop_summary_{safe(model_id)}.csv", summary)
    write_csv(out / f"closed_loop_contrasts_{safe(model_id)}.csv", contrasts)
    status = "passed" if (replay_ok and complete and not uncertain and spread <= 1e-9
                          and len(replies) == len(plan["ids"])) else "failed"
    receipt = {"status": status, "utc": now(), "model_id": model_id, "replay_passed": replay_ok, "all_trajectories_complete": complete,
               "uncertain_dispatches": uncertain, "saved_replies": len(replies), "planned": len(plan["ids"]),
               "noise_term_max_spread": spread, "min_regret": min(p["regret"] for p in per) if per else None,
               "journal_sha256": sha256_file(out / f"journal_{safe(model_id)}.sqlite")}
    write_json(out / f"stage_d_integrity_{safe(model_id)}.json", receipt)
    if report:
        shutil.copyfile(out / f"closed_loop_summary_{safe(model_id)}.csv", report / f"closed_loop_summary_{safe(model_id)}.csv")
        shutil.copyfile(out / f"closed_loop_contrasts_{safe(model_id)}.csv", report / f"closed_loop_contrasts_{safe(model_id)}.csv")
        write_json(report / f"stage_d_integrity_{safe(model_id)}.json", receipt)
    print(json.dumps(receipt))
    return receipt


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["worker", "baselines", "score"])
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--atlas-run", type=Path, required=True)
    ap.add_argument("--hub", type=Path)
    ap.add_argument("--model", default="Qwen/Qwen3-8B")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "worker":
        try:
            worker(args.run_dir, args.model, args.atlas_run, hub=args.hub)
        except (ReleaseDenied, StopRun) as exc:
            print(json.dumps({"stopped": type(exc).__name__, "reason": str(exc)}), flush=True)
            os._exit(3)
        os._exit(0)
    elif args.cmd == "baselines":
        baselines(args.run_dir, args.atlas_run)
    else:
        score(args.run_dir, args.atlas_run, args.model, args.report)


if __name__ == "__main__":
    main()
