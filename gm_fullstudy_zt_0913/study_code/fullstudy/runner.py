"""Tier A lockstep evaluation runner: baselines, m1_mpc, vector_rl and LLM agents.

Every (episode, seed) pair shares the owner's counter-based noise tapes across policies and
representations. Rows and raw LLM calls are written per step before the next step starts; a
restarted shard replays saved executed actions (verifying outcomes) and continues.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import multiprocessing as mp

from .agents import (
    LLM_POLICIES,
    Retriever,
    check_action,
    feasible_doses,
    messages_for,
    observation_content,
    repair_messages,
    tool_output,
    uniform_dose,
)
from .atlas_build import load_atlas
from .common import dumps, file_inventory, json_hash, provenance, read_jsonl, utc_now, write_json
from .priors import context_for, planning_prior
from rehab_benchmark.environment import DoseEnvironment, stream  # noqa: E402
from rehab_benchmark.policies import POLICIES as BASELINES  # noqa: E402
from rehab_benchmark.policies import Baseline, exact_oracle  # noqa: E402
from rehab_benchmark.representations import canonical_hash, decode, render  # noqa: E402

OWNER_REP = {"vector": "vector", "language": "language_track_a"}
MAX_STEPS = 32
# CPU-only Phase-8 sensitivities (non-LLM policies). Noise keys are unchanged, so every variant is
# paired with the primary rollout of the same (episode, seed).
SENSITIVITIES = ("budget_0_6", "budget_1_4", "grid_coarse", "grid_fine", "horizon_32",
                 "no_direct_effect", "population_only")


def variant_episodes(condition, atlas_run):
    """Episodes for the requested condition, keyed like the primary build."""
    from .atlas_build import BASE, build_episodes

    episodes, meta = load_atlas(atlas_run)
    if condition in ("primary", "tb_reworded", "tb_rounded", "tb_distractor"):
        return episodes, meta
    if condition == "stationary":
        return [replace(e, initialization="stationary_ou") for e in episodes], meta
    if condition in ("budget_0_6", "budget_1_4"):
        mult = 0.6 if condition == "budget_0_6" else 1.4
        out = []
        for e in episodes:
            b = round(e.budget_units * mult)
            b = min(max(b, len(e.gaps) * e.action_units[0]), len(e.gaps) * e.action_units[-1])
            out.append(replace(e, budget_units=b))
        return out, meta
    if condition in ("grid_coarse", "grid_fine", "horizon_32"):
        base = dict(BASE)
        if condition == "grid_coarse":
            base["quantiles"] = [0.1, 0.5, 0.9]
        elif condition == "grid_fine":
            base["quantiles"] = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
        else:
            base["horizon"], base["history_length"] = 32, 32
        variant, vmeta, _ = build_episodes(base)
        by_key = {e.key: e for e in variant}
        return [by_key[e.key] for e in episodes], meta
    if condition == "no_direct_effect":
        return [replace(e, parameters=replace(e.parameters, D=0.0)) for e in episodes], meta
    if condition == "population_only":
        import math

        import pandas as pd

        from rehab_benchmark.data import S33

        reg = pd.read_csv(S33 / "atlas_fit_registry.csv")
        g = reg[(reg.seed == 101) & (reg.fit_scope == "descriptive_all")].iloc[0]
        pop = {"b": math.exp(g.mu_log_b), "D": math.exp(g.mu_log_D), "kappa": math.exp(g.mu_log_kappa),
               "tau": math.exp(g.mu_log_tau)}
        return [replace(e, parameters=replace(e.parameters, **pop)) for e in episodes], meta
    raise ValueError(f"Unknown condition {condition}")

# ----------------------------------------------------------------------------- CPU pool workers
_W: dict = {}


def _init_worker(atlas_run, context_run, condition="primary"):
    episodes, meta = variant_episodes(condition, atlas_run)
    _W["ep"] = {e.key: e for e in episodes}
    _W["meta"] = {m["key"]: m for m in meta}
    _W["priors"] = json.loads((Path(context_run) / "priors.json").read_text())
    _W["cache"] = {}


def _prior(key, initialization):
    ck = (key, initialization)
    if ck not in _W["cache"]:
        ctx = context_for(_W["ep"][key], _W["meta"][key], _W["priors"])
        _W["cache"][ck] = planning_prior(ctx, initialization)
    return _W["cache"][ck]


def _mpc_task(args):
    key, record, owner_rep, initialization = args
    from rehab_benchmark.planning import FinitePriorPlanner

    planner = FinitePriorPlanner("posterior_unknown_schedule", _prior(key, initialization))
    try:
        action = planner.act(render(record, owner_rep), owner_rep)
        return json.dumps(action, sort_keys=True), planner.diagnostics, None
    except Exception as error:  # noqa: BLE001 - measured policy failure
        return json.dumps({"policy_error": type(error).__name__}), {}, type(error).__name__


def _tool_task(args):
    key, record, initialization = args
    return tool_output(record, _prior(key, initialization))


def shard_of(key, n):
    return int(hashlib.sha256(key.encode()).hexdigest(), 16) % n


# ----------------------------------------------------------------------------- runner
class Shard:
    def __init__(self, args):
        self.args = args
        self.run_dir = Path(args.run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.condition = args.condition
        self.init = "stationary_ou" if args.condition == "stationary" else "deterministic"
        if self.condition in ("grid_fine", "no_direct_effect", "population_only") and set(args.policies) & set(LLM_POLICIES):
            raise ValueError("LLM agents run only on primary, stationary, Track-B and budget/horizon real-data conditions")
        episodes, meta = variant_episodes(self.condition, args.atlas_run)
        self.meta = {m["key"]: m for m in meta}
        self.priors = json.loads((Path(args.context_run) / "priors.json").read_text())
        ctx_summary = json.loads((Path(args.context_run) / "summary.json").read_text())
        self.threshold = ctx_summary["heuristic_threshold"]
        selected, per_split = [], {}
        for e, m in zip(episodes, meta):
            if m["eval_split"] not in args.splits or shard_of(e.key, args.num_shards) != args.shard:
                continue
            per_split[m["eval_split"]] = per_split.get(m["eval_split"], 0) + 1
            if args.max_episodes_per_split and per_split[m["eval_split"]] > args.max_episodes_per_split:
                continue
            selected.append(e)
        self.episodes = {e.key: e for e in selected}
        from dataclasses import asdict

        write_json(self.run_dir / f"episodes.privileged.shard{args.shard:02d}.json",
                   {"condition": self.condition, "episodes": [asdict(e) for e in selected]}, indent=None)
        self.items = []
        for e in selected:
            for seed in args.seeds:
                for policy in args.policies:
                    for rep in args.representations:
                        if self.condition in ("tb_reworded", "tb_distractor") and rep == "vector":
                            continue
                        self.items.append({"id": f"{e.key}|{seed}|{policy}|{rep}", "key": e.key, "seed": seed,
                                           "policy": policy, "rep": rep, "split": self.meta[e.key]["eval_split"]})
        self.envs = {it["id"]: DoseEnvironment(self.episodes[it["key"]], it["seed"], "fallback") for it in self.items}
        self.baselines = {}
        for it in self.items:
            if it["policy"] in BASELINES:
                e = self.episodes[it["key"]]
                self.baselines[it["id"]] = Baseline(
                    it["policy"], stream(it["seed"], e.key, f"policy:{it['policy']}"), self.threshold,
                    exact_oracle(e)[0] if it["policy"] == "privileged_oracle" else None)
        self.rl = None
        if "vector_rl" in args.policies:
            from .rl import RLPolicy

            selection = json.loads(Path(args.rl_selection).read_text())
            self.rl = RLPolicy(selection["checkpoint_path"])
        self.retriever = None
        if "llm_retrieval" in args.policies:
            with gzip.open(Path(args.context_run) / "corpus.jsonl.gz", "rt") as handle:
                self.retriever = Retriever([json.loads(line) for line in handle])
        self.pool = None
        if any(p in args.policies for p in ("m1_mpc", "llm_tool")):
            self.pool = ProcessPoolExecutor(max_workers=args.workers, mp_context=mp.get_context("spawn"),
                                            initializer=_init_worker,
                                            initargs=(str(args.atlas_run), str(args.context_run), self.condition))
        self.backend = None
        self.contexts = {}

    def llm_backend(self):
        if self.backend is None:
            if self.args.backend == "vllm":
                from .llm_vllm import VLLMBackend

                self.backend = VLLMBackend(model_id=self.args.model_id, max_model_len=self.args.max_model_len,
                                           max_input_tokens=self.args.max_input_tokens,
                                           max_new_tokens=self.args.max_new_tokens, max_num_seqs=512,
                                           max_num_batched_tokens=32768, tensor_parallel_size=self.args.tp,
                                           enable_thinking=self.args.thinking)
            elif self.args.backend == "fake":
                from .llm_vllm import FakeBackend

                def reply(messages):
                    text = messages[1]["content"]
                    return '{"normalized_dose": 0.05}' if "0.05" in text else '{"normalized_dose": 1}'

                self.backend = FakeBackend(reply)
            else:
                raise ValueError("LLM policies need --backend vllm|fake")
        return self.backend

    def context(self, key):
        if key not in self.contexts:
            self.contexts[key] = context_for(self.episodes[key], self.meta[key], self.priors)
        return self.contexts[key]

    # ------------------------------------------------------------------------- resume
    def step_path(self, kind, t):
        return self.run_dir / f"{kind}_shard{self.args.shard:02d}_step{t:02d}.jsonl.gz"

    def resume(self):
        start = 0
        for t in range(MAX_STEPS):
            path = self.step_path("rows", t)
            if not path.exists():
                break
            rows = {r["item_id"]: r for r in read_jsonl(path)}
            for it in self.items:
                env = self.envs[it["id"]]
                if env.terminated:
                    continue
                row = rows[it["id"]]
                record = env.observe()
                if canonical_hash(record) != row["canonical_record_sha256"]:
                    raise ValueError("Resume observation mismatch")
                if it["policy"] in BASELINES:
                    view = render(record, OWNER_REP[it["rep"]])
                    if json.dumps(self.baselines[it["id"]].act(view, OWNER_REP[it["rep"]]), sort_keys=True) != row["raw_executed"]:
                        raise ValueError("Resume baseline action mismatch")
                _, _, _, info = env.step(row["raw_executed"])
                if abs(info["outcome"] - row["outcome"]) > 1e-12:
                    raise ValueError("Resume outcome mismatch")
            start = t + 1
        return start

    # ------------------------------------------------------------------------- one step
    def run_step(self, t):
        active = [it for it in self.items if not self.envs[it["id"]].terminated]
        if not active:
            return False
        records = {it["id"]: self.envs[it["id"]].observe() for it in active}
        decisions = {}
        # baselines (owner decode path for both representations)
        for it in active:
            if it["policy"] in BASELINES:
                view = render(records[it["id"]], OWNER_REP[it["rep"]])
                try:
                    raw = json.dumps(self.baselines[it["id"]].act(view, OWNER_REP[it["rep"]]), sort_keys=True)
                    err = None
                except Exception as error:  # noqa: BLE001
                    raw, err = json.dumps({"policy_error": type(error).__name__}), type(error).__name__
                decisions[it["id"]] = {"raw_executed": raw, "executed_source": "policy", "policy_error": err}
        # m1_mpc
        mpc = [it for it in active if it["policy"] == "m1_mpc"]
        if mpc:
            tasks = [(it["key"], records[it["id"]], OWNER_REP[it["rep"]], self.init) for it in mpc]
            for it, (raw, diag, err) in zip(mpc, self.pool.map(_mpc_task, tasks, chunksize=64)):
                decisions[it["id"]] = {"raw_executed": raw, "executed_source": "policy", "policy_error": err,
                                       "policy_diagnostics": diag}
        # vector_rl (decode the actual view first)
        rl = [it for it in active if it["policy"] == "vector_rl"]
        if rl:
            decoded = [decode(render(records[it["id"]], OWNER_REP[it["rep"]]), OWNER_REP[it["rep"]]) for it in rl]
            for it, action in zip(rl, self.rl.act_records(decoded)):
                decisions[it["id"]] = {"raw_executed": json.dumps(action, sort_keys=True), "executed_source": "policy",
                                       "policy_error": None}
        # LLM agents
        llm = [it for it in active if it["policy"] in LLM_POLICIES]
        calls = []
        if llm:
            decisions.update(self.llm_step(t, llm, records, calls))
        rows = []
        for it in active:
            env, record, d = self.envs[it["id"]], records[it["id"]], decisions[it["id"]]
            _, reward, _, info = env.step(d["raw_executed"])
            if it["policy"] in LLM_POLICIES and not info["valid_action"]:
                raise ValueError("LLM executed action (after repair/fallback) was invalid")
            e = self.episodes[it["key"]]
            rows.append({
                "item_id": it["id"], "condition": self.condition, "split": it["split"], "episode_key": it["key"],
                "patient_cluster": e.patient_cluster, "task_code": e.task_code, "seed": it["seed"],
                "policy_id": it["policy"], "representation": it["rep"], "step": record.visit,
                "horizon": record.horizon, "gap_days": record.gap_days,
                "canonical_record_sha256": canonical_hash(record), **{k: v for k, v in d.items() if k != "raw_executed"},
                "raw_executed": d["raw_executed"], "requested_action": info["requested_action"],
                "executed_action": info["executed_action"], "executed_units": info["executed_units"],
                "env_valid_action": info["valid_action"], "env_fallback_used": info["fallback_used"],
                "env_violation_reason": info["violation_reason"], "outcome": info["outcome"], "reward": reward,
                "budget_before": info["budget_before"], "budget_after": info["budget_after"],
            })
        self.write_atomic(self.step_path("rows", t), rows)
        if calls:
            self.write_atomic(self.step_path("calls", t), calls)
        return True

    def llm_step(self, t, llm, records, calls):
        backend = self.llm_backend()
        tools = {}
        tool_items = [it for it in llm if it["policy"] == "llm_tool"]
        if tool_items:
            tasks = [(it["key"], records[it["id"]], self.init) for it in tool_items]
            for it, out in zip(tool_items, self.pool.map(_tool_task, tasks, chunksize=64)):
                tools[it["id"]] = out
        convs, meta = [], []
        for it in llm:
            record = records[it["id"]]
            obs = observation_content(record, it["rep"], self.condition, it["key"], it["seed"])
            cases = None
            if it["policy"] == "llm_retrieval":
                cases = self.retriever.query(record, task_known=it["split"] in ("known_patient_task", "new_patient"))
            msgs = messages_for(it["policy"], obs, self.context(it["key"]), self.init, tools.get(it["id"]), cases)
            convs.append(msgs)
            meta.append((it, msgs, cases))
        allowed = [feasible_doses(records[it["id"]]) for it, _, _ in meta] if self.args.constrained else None
        first = self.generate_grouped(backend, convs, allowed)

        def verdict(record, res):
            if res["error"] is not None:
                return res["error"]
            if res["answer"] is None:  # thinking mode: reasoning never closed (truncated) -> no committed answer
                return "no_final_answer"
            return check_action(record, res["answer"])[2]

        out, repair_convs, repair_idx = {}, [], []
        for i, ((it, msgs, cases), res) in enumerate(zip(meta, first)):
            record = records[it["id"]]
            reason = verdict(record, res)
            out[it["id"]] = {"reason_first": reason, "res_first": res, "reason_repair": None, "res_repair": None}
            if reason is not None and self.args.repair != "none":
                repair_convs.append(repair_messages(msgs, res["answer"] if res["answer"] is not None else res["raw"],
                                                    reason, record, self.args.repair))
                repair_idx.append(i)
        if repair_convs:
            rep_allowed = [allowed[i] for i in repair_idx] if allowed else None
            for i, res in zip(repair_idx, self.generate_grouped(backend, repair_convs, rep_allowed)):
                it = meta[i][0]
                out[it["id"]].update(reason_repair=verdict(records[it["id"]], res), res_repair=res)
        decisions = {}
        system_seen = set()
        for i, (it, msgs, cases) in enumerate(meta):
            o, record = out[it["id"]], records[it["id"]]
            if o["reason_first"] is None:
                raw, source = o["res_first"]["answer"], "llm_first"
            elif o["res_repair"] is not None and o["reason_repair"] is None:
                raw, source = o["res_repair"]["answer"], "llm_repair"
            else:
                raw, source = json.dumps({"normalized_dose": uniform_dose(record)}), "fallback_uniform_budget"
            f, r = o["res_first"], o["res_repair"]
            decisions[it["id"]] = {
                "raw_executed": raw, "executed_source": source, "policy_error": None,
                "model_id": backend.identity.get("model_id"), "repair_mode": self.args.repair,
                "constrained": bool(self.args.constrained), "thinking": bool(self.args.thinking),
                "raw_first": f["raw"], "answer_first": f["answer"], "reason_first": o["reason_first"],
                "error_first": f["error"], "input_tokens_first": f["input_tokens"],
                "output_tokens_first": f["output_tokens"], "reasoning_chars_first": f.get("reasoning_chars"),
                "finish_first": f["finish_reason"],
                "raw_repair": r["raw"] if r else None, "reason_repair": o["reason_repair"],
                "input_tokens_repair": r["input_tokens"] if r else None,
                "output_tokens_repair": r["output_tokens"] if r else None,
                "batch_latency_seconds": f.get("batch_latency_seconds"),
            }
            system = msgs[0]["content"]
            sys_hash = hashlib.sha256(system.encode()).hexdigest()
            if sys_hash not in system_seen:
                system_seen.add(sys_hash)
            calls.append({
                "item_id": it["id"], "step": t, "policy_id": it["policy"], "representation": it["rep"],
                "condition": self.condition, "system_sha256": sys_hash, "user_content": msgs[1]["content"],
                "first": f, "repair": r, "tool_output": tools.get(it["id"]),
                "retrieved_case_ids": [c["case_id"] for c in cases] if cases else None,
                "backend": backend.identity,
            })
        self.store_system_prompts({hashlib.sha256(m[0]["content"].encode()).hexdigest(): m[0]["content"] for _, m, _ in meta})
        return decisions

    @staticmethod
    def generate_grouped(backend, convs, allowed=None):
        """Dispatch in prefix-sorted order (identical system prompts adjacent) for prefix-cache reuse on
        40GB KV budgets; results are returned in the caller's original order. Prompts are unchanged."""
        order = sorted(range(len(convs)), key=lambda i: tuple(m["content"] for m in convs[i]))
        results = backend.generate([convs[i] for i in order], [allowed[i] for i in order] if allowed else None)
        out = [None] * len(convs)
        for pos, i in enumerate(order):
            out[i] = results[pos]
        return out

    def store_system_prompts(self, prompts):
        path = self.run_dir / f"system_prompts_shard{self.args.shard:02d}.jsonl"
        known = {r["sha256"] for r in read_jsonl(path)} if path.exists() else set()
        new = [{"sha256": h, "text": text} for h, text in prompts.items() if h not in known]
        if new:
            with path.open("a") as handle:
                for row in new:
                    handle.write(dumps(row) + "\n")

    @staticmethod
    def write_atomic(path, rows):
        tmp = path.with_name(path.name + ".tmp")
        with gzip.open(tmp, "wt") as handle:
            for row in rows:
                handle.write(json.dumps(row, sort_keys=True, allow_nan=False, default=float) + "\n")
        tmp.replace(path)

    def run(self):
        manifest_path = self.run_dir / f"manifest_shard{self.args.shard:02d}.json"
        manifest = {"artifact_type": "gm_fullstudy_eval_shard_v1", "status": "running", "args": vars(self.args) | {
            "atlas_run": str(self.args.atlas_run), "context_run": str(self.args.context_run),
            "run_dir": str(self.args.run_dir), "rl_selection": str(self.args.rl_selection)},
            "items": len(self.items), "episodes": len(self.episodes), "started_utc": utc_now()}
        write_json(manifest_path, manifest)
        write_json(self.run_dir / f"provenance_shard{self.args.shard:02d}.json", provenance())
        clock = time.monotonic()
        try:
            start = self.resume()
            manifest["resumed_from_step"] = start
            for t in range(start, MAX_STEPS):
                s0 = time.monotonic()
                if not self.run_step(t):
                    break
                print(f"shard {self.args.shard} step {t} items {sum(not e.terminated for e in self.envs.values())} "
                      f"dt {time.monotonic()-s0:.1f}s", flush=True)
            if not all(e.terminated for e in self.envs.values()):
                raise ValueError("Unterminated environments at end of run")
            manifest.update(status="complete_local_unpublished")
        except BaseException as error:
            manifest.update(status="failed", failure_type=type(error).__name__, failure=str(error)[:800])
            raise
        finally:
            manifest.update(completed_utc=utc_now(), elapsed_seconds=time.monotonic() - clock,
                            backend=self.backend.identity if self.backend else None,
                            rl=self.rl.identity if self.rl else None)
            write_json(manifest_path, manifest)
            if self.pool:
                self.pool.shutdown(cancel_futures=True)


