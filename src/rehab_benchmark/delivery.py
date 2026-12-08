"""Offline, allowlisted upload preparation. No network, credentials or model transport."""

from __future__ import annotations

import json
import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import PurePosixPath

from .data import ROOT, sha256

POLICY = {
    "version": "zero_incremental_cost_handoff_v1",
    "incremental_cost_limit_usd": 0,
    "mode": "offline_preparation_only",
    "allowed_backends": ["offline_fake", "saved_response_replay"],
    "live_model_calls": False,
    "gpu_execution": False,
    "uploads": False,
    "credential_access": False,
    "paid_api_fallback": False,
    "automatic_model_switching": False,
    "automatic_credit_purchase": False,
    "hosted_ci": False,
    "on_uncertain_billing_or_quota": "stop",
    "future_backends": {
        "local_gpu": "implemented_offline_tested_not_released",
        "subscription_cli": "implemented_offline_tested_not_released",
    },
}
MANIFESTS = (
    "reference/adaptive_visit_ssm/BUNDLE_MANIFEST.json",
    "reference/supplemental_stage33_34/MANIFEST.json",
    "reference/supplemental_manuscript_20260911/MANIFEST.json",
)
TOP_FILES = (
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "LICENSE",
    "CITATION.cff",
    "CONTRIBUTING.md",
    "pyproject.toml",
    "uv.lock",
    ".python-version",
    ".gitignore",
    ".gitattributes",
)
CODE_DIRS = (
    "src",
    "scripts",
    "tests",
    "configs",
    "schemas",
    "docs",
    "reports",
    ".github",
    "followup24",
    "harness_attr",
    "evidence_audit",
    "paper2",
)
SUFFIXES = {
    ".py",
    ".md",
    ".json",
    ".yaml",
    ".yml",
    ".txt",
    ".csv",
    ".log",
    ".sha256",
    ".tex",
    ".pdf",
    ".bib",
    ".png",
    ".sh",
}
LEDGER_NAMES = {
    "RESOURCE_LEDGER.jsonl",
    "CPU_LEDGER.jsonl",
    "GPU_LEDGER.jsonl",
    "LEDGER.jsonl",
    "resources.jsonl",
    # ICAPS27_GPU_HANDOFF.md names these delivery manifests without a suffix.
    "RELEASE_FILES",
    "RELEASE_SHA256SUMS",
    # ICAPS27_REPLANNING_EXTENSION_HANDOFF.md lists extra Release assets in this flat-name manifest.
    "EXTRA_RELEASE_FILES",
}
# Derived evidence tables committed in gzip form (extension CPU report); size and secret scans still apply.
COMPRESSED_TABLES = (".csv.gz",)
SKIP_NAMES = {"__pycache__", ".DS_Store", "resource.lock", "supervisor.lock"}
SECRET_PATTERNS = (
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(
        rb"\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{40,}|hf_[A-Za-z0-9]{25,})\b"
    ),
    re.compile(rb"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{30,}\b"),
)


def check_policy(root=ROOT):
    actual = json.loads((root / "configs/execution_policy.json").read_text())
    # JSON serialization distinguishes false from 0, unlike Python dictionary equality.
    if json.dumps(actual, sort_keys=True) != json.dumps(POLICY, sort_keys=True):
        raise ValueError("Execution policy changed; live access cannot be enabled by configuration")
    return actual


def require_operation(operation, root=ROOT):
    check_policy(root)
    if operation not in {"offline_fake", "saved_response_replay", "prepare", "verify"}:
        raise ValueError(f"ZERO-COST LOCK: {operation} is not released; no credentials consulted")


def readiness(root=ROOT):
    check_policy(root)
    remote = json.loads((root / "configs/remotes.json").read_text())
    check_destinations(remote)
    return {
        "status": "offline_only_live_locked",
        "incremental_cost_limit_usd": 0,
        "credentials_inspected": False,
        "network_requests": 0,
        "gpu_probed_or_used": False,
        "input_revision": remote["hugging_face"]["input_dataset"]["revision"],
        "local_gpu": {
            "implemented": True,
            "released": False,
            "blockers": [
                "GPU identity/VRAM unavailable",
                "zero-cost allocation unverified",
                "model/revision/runtime unselected",
                "backend acceptance pending",
            ],
        },
        "subscription_cli": {
            "implemented": True,
            "released": False,
            "blockers": [
                "official CLI/account route unverified",
                "included quota and no-overage unverified",
                "tool/context isolation unverified",
                "synthetic export and batch release pending",
            ],
        },
        "remote_delivery": remote.get("handoff_status", "unknown"),
        "remote_status_basis": "saved_registry_not_live_account_query",
    }


