"""Scoped, fail-closed release gate for GPU evaluation.

The previous version accepted "the scheduler exposes no chargeback fields" as evidence that a job
is free. It is not. A scheduler that does not show you a price is not a scheduler that has told you
the price is zero, and an absence of visible accounting is exactly what an unverified allocation
also looks like. This version requires a positive, *applicable* statement of no charge from
something entitled to make it, and refuses otherwise.

What counts (§3 of the validation prompt):
  - an allocation or account policy that covers this account and queue, or
  - an administrative statement from the operators of the allocation, or
  - an explicit allocation-specific confirmation from the responsible human.

What does not count, and is rejected with a named reason:
  - "no chargeback fields are exposed to this user";
  - the owner's general instruction that the work must be free;
  - prior access to, or prior successful execution on, the same cluster;
  - the absence of an external paid API in the execution path.

The last one matters most: "no external service is billed" is a statement about vendors, not about
whether the owner's institution books a cost for the hours. The two were conflated before.
"""

from __future__ import annotations

import ipaddress
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

ELIGIBLE_MODELS = {
    "Qwen/Qwen3.5-9B",
    "meta-llama/Llama-3.1-8B-Instruct",
}
ELIGIBLE_ENVIRONMENTS = {"babyai", "crafter"}

# The allocation this study may use. gc219-222 (B200 / gpu_xlg) are deliberately absent.
HOST_ALLOWLIST = {
    "dcwipphhgc172", "dcwipphhgc173", "dcwipphhgc175", "dcwipphhgc176",
    "dcwipphhgc177", "dcwipphhgc213", "dcwipphhgc214",
}
QUEUE_ALLOWLIST = {"gpu_large_shared", "gpu_rnd"}

# Positive evidence kinds. Anything else is refused by name rather than ignored.
ACCEPTED_AUTHORITY_KINDS = {
    "allocation_policy",          # a written policy covering this account/queue
    "administrative_statement",   # from the operators of the allocation
    "human_confirmation",         # allocation-specific, from the responsible human
}
REJECTED_AUTHORITY_KINDS = {
    "absent_chargeback_fields": "the scheduler exposing no chargeback fields is not a statement "
                                "that the allocation is free",
    "owner_general_instruction": "the owner's standing requirement that work be free is a "
                                 "constraint on us, not a confirmation of an allocation's fees",
    "prior_cluster_access": "prior access to the cluster does not establish its billing",
    "prior_execution": "previous jobs having run does not establish that they were free",
    "no_external_api": "absence of an external paid API says nothing about institutional charges",
}

MAX_EVIDENCE_AGE_DAYS = 365


class ReleaseDenied(RuntimeError):
    """The release was refused. The message names the specific failing condition."""


@dataclass
class NoChargeAuthority:
    """A positive statement that this allocation incurs no additional monetary charge."""

    kind: str = ""
    source: str = ""            # who said it (role or document, not a personal identifier)
    statement_date: str = ""    # ISO date
    scope: str = ""             # what it covers, in words
    accounts: list = field(default_factory=list)
    queues: list = field(default_factory=list)
    hosts: list = field(default_factory=list)
    reference: str = ""         # where the original is kept (private staging path or ticket id)

    def check(self, *, account: str, queue: str, host: str):
        if not self.kind:
            raise ReleaseDenied(
                "no no-charge authority supplied: this gate requires a positive, applicable "
                "statement that the allocation is free, not the absence of contrary evidence")
        if self.kind in REJECTED_AUTHORITY_KINDS:
            raise ReleaseDenied(
                f"no-charge authority kind '{self.kind}' is not acceptable: "
                f"{REJECTED_AUTHORITY_KINDS[self.kind]}")
        if self.kind not in ACCEPTED_AUTHORITY_KINDS:
            raise ReleaseDenied(f"unknown no-charge authority kind: {self.kind!r}")
        for f in ("source", "statement_date", "scope", "reference"):
            if not getattr(self, f):
                raise ReleaseDenied(f"no-charge authority is missing required field: {f}")
        try:
            when = datetime.strptime(self.statement_date, "%Y-%m-%d").date()
        except ValueError:
            raise ReleaseDenied(
                f"no-charge authority statement_date must be ISO YYYY-MM-DD, got "
                f"{self.statement_date!r}")
        age = (date.today() - when).days
        if age < 0:
            raise ReleaseDenied("no-charge authority is dated in the future")
        if age > MAX_EVIDENCE_AGE_DAYS:
            raise ReleaseDenied(
                f"no-charge authority is {age} days old; re-confirm (limit "
                f"{MAX_EVIDENCE_AGE_DAYS} days)")
        # Applicability: a statement about some other account, queue or machine is not evidence
        # about this one.
        if self.accounts and account not in self.accounts:
            raise ReleaseDenied(
                f"no-charge authority does not cover account {account!r} (covers {self.accounts})")
        if self.queues and queue not in self.queues:
            raise ReleaseDenied(
                f"no-charge authority does not cover queue {queue!r} (covers {self.queues})")
        if self.hosts and host not in self.hosts:
            raise ReleaseDenied(
                f"no-charge authority does not cover host {host!r} (covers {self.hosts})")
        return True


