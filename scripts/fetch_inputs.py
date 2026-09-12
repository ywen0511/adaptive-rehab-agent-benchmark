#!/usr/bin/env python3
"""Fetch a pinned private input bundle, verify it, and hydrate missing files only."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
RELATIVE_BUNDLE = "reference/adaptive_visit_ssm"
RELATIVE_SUPPLEMENT = "reference/supplemental_stage33_34"
RELATIVE_MANUSCRIPT = "reference/supplemental_manuscript_20260911"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_path(value: str) -> str:
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValueError(f"Unsafe bundle path: {value!r}")
    if str(path) != value or value == ".":
        raise ValueError(f"Noncanonical bundle path: {value!r}")
    return value


def input_destination(config: dict) -> dict:
    if config["hugging_face"]["visibility"] != "private":
        raise ValueError("Only the approved private storage route is supported")
    destination = config["hugging_face"]["input_dataset"]
    repo_id = destination.get("repo_id")
    if not isinstance(repo_id, str) or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo_id):
        raise ValueError("HF input repository is not configured; confirm the owner account")
    if not re.fullmatch(r"[0-9a-f]{40}", destination.get("revision") or ""):
        raise ValueError("HF input revision must be a full immutable 40-character commit SHA")
    if destination.get("repo_type") != "dataset":
        raise ValueError("Input repository must be a dataset")
    if destination.get("path_in_repo") != RELATIVE_BUNDLE:
        raise ValueError("Input bundle must preserve the approved relative path")
    if destination.get("supplemental_path_in_repo") != RELATIVE_SUPPLEMENT:
        raise ValueError("The required Stage-33/34 supplemental bundle must be configured")
    if destination.get("manuscript_path_in_repo") != RELATIVE_MANUSCRIPT:
        raise ValueError("The latest manuscript supplement must be configured")
    override = os.environ.get("HF_INPUT_DATASET_REPO_ID")
    if override and override != repo_id:
        raise ValueError("HF_INPUT_DATASET_REPO_ID disagrees with configs/remotes.json")
    return destination


def read_manifest(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    seen = set()
    aggregate = hashlib.sha256()
    total = 0
    for item in payload["files"]:
        name = safe_path(item["path"])
        if name in seen or name in {"BUNDLE_MANIFEST.json", "MANIFEST.json"}:
            raise ValueError("Duplicate or recursive manifest entry")
        seen.add(name)
        if not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]):
            raise ValueError("Invalid file hash in manifest")
        size = item["size_bytes"]
        if not isinstance(size, int) or size < 0:
            raise ValueError("Invalid file size in manifest")
        total += size
        aggregate.update(f"{name}\0{size}\0{item['sha256']}\n".encode())
    if payload.get("bundle_version") in {
        "supplemental_stage33_34_v1",
        "supplemental_manuscript_20260911_v1",
    }:
        # Supplement uses a small explicit-file manifest, authenticated by the Git copy.
        payload = {
            **payload,
            "file_count": len(seen),
            "total_size_bytes": total,
            "aggregate_sha256": aggregate.hexdigest(),
        }
    if len(seen) != payload["file_count"] or total != payload["total_size_bytes"]:
        raise ValueError("Manifest counts do not agree")
    if aggregate.hexdigest() != payload["aggregate_sha256"]:
        raise ValueError("Manifest aggregate hash does not agree")
    return payload


def checked_target(root: Path, name: str) -> Path:
    target = root / safe_path(name)
    if root.is_symlink():
        raise ValueError("Bundle root must not be a symlink")
    for part in (target, *target.parents):
        if part == root.parent:
            break
        if part.is_symlink():
            raise ValueError(f"Symlink in bundle target: {name}")
    return target


def matches(path: Path, entry: dict) -> bool:
    return (
        path.is_file()
        and path.stat().st_size == entry["size_bytes"]
        and sha256(path) == entry["sha256"]
    )


def hydrate(verified_source: Path, destination: Path, manifest: dict) -> None:
    # Preflight the entire transfer before writing anything to the frozen local bundle.
    missing = []
    for entry in manifest["files"]:
        source = checked_target(verified_source, entry["path"])
        if not matches(source, entry):
            raise ValueError(f"Downloaded file failed integrity: {entry['path']}")
        target = checked_target(destination, entry["path"])
        if target.exists():
            if not matches(target, entry):
                raise ValueError(
                    f"Refusing to overwrite mismatched local evidence: {entry['path']}"
                )
        else:
            missing.append((source, target, entry))
    for source, target, entry in missing:
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as reader, target.open("xb") as writer:
            shutil.copyfileobj(reader, writer)
        if not matches(target, entry):
            raise ValueError(f"Local copy failed integrity: {entry['path']}")


def main() -> int:
    config = json.loads((ROOT / "configs/remotes.json").read_text(encoding="utf-8"))
    destination = input_destination(config)
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise ValueError("HF_TOKEN must be provided by the execution environment's secret manager")
    bundles = []
    for relative, manifest_name in (
        (RELATIVE_BUNDLE, "BUNDLE_MANIFEST.json"),
        (RELATIVE_SUPPLEMENT, "MANIFEST.json"),
        (RELATIVE_MANUSCRIPT, "MANIFEST.json"),
    ):
        trusted = ROOT / relative / manifest_name
        bundles.append((relative, manifest_name, trusted, read_manifest(trusted)))

    from huggingface_hub import HfApi, snapshot_download

    info = HfApi(token=token).repo_info(
        repo_id=destination["repo_id"], repo_type="dataset", revision=destination["revision"]
    )
    if not info.private or info.sha != destination["revision"]:
        raise ValueError("Remote privacy or immutable revision check failed")
    filenames = [
        f"{relative}/{name}"
        for relative, manifest_name, _, manifest in bundles
        for name in [manifest_name] + [item["path"] for item in manifest["files"]]
    ]
    with tempfile.TemporaryDirectory(prefix="rehab-input-verification-") as scratch:
        snapshot_download(
            repo_id=destination["repo_id"],
            repo_type="dataset",
            revision=destination["revision"],
            token=token,
            local_dir=scratch,
            allow_patterns=filenames,
            max_workers=2,
        )
        # Verify every downloaded bundle before hydrating either one.
        for relative, manifest_name, trusted, manifest in bundles:
            downloaded = Path(scratch) / relative
            if (downloaded / manifest_name).read_bytes() != trusted.read_bytes():
                raise ValueError("Downloaded manifest differs from the trusted GitHub manifest")
            for entry in manifest["files"]:
                if not matches(checked_target(downloaded, entry["path"]), entry):
                    raise ValueError(
                        f"Downloaded input failed integrity: {relative}/{entry['path']}"
                    )
        for relative, _, _, manifest in bundles:
            hydrate(Path(scratch) / relative, ROOT / relative, manifest)
    print(
        f"INPUT FETCH VERIFIED repo={destination['repo_id']} revision={destination['revision']} "
        f"bundles={len(bundles)} files={sum(m['file_count'] for _, _, _, m in bundles)}"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, FileNotFoundError) as error:
        raise SystemExit(str(error)) from None
