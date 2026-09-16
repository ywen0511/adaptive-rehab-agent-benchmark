"""Narrow live-release guard for the harness-attribution study (operator-authorized, 2026-09-15).

Same fail-closed design as followup24/live_release.py, with this study's own allowlist, ledger and budgets. The
owner's global execution policy is not modified or bypassed; this is a separate, explicitly recorded path.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

STAGES = ("dev", "fixed_history", "closed_loop")
ALLOWED_MODELS = {
    "Qwen/Qwen3-1.7B": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",
    "Qwen/Qwen3-4B": "1cfa9a7208912126459214e8b04321603b3df60c",
    "Qwen/Qwen3-8B": "b968826d9c46dd6066d109eabc6255188de91218",
    "Qwen/Qwen3-14B": "40c069824f4251a91eefaf281ebe4c544efd3e18",
    "Qwen/Qwen3.5-9B": "c202236235762e1c871ad0ccb60c8ee5ba337b9a",
    "meta-llama/Llama-3.1-8B-Instruct": "0e9e39f249a16976918f6564b8830bc894c89659",
    "google/gemma-3-12b-it": "96b6f1eccf38110c56df3a15bffe176da04bfd80",
    "microsoft/phi-4": "2db69c1c3e91a05d2c64a3185acfbaf36f744e25",
    "HuggingFaceTB/SmolLM3-3B": "a07cc9a04f16550a088caea529712d1d335b0ac1",
}
ALLOWED_HOST_PREFIXES = ("dcwipphhgc172", "dcwipphhgc173", "dcwipphhgc174", "dcwipphhgc175", "dcwipphhgc176",
                         "dcwipphhgc177", "dcwipphhgc213", "dcwipphhgc214", "dcwipphhgc217")
EXCLUDED_DEVICES = {("dcwipphhgc213", "1")}


class ReleaseDenied(RuntimeError):
    pass


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def events(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def study_ledger(run_dir: Path):
    rel = json.loads((Path(run_dir) / "release.json").read_text())
    return Path(rel["repo"]) / "reports/harness_attr" / Path(run_dir).name / "LEDGER.jsonl"


def gpu_hours_used(gpu_ledger: Path, exclude_job=None):
    if not Path(gpu_ledger).exists():
        return 0.0
    starts = {e["job"]: e for e in events(gpu_ledger) if e["event"] == "job_start"}
    ends = {e["job"]: e for e in events(gpu_ledger) if e["event"] == "job_end"}
    used = 0.0
    for job, s in starts.items():
        if job == exclude_job:
            continue
        used += ((ends[job]["epoch"] - s["epoch"]) / 3600 if job in ends else s["walltime_hours"]) * s["gpus"]
    return used


def preflight(run_dir: Path, stage: str, model_id: str, *, device: dict, runtime: dict, usage: tuple,
              planned_new_attempts: int, job: dict, fake: bool = False):
    run_dir = Path(run_dir).resolve()

    def deny(reason):
        raise ReleaseDenied(reason)

    if not (run_dir / "release.json").exists():
        deny("frozen release record missing")
    rel = json.loads((run_dir / "release.json").read_text())
    repo = Path(rel["repo"]).resolve()
    if run_dir.parent != (repo / "outputs" / "runs").resolve() or not run_dir.name.startswith("harness_attr_"):
        deny("run directory outside the bounded study path")
    if stage not in STAGES:
        deny("stage not allowlisted")
    ledger = repo / "reports/harness_attr" / run_dir.name / "LEDGER.jsonl"
    if not ledger.exists():
        deny("study ledger missing")
    started = [e for e in events(ledger) if e.get("event") == "study_started"]
    if not started or not started[-1].get("authority", {}).get("operator_message_verbatim"):
        deny("recorded operator authority missing")
    limits = started[-1]["resource_limits"]
    if model_id not in ALLOWED_MODELS or rel["models"].get(model_id, {}).get("revision") != ALLOWED_MODELS[model_id]:
        deny("model not allowlisted or revision mismatch")
    manifest_path = run_dir / rel["models"][model_id]["manifest"]
    if _sha(manifest_path) != rel["models"][model_id]["manifest_sha256"]:
        deny("frozen model manifest changed")
    manifest = json.loads(manifest_path.read_text())
    if not (manifest["all_shards_present"] and manifest["all_blob_ids_match"]):
        deny("model snapshot incomplete or hub blob identities mismatch")
    plan_path = run_dir / rel["stages"][stage]["request_plan"]
    if _sha(plan_path) != rel["stages"][stage]["request_plan_sha256"]:
        deny("request plan hash mismatch")
    if rel.get("isolation", {}).get("evaluated_agent_receives") != "selected request messages only":
        deny("isolation statement missing")
    if not fake:
        for key, value in rel["runtime"].items():
            if runtime.get(key) != value:
                deny(f"runtime mismatch: {key}")
        host = device.get("host", "")
        visible = str(device.get("cuda_visible_devices", ""))
        if not host.startswith(ALLOWED_HOST_PREFIXES):
            deny("host not authorized")
        if not visible or "," in visible or (host.split(".")[0], visible) in EXCLUDED_DEVICES:
            deny("device must be exactly one authorized GPU")
        if device.get("foreign_compute_processes"):
            deny("assigned GPU is shared with another process")
        if not device.get("lsf_job"):
            deny("not running inside an LSF allocation")
    attempts, tokens = usage
    if attempts + planned_new_attempts > limits["live_attempts"]:
        deny("attempt budget exhausted")
    if tokens > limits["reserved_tokens"]:
        deny("token budget exhausted")
    gl = repo / "reports/harness_attr" / run_dir.name / "GPU_LEDGER.jsonl"
    if gpu_hours_used(gl, exclude_job=job.get("job")) + job.get("walltime_hours", 0) * job.get("gpus", 1) > limits["gpu_allocated_hours"]:
        deny("GPU-hour budget would be exceeded")
    if job.get("walltime_hours", 0) > limits["gpu_per_job_hours"]:
        deny("per-job walltime exceeds limit")
    return {"status": "released", "stage": stage, "model_id": model_id, "revision": ALLOWED_MODELS[model_id],
            "device": device, "runtime": runtime, "usage": list(usage), "job": job, "fake": fake}