@dataclass
class CostEvidence:
    """Context recorded alongside the authority. On its own it never authorises anything."""

    infrastructure: str = ""
    scheduler: str = ""
    chargeback_fields_present: bool | None = None
    external_services_used: list = field(default_factory=list)
    offline_weights: bool | None = None
    owner_instruction: str = ""
    verified_by: str = ""
    limitations: str = ""
    authority: NoChargeAuthority | None = None

    def check(self, *, account: str, queue: str, host: str):
        missing = [k for k in ("infrastructure", "scheduler", "verified_by")
                   if not getattr(self, k)]
        if missing:
            raise ReleaseDenied(f"cost evidence incomplete: missing {missing}")
        if self.chargeback_fields_present is None:
            raise ReleaseDenied("cost evidence must state whether the scheduler exposes "
                                "chargeback fields")
        if self.chargeback_fields_present:
            raise ReleaseDenied("scheduler reports chargeback fields; this allocation bills")
        if self.external_services_used:
            raise ReleaseDenied(f"external services would be used: {self.external_services_used}")
        if not self.offline_weights:
            raise ReleaseDenied("weights must be served from the local offline cache")
        # The decisive condition, and the one the previous gate lacked entirely.
        authority = self.authority
        if authority is not None and not isinstance(authority, NoChargeAuthority):
            authority = NoChargeAuthority(**authority)
        if authority is None:
            raise ReleaseDenied(
                "no no-charge authority attached: absence of chargeback fields, absence of an "
                "external paid API, and prior execution on this cluster are all insufficient; a "
                "positive applicable statement is required")
        authority.check(account=account, queue=queue, host=host)
        return True


def _local_endpoint(endpoint: str) -> str:
    """Return the parsed host if the endpoint is loopback, else raise.

    Parsed, not prefix-matched. `http://127.0.0.1.evil.example/` starts with "http://127.0.0.1"
    and would have passed the old string test while resolving somewhere else entirely.
    """
    parsed = urlparse(endpoint)
    if parsed.scheme not in ("http", "https"):
        raise ReleaseDenied(f"endpoint scheme must be http(s): {endpoint!r}")
    host = parsed.hostname
    if host is None:
        raise ReleaseDenied(f"endpoint has no host: {endpoint!r}")
    if host == "localhost":
        return host
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        raise ReleaseDenied(f"endpoint host is not a loopback literal: {host!r}")
    if not ip.is_loopback:
        raise ReleaseDenied(f"endpoint host is not loopback: {host!r}")
    return host


_REVISION = re.compile(r"^[0-9a-f]{40}$")


def _check_revision(model_id: str, revision: str, weights_root: Path | None):
    if not revision:
        raise ReleaseDenied(f"model {model_id} has no pinned revision")
    if not _REVISION.match(revision):
        raise ReleaseDenied(
            f"model {model_id} revision {revision!r} is not a 40-character commit hash; "
            "a tag or branch is not a pin")
    if weights_root is not None:
        snap = Path(weights_root) / f"models--{model_id.replace('/', '--')}" / "snapshots" / revision
        if not snap.exists():
            raise ReleaseDenied(
                f"pinned revision {revision} for {model_id} is not present in the local offline "
                f"cache at {snap}; the job would not be running the revision it claims")


