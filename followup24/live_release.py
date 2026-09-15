"""Narrow phase-specific live release for followup24 Stages C/D (plan section 1, "Live preflight").

The owner's global execution policy (`configs/execution_policy.json`, `require_operation`) is NOT modified,
monkey-patched or called around. This module is the only release path for the four fixed stages below. It
must pass before any model import, device probe by the engine, or dispatch, and it fails closed on any
missing, false or mismatched evidence:

1. owner instruction + plan SHA-256 recorded in the original run ledger;
2. operator zero-incremental-charge confirmation recorded there (never self-attested);
3. a recorded authority for this continuation in the current run ledger;
4. exact device/allocation, model ID + revision + full file SHA-256 manifest, runtime versions, request-plan
   hash, isolation statement, remaining attempt/token/GPU-hour budgets and prerequisite receipts;
5. only allowlisted model IDs, fixed stages and paths inside this run's restricted directory.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

STAGES = ("dev", "stage_c", "repeat", "stage_d", "stage_cx")
ALLOWED_MODELS = {"Qwen/Qwen3-8B": "b968826d9c46dd6066d109eabc6255188de91218",
                  "meta-llama/Llama-3.1-8B-Instruct": "0e9e39f249a16976918f6564b8830bc894c89659"}
ALLOWED_HOST_PREFIXES = ("dcwipphhgc213", "dcwipphhgc214", "dcwipphhgc217", "dcwipphhgc172", "dcwipphhgc173",
                         "dcwipphhgc174", "dcwipphhgc175", "dcwipphhgc176", "dcwipphhgc177")
EXCLUDED_DEVICES = {("dcwipphhgc213", "1")}
PLAN_SHA256 = "73f75ffd4feab5342cb0b45c29a7377eb01fc873c65ff702b2eef2039639330a"


class ReleaseDenied(RuntimeError):
    pass


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _events(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def load_release(run_dir: Path):
    """release.json merged with every amendment whose SHA-256 is recorded in this run's ledger (in order).
    An amendment file that is unrecorded or changed after recording is refused."""
    run_dir = Path(run_dir).resolve()
    rel = json.loads((run_dir / "release.json").read_text())
    repo = Path(rel["repo"]).resolve()
    ledger = repo / "reports" / "followup24" / run_dir.name / "LEDGER.jsonl"
    recorded = [e for e in _events(ledger) if e.get("event") == "release_amendment"] if ledger.exists() else []
    present = sorted(p.name for p in run_dir.glob("release_amendment_*.json"))
    if sorted(e["file"] for e in recorded) != present:
        raise ReleaseDenied("release amendment files and ledger records disagree")
    rel["amendments"] = []
    for e in recorded:
        path = run_dir / e["file"]
        if _sha(path) != e["sha256"]:
            raise ReleaseDenied("release amendment changed after it was recorded")
        amend = json.loads(path.read_text())
        for key in ("models", "stages", "receipts"):
            overlap = set(rel.get(key, {})) & set(amend.get(key, {}))
            if overlap:
                raise ReleaseDenied(f"amendment may only add entries, not replace: {sorted(overlap)}")
            rel.setdefault(key, {}).update(amend.get(key, {}))
        rel["amendments"].append({"file": e["file"], "sha256": e["sha256"], "label": amend.get("label")})
    return rel


def gpu_hours_used(gpu_ledger: Path, exclude_job=None):
    if not gpu_ledger.exists():
        return 0.0
    starts, ends = {}, {}
    for e in _events(gpu_ledger):
        (starts if e["event"] == "job_start" else ends)[e["job"]] = e
    used = 0.0
    for job, s in starts.items():
        if job == exclude_job:
            continue
        if job in ends:
            used += max(0.0, ends[job]["epoch"] - s["epoch"]) / 3600 * s["gpus"]
        else:
            used += s["walltime_hours"] * s["gpus"]  # unfinished reservations count in full
    return used


def preflight(run_dir: Path, stage: str, model_id: str, *, device: dict, runtime: dict, journal_usage: tuple,
              planned_new_attempts: int, job: dict, fake: bool = False):
    run_dir = Path(run_dir).resolve()
    def deny(reason):
        raise ReleaseDenied(reason)

    release_path = run_dir / "release.json"
    if not release_path.exists():
        deny("frozen release record missing")
    rel = load_release(run_dir)
    repo = Path(rel["repo"]).resolve()
    if run_dir.parent != (repo / "outputs" / "runs").resolve() or not run_dir.name.startswith("followup24_v1_"):
        deny("run directory outside the bounded follow-up path")
    if stage not in STAGES:
        deny("stage not allowlisted")
    # 1-2: owner instruction/plan hash and operator confirmation in the original ledger
    if _sha(repo / "NEXT_STEP_PLAN.md") != PLAN_SHA256 or rel.get("plan_sha256") != PLAN_SHA256:
        deny("plan SHA-256 mismatch")
    original = repo / "reports" / "followup24" / rel["original_run_id"] / "LEDGER.jsonl"
    ev = _events(original)
    if not any(e.get("event") == "started" and e.get("plan_sha256") == PLAN_SHA256 and e.get("owner_instruction_record")
               for e in ev):
        deny("owner instruction/plan hash record missing")
    conf = [e for e in ev if e.get("event") == "operator_zero_incremental_charge_confirmation"]
    if not conf or conf[-1].get("self_attested_by_agent") is not False or conf[-1].get("answer") != "Yes, confirmed" \
            or not conf[-1].get("source"):
        deny("operator zero-incremental-charge confirmation missing or self-attested")
    # 3: continuation authority in the current run ledger
    current = repo / "reports" / "followup24" / run_dir.name / "LEDGER.jsonl"
    if not current.exists() or not any(e.get("event") == "started_stage_cd_continuation" and e.get("authority", {}).get("operator_message_verbatim")
                                       for e in _events(current)):
        deny("recorded authority for the Stage C/D continuation missing")
    cur = [e for e in _events(current) if e.get("event") == "started_stage_cd_continuation"][-1]
    # 4: model identity and files
    if model_id not in ALLOWED_MODELS or rel["models"].get(model_id, {}).get("revision") != ALLOWED_MODELS[model_id]:
        deny("model not allowlisted or revision mismatch")
    manifest_path = run_dir / rel["models"][model_id]["manifest"]
    if _sha(manifest_path) != rel["models"][model_id]["manifest_sha256"]:
        deny("frozen model manifest changed")
    manifest = json.loads(manifest_path.read_text())
    if not (manifest["all_shards_present"] and manifest["all_blob_ids_match"]):
        deny("model snapshot incomplete or blob identities mismatch")
    lic = rel["models"][model_id].get("license_verification")
    if lic is not None:
        lic_path = run_dir / lic["path"]
        if not lic_path.exists() or _sha(lic_path) != lic["sha256"]:
            deny("license verification record missing or changed")
        record = json.loads(lic_path.read_text())
        if not (record.get("access_check") == "passed" and record.get("all_local_files_match_hub")
                and not record.get("hub_files_missing_locally") and record.get("license_files", {}).get("LICENSE")
                and record.get("revision") == ALLOWED_MODELS[model_id]):
            deny("license/access/snapshot verification incomplete")
    elif model_id != "Qwen/Qwen3-8B":
        deny("non-primary model requires a recorded license verification")
    if not fake:
        for key, value in rel["runtime"].items():
            if runtime.get(key) != value:
                deny(f"runtime mismatch: {key}")
    # request plan
    plan_path = run_dir / rel["stages"][stage]["request_plan"]
    if _sha(plan_path) != rel["stages"][stage]["request_plan_sha256"]:
        deny("request plan hash mismatch")
    # device / allocation / isolation
    if not fake:
        host = device.get("host", "")
        if not host.startswith(ALLOWED_HOST_PREFIXES):
            deny("host not authorized")
        visible = str(device.get("cuda_visible_devices", ""))
        if not visible or "," in visible or (host.split(".")[0], visible) in EXCLUDED_DEVICES:
            deny("device must be exactly one authorized GPU")
        if device.get("foreign_compute_processes"):
            deny("assigned GPU is shared with another process")
        if not device.get("lsf_job"):
            deny("not running inside an LSF allocation")
    if rel.get("isolation", {}).get("evaluated_agent_receives") != "selected request messages only":
        deny("isolation statement missing")
    # budgets
    attempts, tokens = journal_usage
    limits = cur["resource_limits"]
    if attempts + planned_new_attempts > limits["live_attempts"]:
        deny("attempt budget exhausted")
    if tokens > limits["reserved_tokens"]:
        deny("token budget exhausted")
    gpu_ledger = repo / "reports" / "followup24" / run_dir.name / "GPU_LEDGER.jsonl"
    if gpu_hours_used(gpu_ledger, exclude_job=job.get("job")) + job.get("walltime_hours", 0) * job.get("gpus", 1) > limits["gpu_allocated_hours"]:
        deny("GPU-hour budget would be exceeded")
    if job.get("walltime_hours", 0) > limits["gpu_per_job_hours"]:
        deny("per-job walltime exceeds limit")
    # receipts
    for name, digest in rel["receipts"].items():
        path = repo / name
        if not path.exists() or _sha(path) != digest:
            deny(f"prerequisite receipt missing or changed: {name}")
    safe = model_id.replace("/", "--")
    if stage == "stage_d":
        receipt = run_dir / "stage_c" / f"stage_c_integrity_{safe}.json"
        legacy = run_dir / "stage_c" / "stage_c_integrity.json"
        if not receipt.exists() and legacy.exists() and json.loads(legacy.read_text()).get("model_id") == model_id:
            receipt = legacy
        if not receipt.exists() or json.loads(receipt.read_text()).get("status") != "passed" \
                or json.loads(receipt.read_text()).get("model_id") != model_id:
            deny("Stage C integrity receipt for this model missing or not passed")
    if stage == "stage_cx":
        gate = run_dir / "stage_c" / f"dev_gate_{safe}.json"
        if not gate.exists() or not json.loads(gate.read_text()).get("passed"):
            deny("development formatting gate for this model missing or not passed")
    return {"status": "released", "stage": stage, "model_id": model_id, "revision": ALLOWED_MODELS[model_id],
            "device": device, "runtime": runtime, "journal_usage": list(journal_usage), "job": job,
            "request_plan_sha256": rel["stages"][stage]["request_plan_sha256"], "fake": fake}