def check_destinations(remote):
    if (
        remote["github"]["repo_id"] != "ywen0511/adaptive-rehab-agent-benchmark"
        or remote["github"]["visibility"] != "private"
    ):
        raise ValueError("GitHub destination requires owner review")
    hf = remote["hugging_face"]
    if hf["visibility"] != "private":
        raise ValueError("Private HF destinations required")
    # Exact historical and owner-approved organization routes only. Keep old delivery
    # snapshots verifiable; accepting a destination does not unlock live publication.
    routes = {
        (
            "ywen0511/adaptive-rehab-inputs",
            "ywen0511/adaptive-rehab-runs",
            "ywen0511/adaptive-rehab-models",
        ),
        (
            "adaptive-rehab-research/adaptive-rehab-inputs",
            "adaptive-rehab-research/adaptive-rehab-runs",
            "ywen0511/adaptive-rehab-models",
        ),
    }
    if (
        tuple(hf[key]["repo_id"] for key in ("input_dataset", "output_dataset", "output_model"))
        not in routes
    ):
        raise ValueError("HF destination requires owner review")
    for key, kind in (
        ("input_dataset", "dataset"),
        ("output_dataset", "dataset"),
        ("output_model", "model"),
    ):
        if hf[key]["repo_type"] != kind:
            raise ValueError("HF destination requires owner review")
    revision = hf["input_dataset"]["revision"]
    if revision is not None and not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Input revision must be null (blocked) or immutable")


def safe_relative(value):
    p = PurePosixPath(value)
    if (
        not value
        or p.is_absolute()
        or ".." in p.parts
        or "\\" in value
        or str(p) != value
        or value == "."
    ):
        raise ValueError("Unsafe or noncanonical delivery path")
    return p


def checked(root, relative):
    p = root / safe_relative(relative)
    for ancestor in (p, *p.parents):
        if ancestor.is_symlink():
            raise ValueError("Symlinks are forbidden in upload payloads")
        if ancestor == root:
            break
    if not p.is_file():
        raise ValueError(f"Missing delivery file: {relative}")
    return p


def inventory(root):
    rows = []
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("Symlinks are forbidden in upload payloads")
        if p.is_file():
            rows.append(
                {
                    "path": p.relative_to(root).as_posix(),
                    "size_bytes": p.stat().st_size,
                    "sha256": sha256(p),
                }
            )
    return rows


def input_files(root):
    files = []
    for name in MANIFESTS:
        manifest = checked(root, name)
        files.append(name)
        payload = json.loads(manifest.read_text())
        seen = set()
        for row in payload["files"]:
            relative = str(PurePosixPath(name).parent / safe_relative(row["path"]))
            if relative in seen or relative == name:
                raise ValueError("Duplicate input manifest entry")
            seen.add(relative)
            p = checked(root, relative)
            if p.stat().st_size != row["size_bytes"] or sha256(p) != row["sha256"]:
                raise ValueError(f"Frozen input integrity failure: {relative}")
            files.append(relative)
    return sorted(files)


def code_files(root):
    files = list(TOP_FILES) + list(MANIFESTS)
    # Root-level owner handoff instructions are part of a usable code-only copy.
    # They undergo the same size/path/secret scan as every other selected file.
    files += [
        p.name
        for p in sorted(root.glob("*.md"))
        if p.name.startswith(("PROMPT_", "NEXT_STEP_PLAN")) or p.name == "prompt.md"
    ]
    for directory in CODE_DIRS:
        for p in sorted((root / directory).rglob("*")):
            if any(part in SKIP_NAMES for part in p.relative_to(root).parts):
                continue
            if p.is_symlink():
                raise ValueError("Symlink in selected source tree")
            if p.is_file():
                if p.suffix not in SUFFIXES and p.name not in LEDGER_NAMES and not p.name.endswith(COMPRESSED_TABLES):
                    raise ValueError(f"Unexpected code payload file: {p.relative_to(root)}")
                files.append(p.relative_to(root).as_posix())
    for relative in files:
        p = checked(root, relative)
        if p.stat().st_size > 5 * 1024**2:
            raise ValueError(f"Oversized code file: {relative}")
        if any(pattern.search(p.read_bytes()) for pattern in SECRET_PATTERNS):
            raise ValueError(f"Credential-shaped content in {relative}; content not logged")
        if p.name.startswith(".env") or p.suffix in {".token", ".pem", ".key"}:
            raise ValueError("Credential file forbidden")
    return sorted(set(files))