def check_release(request: dict, policy_path: Path | None = None,
                  weights_root: Path | None = None) -> dict:
    """Validate one GPU evaluation request. Returns the granted release or raises ReleaseDenied."""
    required = ("model_id", "model_revision", "environment", "host", "queue", "account",
                "endpoint", "purpose", "episodes", "cost_evidence", "job_manifest")
    for key in required:
        if key not in request:
            raise ReleaseDenied(f"release request missing required field: {key}")

    # The global lock must exist, be readable, and remain closed. A missing policy file is a
    # failure, not a pass: the guard was previously strongest when the policy was present and
    # absent exactly when it went missing.
    path = Path(policy_path) if policy_path else None
    if path is None:
        raise ReleaseDenied("no execution policy path supplied; the global lock must be checked")
    if not path.exists():
        raise ReleaseDenied(f"execution policy not found at {path}")
    try:
        pol = json.loads(path.read_text())
    except Exception as exc:
        raise ReleaseDenied(f"execution policy at {path} is unreadable: {exc}")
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
    queue = str(request["queue"])
    if queue not in QUEUE_ALLOWLIST:
        raise ReleaseDenied(f"queue not in the assigned allocation: {queue}")
    account = str(request["account"])
    if not account:
        raise ReleaseDenied("an account must be named so the no-charge authority can be applied")

    endpoint_host = _local_endpoint(str(request["endpoint"]))
    _check_revision(request["model_id"], str(request["model_revision"]), weights_root)

    ev = request["cost_evidence"]
    ev = ev if isinstance(ev, CostEvidence) else CostEvidence(**ev)
    ev.check(account=account, queue=queue, host=host)

    if int(request["episodes"]) <= 0:
        raise ReleaseDenied("episode count must be positive")
    if not str(request["purpose"]).strip():
        raise ReleaseDenied("a scientific purpose is required")

    manifest = request["job_manifest"]
    if not isinstance(manifest, dict) or not manifest:
        raise ReleaseDenied("a job manifest is required so the release can be bound to it")
    for key in ("script_sha256", "policies", "episodes_per_task", "seed_base"):
        if key not in manifest:
            raise ReleaseDenied(f"job manifest missing required field: {key}")

    return {
        "granted": True,
        "model_id": request["model_id"],
        "model_revision": request["model_revision"],
        "environment": request["environment"],
        "host": host,
        "queue": queue,
        "account": account,
        "endpoint_host": endpoint_host,
        "episodes": int(request["episodes"]),
        "purpose": request["purpose"],
        "job_manifest": manifest,
        "authority_kind": (ev.authority.kind if isinstance(ev.authority, NoChargeAuthority)
                           else ev.authority["kind"]),
    }


def verify_at_execution(release: dict, observed: dict) -> bool:
    """Re-check a granted release against what the job is actually about to do.

    A release granted at submission describes an intention. This is called inside the job, where
    the host, endpoint and manifest are facts, so a job that drifted from its release -- dispatched
    elsewhere, pointed at another endpoint, running a different script -- stops instead of running
    on an authorisation that no longer describes it.
    """
    if not release.get("granted"):
        raise ReleaseDenied("release was not granted")
    host = str(observed.get("host", "")).split(".")[0]
    if host != release["host"]:
        raise ReleaseDenied(
            f"job dispatched to {host!r} but released for {release['host']!r}")
    if _local_endpoint(str(observed.get("endpoint", ""))) != release["endpoint_host"]:
        raise ReleaseDenied("job endpoint does not match the released endpoint")
    for key in ("script_sha256", "policies", "episodes_per_task", "seed_base"):
        if str(observed.get("job_manifest", {}).get(key)) != str(release["job_manifest"][key]):
            raise ReleaseDenied(f"job manifest field {key!r} differs from the released manifest")
    return True
