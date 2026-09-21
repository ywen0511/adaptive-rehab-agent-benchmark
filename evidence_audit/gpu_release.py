"""Phase-scoped, fail-closed release gate for the no-charge local GPU evaluations.

This is deliberately separate from the global `configs/execution_policy.json` lock, which stays
closed and is never edited by this phase. A release is granted only when every gate below passes;
any missing field, unknown model, remote endpoint, or absent cost evidence denies the release.

The gate authorises *local* inference against a locally served open-weight model. It cannot and
does not authorise any hosted API, any paid route, or any destination outside the approved host
allowlist.
"""

from __future__ import annotations

import json
import socket
from dataclasses import dataclass, field
from pathlib import Path

# Only the models already evaluated in this study, at their pinned revisions, are eligible.
ELIGIBLE_MODELS = {
    "Qwen/Qwen3.5-9B",
    "meta-llama/Llama-3.1-8B-Instruct",
}
ELIGIBLE_ENVIRONMENTS = {"babyai", "crafter"}
# Hosts the owner's plans name as the assigned institutional allocation.
HOST_ALLOWLIST = {
    "dcwipphhgc172", "dcwipphhgc173", "dcwipphhgc175", "dcwipphhgc176",
    "dcwipphhgc177", "dcwipphhgc213", "dcwipphhgc214",
}
LOCAL_ENDPOINT_PREFIXES = ("http://127.0.0.1:", "http://localhost:")


class ReleaseDenied(RuntimeError):
    """Raised when any gate fails. Never caught inside this module."""


@dataclass
class CostEvidence:
    """What is actually verifiable from inside the cluster about incremental charge."""

    infrastructure: str = ""
    scheduler: str = ""
    chargeback_fields_present: bool | None = None
    external_services_used: list = field(default_factory=list)
    offline_weights: bool | None = None
    owner_instruction: str = ""
    verified_by: str = ""
    limitations: str = ""

    def check(self):
        missing = [k for k in ("infrastructure", "scheduler", "owner_instruction", "verified_by")
                   if not getattr(self, k)]
        if missing:
            raise ReleaseDenied(f"cost evidence incomplete: missing {missing}")
        if self.chargeback_fields_present is None:
            raise ReleaseDenied("cost evidence must state whether the scheduler exposes "
                                "chargeback fields")
        if self.chargeback_fields_present:
            raise ReleaseDenied("scheduler reports chargeback fields; incremental cost is not "
                                "established as zero")
        if self.external_services_used:
            raise ReleaseDenied(f"external services would be used: {self.external_services_used}")
        if not self.offline_weights:
            raise ReleaseDenied("weights must be served from the local offline cache")
        return True


def check_release(request: dict, policy_path: Path | None = None) -> dict:
    """Validate one GPU evaluation request. Returns the granted release or raises ReleaseDenied."""
    for key in ("model_id", "environment", "host", "endpoint", "purpose", "episodes",
                "cost_evidence"):
        if key not in request:
            raise ReleaseDenied(f"release request missing required field: {key}")

    # The global lock must remain closed; this phase never flips it.
    if policy_path and Path(policy_path).exists():
        pol = json.loads(Path(policy_path).read_text())
        for flag in ("live_model_calls", "gpu_execution", "uploads", "paid_api_fallback"):
            if pol.get(flag):
                raise ReleaseDenied(f"global execution policy has {flag}=true; this phase requires "
                                    "the global lock to stay closed and uses a scoped release")

    if request["model_id"] not in ELIGIBLE_MODELS:
        raise ReleaseDenied(f"model not eligible for this phase: {request['model_id']}")
    if request["environment"] not in ELIGIBLE_ENVIRONMENTS:
        raise ReleaseDenied(f"environment not eligible: {request['environment']}")

    host = str(request["host"]).split(".")[0]
    if host not in HOST_ALLOWLIST:
        raise ReleaseDenied(f"host not in the assigned allocation: {host}")

    endpoint = str(request["endpoint"])
    if not endpoint.startswith(LOCAL_ENDPOINT_PREFIXES):
        raise ReleaseDenied(f"endpoint is not local loopback: {endpoint}")

    ev = request["cost_evidence"]
    ev = ev if isinstance(ev, CostEvidence) else CostEvidence(**ev)
    ev.check()

    if int(request["episodes"]) <= 0:
        raise ReleaseDenied("episode count must be positive")
    if not str(request["purpose"]).strip():
        raise ReleaseDenied("a scientific purpose is required")

    return {
        "granted": True,
        "model_id": request["model_id"],
        "environment": request["environment"],
        "host": host,
        "endpoint": endpoint,
        "episodes": int(request["episodes"]),
        "purpose": request["purpose"],
        "granted_on": socket.gethostname(),
        "scope": ("local open-weight inference on the assigned institutional GPU; no hosted API, "
                  "no paid route, no upload"),
    }
