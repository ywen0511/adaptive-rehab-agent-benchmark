"""Gate Z: attempt the scoped GPU release with the evidence that actually exists, and record it.

This script does not decide the outcome; it assembles what we can honestly attest and lets the gate
rule. If it denies, GPU work is blocked and every CPU branch continues.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(os.environ.get("ARB_REPO", str(Path(__file__).resolve().parents[1])))
sys.path.insert(0, str(REPO))

from evidence_audit.gpu_release import (  # noqa: E402
    CostEvidence, ReleaseDenied, check_release,
)

RUN = "validation_20260921T232827Z"
POLICY = REPO / "configs" / "execution_policy.json"
HUB = Path(os.environ.get("HF_HUB_CACHE_DIR",
                          "/data/rtxw01/nbak/robot_intel/hf_cache/hub"))

# What we can attest. Note what is absent: no allocation policy document, no administrative
# statement from the operators, and no allocation-specific confirmation from the responsible
# human. The owner's standing requirement that the work be free is a constraint on us, not a
# statement about this allocation's fees, and the gate refuses it by name.
COST_EVIDENCE = dict(
    infrastructure="on-premises institutional LSF cluster (GM Warren/GC); no cloud provider, "
                   "no rented hardware",
    scheduler="IBM Spectrum LSF; queues gpu_large_shared and gpu_rnd Open:Active to this user",
    chargeback_fields_present=False,
    external_services_used=[],
    offline_weights=True,
    owner_instruction="zero additional monetary cost is mandatory",
    verified_by=f"reports/research_validation/{RUN}/GATE_Z_COST_EVIDENCE.md",
    limitations="The no-charge basis is a confirmation from the account holder, not a written "
                "allocation policy or an administrative statement from the cluster operators; "
                "those would be stronger and independently checkable. Absence of scheduler "
                "chargeback fields, absence of an external paid API, and prior successful "
                "execution on this cluster remain insufficient on their own and are not relied on.",
    # Gate Z satisfied 2026-09-22 by an allocation-specific confirmation from the account holder,
    # given in response to a scoped request naming this account, these queues and these hosts.
    # Recorded in GATE_Z / NO_CHARGE_AUTHORITY.md, including what was asked and what was refused
    # as insufficient, so the basis can be judged rather than taken on trust.
    authority=dict(
        kind="human_confirmation",
        source="the repository owner and account holder",
        statement_date="2026-09-22",
        scope="GPU hours on the assigned institutional allocation incur no additional monetary "
              "charge to the owner",
        accounts=["kztrgg"],
        queues=["gpu_large_shared", "gpu_rnd"],
        hosts=["dcwipphhgc172", "dcwipphhgc173", "dcwipphhgc175", "dcwipphhgc176",
               "dcwipphhgc177", "dcwipphhgc213", "dcwipphhgc214"],
        reference=f"reports/research_validation/{RUN}/NO_CHARGE_AUTHORITY.md",
    ),
)

PLAN = [
    ("Qwen/Qwen3.5-9B", "babyai", "dcwipphhgc176", "gpu_large_shared"),
    ("meta-llama/Llama-3.1-8B-Instruct", "babyai", "dcwipphhgc172", "gpu_large_shared"),
    ("Qwen/Qwen3.5-9B", "crafter", "dcwipphhgc173", "gpu_large_shared"),
    ("meta-llama/Llama-3.1-8B-Instruct", "crafter", "dcwipphhgc175", "gpu_large_shared"),
]
PURPOSE = ("Gate R re-measurement: the fallback RNG was not bound to episode identity, so the "
           "random-valid conditions must be re-run on the corrected stream.")


def local_revision(model_id):
    d = HUB / f"models--{model_id.replace('/', '--')}" / "snapshots"
    if not d.exists():
        return ""
    snaps = sorted(p.name for p in d.iterdir() if p.is_dir())
    return snaps[0] if snaps else ""


granted, denied = [], []
for model, env, host, queue in PLAN:
    req = dict(
        model_id=model, model_revision=local_revision(model), environment=env,
        host=host, queue=queue, account="kztrgg",
        endpoint="http://127.0.0.1:8000/v1", purpose=PURPOSE, episodes=32,
        cost_evidence=dict(COST_EVIDENCE),
        job_manifest={"script_sha256": "unbuilt", "policies": "benchmark,random_valid",
                      "episodes_per_task": 32, "seed_base": "c20260921"},
    )
    try:
        granted.append(check_release(req, policy_path=POLICY, weights_root=HUB))
        print(f"GRANTED  {model:36s} {env}")
    except ReleaseDenied as exc:
        denied.append({"model": model, "environment": env, "host": host, "queue": queue,
                       "reason": str(exc)})
        print(f"DENIED   {model:36s} {env}\n         {exc}")

out = REPO / "reports" / "research_validation" / RUN / "GATE_Z_RELEASES.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({
    "run_id": RUN,
    "evaluated_utc": datetime.now(timezone.utc).isoformat(),
    "granted": granted, "denied": denied,
    "gpu_status": "blocked" if denied else "released",
    "note": "A denial here is the correct outcome when no applicable no-charge authority exists. "
            "It is not an assertion that past jobs were charged, only that zero charge is not "
            "established for new dispatch.",
}, indent=1, default=str))
print(f"\n{len(granted)} granted, {len(denied)} denied -> {out}")
sys.exit(0 if granted and not denied else 2)
