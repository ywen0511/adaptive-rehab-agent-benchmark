#!/usr/bin/env python3
"""GM full-study publication pipeline driver (runs on gc211 under nohup).

Hard rules enforced here: <= 4 GPUs in use by this project at any time (<= 2 per node, because other
users hold GPUs 2-3 on gc174/gc175); nodes dcwipphhgc174/dcwipphhgc175 only; real models and the full
held-out evaluation set only; every job is a self-terminating LSF job (no holds); dead shards are
resubmitted (resume from saved steps); leftover project processes are killed at the end.
"""

import json
import os
import subprocess
import time
from pathlib import Path

S = Path("/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy")
A = S / "runs/20260912T221315Z_atlas_build_1f070f"
C = S / "runs/20260912T222236Z_context_build_0be287"
HUB = Path("/data/rtxw01/nbak/robot_intel/hf_cache/hub")
HOSTS = ("dcwipphhgc175", "dcwipphhgc174")
MAX_GPUS, MAX_PER_HOST = 4, 2
LLM = "llm_direct,llm_pure_icl,llm_tool,llm_retrieval"
STATE = S / "ops/logs/pipeline_v3_state.json"
LSF = ". /lsf/nahpc_wrn/conf/profile.lsf >/dev/null 2>&1; "


def log(msg):
    print(f"[{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}] {msg}", flush=True)


def sh(cmd, timeout=300):
    return subprocess.run(["bash", "-c", LSF + cmd], capture_output=True, text=True, timeout=timeout,
                          stdin=subprocess.DEVNULL).stdout


def llm_exp(tag, run, shards, gpus=1, cond="primary", model="Qwen/Qwen3-8B", extra="", needs_model=None, policies=LLM):
    jobs = []
    for sh_i in range(shards):
        args = (f"fullstudy.runner --atlas-run {A} --context-run {C} --run-dir {S / 'runs' / run} "
                f"--policies {policies} --condition {cond} --shard {sh_i} --num-shards {shards} --seeds 101 "
                f"--workers 10 --backend vllm --model-id {model} --tp {gpus} {extra}")
        jobs.append({"name": f"{tag}_s{sh_i}", "ngpu": gpus, "args": args,
                     "manifest": str(S / "runs" / run / f"manifest_shard{sh_i:02d}.json"), "needs_model": needs_model})
    return jobs


TOK = "--max-input-tokens 12000 --max-model-len 12288"
JOBS = (
    llm_exp("abl_repair_none", "eval_v2_abl_repair_none", 4, extra=f"{TOK} --repair none")
    + llm_exp("abl_constrained", "eval_v2_abl_constrained", 4, extra=f"{TOK} --constrained")
    + llm_exp("abl_repair_generic", "eval_v2_abl_repair_generic", 4, extra=f"{TOK} --repair generic")
    + llm_exp("bb_llama31_8b", "eval_v2_bb_llama31_8b", 4, model="meta-llama/Llama-3.1-8B-Instruct", extra=TOK,
              needs_model="meta-llama/Llama-3.1-8B-Instruct")
    + llm_exp("hh_budget_1_4", "eval_v2_hh_budget_1_4", 4, cond="budget_1_4", extra=TOK)
    + llm_exp("hh_budget_0_6", "eval_v2_hh_budget_0_6", 4, cond="budget_0_6", extra=TOK)
    + llm_exp("bb_qwen3_4b", "eval_v2_bb_qwen3_4b", 2, model="Qwen/Qwen3-4B", extra=TOK)
    + llm_exp("bb_qwen3_1p7b", "eval_v2_bb_qwen3_1p7b", 2, model="Qwen/Qwen3-1.7B", extra=TOK)
    + llm_exp("bb_gemma3_12b", "eval_v2_bb_gemma3_12b", 2, gpus=2, model="google/gemma-3-12b-it", extra=TOK,
              needs_model="google/gemma-3-12b-it")
    + llm_exp("bb_qwen3_14b", "eval_v2_bb_qwen3_14b", 2, gpus=2, model="Qwen/Qwen3-14B", extra=TOK,
              needs_model="Qwen/Qwen3-14B")
    + llm_exp("bb_qwen3_30b_a3b", "eval_v2_bb_qwen3_30b_a3b", 2, gpus=2, model="Qwen/Qwen3-30B-A3B", extra=TOK,
              needs_model="Qwen/Qwen3-30B-A3B")
    + llm_exp("think_qwen3_8b", "eval_v2_think_qwen3_8b", 4, policies="llm_direct,llm_pure_icl",
              extra="--thinking --max-new-tokens 4096 --max-input-tokens 8192 --max-model-len 12288")
    + llm_exp("rob_stationary", "eval_v2_rob_stationary", 4, cond="stationary", extra=TOK)
    + llm_exp("rob_tb_reworded", "eval_v2_rob_tb_reworded", 2, cond="tb_reworded", extra=TOK)
    + llm_exp("rob_tb_distractor", "eval_v2_rob_tb_distractor", 2, cond="tb_distractor", extra=TOK)
    + llm_exp("rob_tb_rounded", "eval_v2_rob_tb_rounded", 4, cond="tb_rounded", extra=TOK)
    + [{"name": "predictive_neural", "ngpu": 1, "args": "fullstudy.predictive --part neural --seeds 101,202,303",
        "manifest": None, "needs_model": None}]
    + llm_exp("bb_phi4", "eval_v2_bb_phi4", 2, gpus=2, model="microsoft/phi-4", extra=TOK, needs_model="microsoft/phi-4")
)


