"""Build and gate the Section 6 GPU release requests. Writes RELEASES.json only if all are granted.

Nothing is submitted unless every request passes `evidence_audit.gpu_release.check_release`, which
fails closed: it re-reads configs/execution_policy.json and refuses if the global lock was opened,
if the model or environment is outside this phase's scope, if the host is outside the assigned
allocation, if the endpoint is not loopback, or if the recorded cost evidence is incomplete.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path("/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark")
sys.path.insert(0, str(REPO))

from evidence_audit.gpu_release import ReleaseDenied, check_release  # noqa: E402

RUN = "completion_20260921T035501Z"
POLICY = REPO / "configs" / "execution_policy.json"

COST_EVIDENCE = {
    "infrastructure": "on-premises institutional LSF cluster (GM Warren/GC); no cloud provider, "
                      "no rented hardware",
    "scheduler": "IBM Spectrum LSF; queues gpu_large_shared and gpu_rnd, Open:Active to this user",
    "chargeback_fields_present": False,
    "external_services_used": [],
    "offline_weights": True,
    "owner_instruction": "PROMPT_RESEARCH_COMPLETION.md s1: fresh evaluations on verified "
                         "no-charge local/institutional GPUs are authorized; fixing per-episode "
                         "seeds and rerunning paired public-environment conditions is in scope",
    "verified_by": f"reports/research_completion/{RUN}/GPU_COST_EVIDENCE.md",
    "limitations": "Internal inspection cannot prove an institution's accounting policy. What is "
                   "established is that no EXTERNAL monetary charge can arise: no paid service is "
                   "contacted, no weights are downloaded, no cloud resource is rented.",
}

# host is assigned at submit time; these are the allocation members this phase may use.
PLAN = [
    # model, environment, episodes-per-task, policies, host
    ("Qwen/Qwen3.5-9B", "babyai", 32, "benchmark,random_valid,expert", "dcwipphhgc176"),
    ("meta-llama/Llama-3.1-8B-Instruct", "babyai", 32, "benchmark,random_valid,expert",
     "dcwipphhgc172"),
    ("Qwen/Qwen3.5-9B", "crafter", 32, "benchmark,random_valid", "dcwipphhgc173"),
    ("meta-llama/Llama-3.1-8B-Instruct", "crafter", 32, "benchmark,random_valid",
     "dcwipphhgc175"),
]

PURPOSE = ("Section 6 of the completion prompt: the reviewed public-environment comparisons "
           "evaluated every episode at one fixed environment seed, so conditions observed a "
           "single world per task and were not paired. Re-measure the affected comparisons on "
           "per-episode-seeded, paired worlds so the reported intervals describe variation "
           "across worlds.")

granted, denied = [], []
for model, env, episodes, policies, host in PLAN:
    req = {
        "model_id": model,
        "environment": env,
        "host": host,
        "endpoint": "http://127.0.0.1:8000/v1",  # the job binds a random loopback port
        "purpose": PURPOSE,
        "episodes": episodes,
        "cost_evidence": dict(COST_EVIDENCE),
    }
    try:
        rel = check_release(req, policy_path=POLICY)
        rel["policies"] = policies
        rel["episodes_per_task"] = episodes
        granted.append(rel)
        print(f"GRANTED  {model:36s} {env:8s} {policies}")
    except ReleaseDenied as exc:
        denied.append({"request": {k: v for k, v in req.items() if k != "cost_evidence"},
                       "reason": str(exc)})
        print(f"DENIED   {model:36s} {env:8s} {exc}")

out = REPO / "reports" / "research_completion" / RUN / "RELEASES.json"
out.write_text(json.dumps({"granted": granted, "denied": denied}, indent=2, default=str))
print(f"\n{len(granted)} granted, {len(denied)} denied -> {out}")
if denied or not granted:
    sys.exit(1)

# The queue the submitter consumes; written only when every request was granted.
q = REPO / "outputs" / "runs" / "harness_attr_20260916T034836Z" / "queues" / "seeded_paired.queue"
q.parent.mkdir(parents=True, exist_ok=True)
q.write_text("".join(
    f"{g['model_id']}|{g['environment']}|{g['policies']}|{g['episodes_per_task']}|null|3|0\n"
    for g in granted))
print(f"queue written -> {q}")
print(q.read_text())