def parse(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--atlas-run", type=Path, required=True)
    p.add_argument("--context-run", type=Path, required=True)
    p.add_argument("--rl-selection", type=Path, default=None)
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--policies", type=lambda s: s.split(","), required=True)
    p.add_argument("--splits", type=lambda s: s.split(","),
                   default=["known_patient_task", "new_patient", "new_task", "new_patient_new_task"])
    p.add_argument("--seeds", type=lambda s: [int(x) for x in s.split(",")], default=[101, 202, 303])
    p.add_argument("--representations", type=lambda s: s.split(","), default=["vector", "language"])
    p.add_argument("--condition", default="primary")
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--num-shards", type=int, default=1)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--backend", default="none")
    p.add_argument("--max-episodes-per-split", type=int, default=0)
    p.add_argument("--max-input-tokens", type=int, default=12000)
    p.add_argument("--max-model-len", type=int, default=12288)
    p.add_argument("--max-new-tokens", type=int, default=256)
    p.add_argument("--model-id", default="Qwen/Qwen3-8B")
    p.add_argument("--tp", type=int, default=1)
    p.add_argument("--thinking", action="store_true")
    p.add_argument("--repair", choices=["feasible_list", "generic", "none"], default="feasible_list")
    p.add_argument("--constrained", action="store_true")
    return p.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    Shard(args).run()
    print("RUNNER_SHARD_DONE", args.run_dir, args.shard, flush=True)
    return 0


if __name__ == "__main__":
    code = 1
    try:
        code = main()
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(code)