def model_ready(mid):
    if mid is None:
        return True
    root = HUB / ("models--" + mid.replace("/", "--"))
    ref = root / "refs/main"
    if not ref.exists():
        return False
    snap = root / "snapshots" / ref.read_text().strip()
    idx = snap / "model.safetensors.index.json"
    if not (snap / "config.json").exists():
        return False
    if idx.exists():
        shards = set(json.loads(idx.read_text())["weight_map"].values())
        return all((snap / s).exists() for s in shards)
    return any(snap.glob("*.safetensors"))


def project_jobs():
    out = sh('bjobs -u kztrgg -o "jobid job_name:80 stat exec_host:40 gpu_num" -noheader 2>/dev/null')
    jobs = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[1].startswith("rehab_"):
            jobs[parts[1][len("rehab_"):]] = {"id": parts[0], "stat": parts[2], "host": parts[3] if len(parts) > 3 else ""}
    return jobs


def healthy_hosts():
    out = sh("bhosts -w " + " ".join(HOSTS) + " 2>/dev/null")
    ok = set()
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] in ("ok", "closed_Full", "closed_Busy"):
            ok.add(parts[0])
    return ok


def evict_stuck(live, state, healthy):
    """Jobs on a dead node (UNKWN, or PEND pinned to an unhealthy node) are removed so they can resume elsewhere."""
    for name, info in list(live.items()):
        base = name.removesuffix("_retry")
        pinned = state["hosts"].get(base)
        stuck = info["stat"] in ("UNKWN", "ZOMBI") or (info["stat"] == "PEND" and pinned and pinned not in healthy)
        if stuck:
            first = state.setdefault("stuck_since", {}).setdefault(name, time.time())
            if info["stat"] == "PEND" or time.time() - first > 600:
                log(f"evict {name} ({info['stat']} on {pinned}); will resume on a healthy node")
                sh(f"bkill -r {info['id']} 2>&1")
                live.pop(name)
                state["stuck_since"].pop(name, None)
        else:
            state.get("stuck_since", {}).pop(name, None)


def done(job, state):
    if job["manifest"]:
        try:
            return json.loads(Path(job["manifest"]).read_text()).get("status") == "complete_local_unpublished"
        except Exception:  # noqa: BLE001
            return False
    return state.get("finished", {}).get(job["name"], False)


def cleanup_nodes():
    """Kill leftover project processes (fullstudy runners / vLLM engines) on nodes with no project job."""
    running = project_jobs()
    if running:
        return
    for host in HOSTS:
        out = sh(f"timeout 60 ssh -q {host} \"ps -u kztrgg -o pid=,args= | grep -E 'fullstudy|VLLM|EngineCore' | grep -v grep\"")
        for line in out.splitlines():
            pid = line.split()[0]
            log(f"cleanup: killing leftover project process {pid} on {host}: {line[:120]}")
            sh(f"timeout 30 ssh -q {host} kill {pid}")


def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else {"retries": {}, "hosts": {}, "finished": {}, "failed": []}
    log(f"pipeline v3 start with {len(JOBS)} jobs")
    while True:
        live = project_jobs()
        healthy = healthy_hosts()
        evict_stuck(live, state, healthy)
        used = {h: 0 for h in HOSTS}
        for name, info in live.items():
            job = next((j for j in JOBS if j["name"] in (name, name.removesuffix("_retry"))), None)
            ngpu = job["ngpu"] if job else (1 if "llm" in name or "predictive_neural" in name else 0)
            host = state["hosts"].get(name.removesuffix("_retry"))
            if host in used:
                used[host] += ngpu
        pending = False
        for job in JOBS:
            name = job["name"]
            if done(job, state) or name in state["failed"]:
                continue
            pending = True
            if name in live or f"{name}_retry" in live:
                continue
            if name == "predictive_neural" and state["retries"].get(name, 0) >= 1 and name not in live:
                state["finished"][name] = True  # single-shot job; outcome judged from its run manifest in the paper stage
                continue
            if not model_ready(job["needs_model"]) or ("download_models" in live and job["needs_model"]):
                continue
            if state["retries"].get(name, 0) >= 6:
                log(f"GIVING UP {name}")
                state["failed"].append(name)
                continue
            total = sum(used.values())
            host = next((h for h in HOSTS if h in healthy and used[h] + job["ngpu"] <= MAX_PER_HOST), None)
            if host is None or total + job["ngpu"] > MAX_GPUS:
                continue
            attempt = state["retries"].get(name, 0) + 1
            state["retries"][name] = attempt
            state["hosts"][name] = host
            jname = name if attempt == 1 else f"{name}_retry"
            out = sh(f"cd {S} && HOST={host} WALL=48:00 bash ops/submit.sh {jname} {job['ngpu']} {job['args']} 2>&1 | tail -2")
            log(f"submit {jname} attempt={attempt} host={host} ngpu={job['ngpu']} :: {out.strip().splitlines()[0] if out.strip() else ''}")
            used[host] += job["ngpu"]
            STATE.write_text(json.dumps(state, indent=1))
            time.sleep(20)
        STATE.write_text(json.dumps(state, indent=1))
        if not pending:
            break
        time.sleep(120)
    log("STAGE experiments complete; failed=" + json.dumps(state["failed"]))
    out = sh(f"cd {S} && HOST=dcwipphhgc175 CPU_CORES=16 WALL=24:00 bash ops/submit.sh paper_build 0 fullstudy.paper_build 2>&1 | tail -1")
    log(f"submit paper_build :: {out.strip()}")
    time.sleep(120)
    while "paper_build" in project_jobs():
        time.sleep(120)
    cleanup_nodes()
    log("PIPELINE_COMPLETE")


if __name__ == "__main__":
    main()