def copy_files(root, dest, files):
    for relative in files:
        source = checked(root, relative)
        target = dest / safe_relative(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as reader, target.open("xb") as writer:
            shutil.copyfileobj(reader, writer, 1024 * 1024)
        if sha256(source) != sha256(target):
            raise ValueError(f"Copy verification failed: {relative}")


def write_json(path, value):
    with path.open("x") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")


def build(root=ROOT):
    require_operation("prepare", root)
    check_destinations(json.loads((root / "configs/remotes.json").read_text()))
    inputs = input_files(root)
    code = code_files(root)
    runs_root = root / "outputs/runs"
    runs = [r["path"] for r in inventory(runs_root) if r["path"] != ".gitkeep"]
    needed = sum(checked(root, p).stat().st_size for p in inputs + code)
    needed += sum(checked(runs_root, p).stat().st_size for p in runs)
    if needed > 2 * 1024**3 or shutil.disk_usage(root).free < needed + 2 * 1024**3:
        raise ValueError("Delivery size/free-disk guard failed; do not expand automatically")
    dest = (
        root
        / "delivery"
        / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:8])
    )
    dest.mkdir(parents=True, exist_ok=False)
    try:
        copy_files(root, dest / "github", code)
        copy_files(root, dest / "huggingface_inputs", inputs)
        copy_files(runs_root, dest / "huggingface_runs/runs", runs)
        for name in ("inputs", "runs"):
            source = root / f"docs/cards/{name.upper()}_README.md"
            shutil.copyfile(source, dest / f"huggingface_{name}/README.md")
        remote = json.loads((root / "configs/remotes.json").read_text())
        manifest = {
            "format": "local_delivery_v1",
            "status": "prepared_local_not_uploaded",
            "destinations": remote,
            "network_requests": 0,
            "credential_access": False,
            "input_manifests": [{"path": p, "sha256": sha256(root / p)} for p in MANIFESTS],
            "payloads": {
                name: inventory(dest / name)
                for name in ("github", "huggingface_inputs", "huggingface_runs")
            },
            "excluded": [
                "legacy (inactive; preserved locally)",
                ".venv",
                ".bootstrap",
                ".handoff_checks",
                "caches",
                "credential/config state",
                "delivery",
            ],
            "limitations": [
                "Secret pattern scan is not a proof of absence of secrets",
                "Historical/failed runs are preserved, not all revalidated",
                "A new local snapshot is not itself a new remote publication; consult release receipts",
                "Backend code is offline-tested; no real-model/GPU acceptance is claimed",
            ],
        }
        write_json(dest / "DELIVERY_MANIFEST.json", manifest)
        verify(dest)
        (dest / "UPLOAD_ORDER.txt").write_text(
            "LOCAL ONLY. Do not upload the parent project folder.\n"
            "Read github/docs/ZERO_COST_HANDOFF.md before any external action.\n"
            "After separate upload authorization and free/private quota verification:\n"
            "1. Upload huggingface_inputs CONTENTS to the input dataset.\n"
            "2. Pin its immutable commit in github/configs/remotes.json; redownload/verify.\n"
            "3. Upload huggingface_runs CONTENTS to the runs dataset; verify revisions/hashes.\n"
            "4. Upload github CONTENTS to the private code repository.\n"
            "Registry/receipt changes require rebuilding the final delivery inventory.\n"
            "No new checkpoints exist; no model-repository payload is needed.\n"
        )
        return dest
    except Exception as error:
        (dest / "FAILED.txt").write_text(
            type(error).__name__ + ": preparation failed; retain evidence\n"
        )
        raise


def verify(dest):
    manifest = json.loads(checked(dest, "DELIVERY_MANIFEST.json").read_text())
    if (
        manifest["format"] != "local_delivery_v1"
        or manifest["status"] != "prepared_local_not_uploaded"
    ):
        raise ValueError("Unsupported delivery manifest/status")
    if set(manifest["payloads"]) != {"github", "huggingface_inputs", "huggingface_runs"}:
        raise ValueError("Unexpected delivery destination")
    for name, rows in manifest["payloads"].items():
        for row in rows:
            safe_relative(row["path"])
        if inventory(dest / name) != rows:
            raise ValueError(f"Delivery inventory mismatch: {name}")
    check_policy(dest / "github")
    remote = json.loads((dest / "github/configs/remotes.json").read_text())
    check_destinations(remote)
    if remote != manifest["destinations"]:
        raise ValueError("Destination registry differs from delivery manifest")
    github_reference = [
        r["path"] for r in manifest["payloads"]["github"] if r["path"].startswith("reference/")
    ]
    if set(github_reference) != set(MANIFESTS):
        raise ValueError("Private input payload in GitHub tree")
    if {r["path"] for r in manifest["payloads"]["github"]} != set(code_files(dest / "github")):
        raise ValueError("Unexpected GitHub payload files")
    expected_inputs = set(input_files(dest / "huggingface_inputs")) | {"README.md"}
    if {r["path"] for r in manifest["payloads"]["huggingface_inputs"]} != expected_inputs:
        raise ValueError("Unexpected input files")
    if {row["path"] for row in manifest["input_manifests"]} != set(MANIFESTS):
        raise ValueError("Missing frozen manifest declarations")
    for row in manifest["input_manifests"]:
        if row["path"] not in MANIFESTS:
            raise ValueError("Unexpected frozen manifest")
        for name in ("github", "huggingface_inputs"):
            if sha256(checked(dest / name, row["path"])) != row["sha256"]:
                raise ValueError("Frozen manifest copy mismatch")
    return {
        "status": "verified_local_not_uploaded",
        "payloads": {
            k: {"files": len(v), "bytes": sum(r["size_bytes"] for r in v)}
            for k, v in manifest["payloads"].items()
        },
        "manifest_sha256": sha256(dest / "DELIVERY_MANIFEST.json"),
    }
