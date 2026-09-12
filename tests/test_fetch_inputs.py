from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fetch_inputs", ROOT / "scripts/fetch_inputs.py")
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)


def test_registry_has_fixed_private_github() -> None:
    config = json.loads((ROOT / "configs/remotes.json").read_text())
    assert config["github"]["repo_id"] == "ywen0511/adaptive-rehab-agent-benchmark"
    assert config["github"]["visibility"] == "private"
    assert config["hugging_face"]["visibility"] == "private"


def test_unconfigured_or_mutable_destination_rejected(monkeypatch) -> None:
    monkeypatch.delenv("HF_INPUT_DATASET_REPO_ID", raising=False)
    config = json.loads((ROOT / "configs/remotes.json").read_text())
    dest = config["hugging_face"]["input_dataset"]
    dest["repo_id"] = None
    with pytest.raises(ValueError, match="not configured"):
        fetch.input_destination(config)
    dest["repo_id"] = "fixture/inputs"
    dest["revision"] = "main"
    with pytest.raises(ValueError, match="immutable"):
        fetch.input_destination(config)
    dest["revision"] = "a" * 40
    assert fetch.input_destination(config) == dest
    monkeypatch.setenv("HF_INPUT_DATASET_REPO_ID", "different/inputs")
    with pytest.raises(ValueError, match="disagrees"):
        fetch.input_destination(config)


@pytest.mark.parametrize("name", ["../escape", "/absolute", "a/../../escape", "a\\b", "a//b", "."])
def test_unsafe_path_rejected(name) -> None:
    with pytest.raises(ValueError):
        fetch.safe_path(name)


def test_frozen_manifest_internally_consistent() -> None:
    manifest = fetch.read_manifest(ROOT / "reference/adaptive_visit_ssm/BUNDLE_MANIFEST.json")
    assert manifest["file_count"] > 0


def test_supplemental_manifest_lists_both_required_inputs() -> None:
    manifest = fetch.read_manifest(ROOT / "reference/supplemental_stage33_34/MANIFEST.json")
    assert manifest["file_count"] == 2
    assert manifest["total_size_bytes"] == 12723134


def test_latest_manuscript_manifest_is_downloadable_without_mutation() -> None:
    manifest = fetch.read_manifest(
        ROOT / "reference/supplemental_manuscript_20260911/MANIFEST.json"
    )
    assert manifest["file_count"] == 2
    assert manifest["total_size_bytes"] == 31138108


def fixture_bundle(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "fixture.txt").write_bytes(b"frozen")
    entry = {
        "path": "fixture.txt",
        "size_bytes": 6,
        "sha256": hashlib.sha256(b"frozen").hexdigest(),
    }
    destination = tmp_path / "destination"
    destination.mkdir()
    return source, destination, {"files": [entry]}


def test_verified_hydration_and_idempotency(tmp_path) -> None:
    source, destination, manifest = fixture_bundle(tmp_path)
    fetch.hydrate(source, destination, manifest)
    assert (destination / "fixture.txt").read_bytes() == b"frozen"
    fetch.hydrate(source, destination, manifest)


def test_existing_evidence_never_overwritten(tmp_path) -> None:
    source, destination, manifest = fixture_bundle(tmp_path)
    (destination / "fixture.txt").write_bytes(b"user data")
    with pytest.raises(ValueError, match="overwrite"):
        fetch.hydrate(source, destination, manifest)
    assert (destination / "fixture.txt").read_bytes() == b"user data"


def test_corrupt_download_writes_nothing(tmp_path) -> None:
    source, destination, manifest = fixture_bundle(tmp_path)
    (source / "fixture.txt").write_bytes(b"broken")
    with pytest.raises(ValueError, match="integrity"):
        fetch.hydrate(source, destination, manifest)
    assert not list(destination.iterdir())


def test_symlink_target_rejected(tmp_path) -> None:
    source, destination, manifest = fixture_bundle(tmp_path)
    (destination / "fixture.txt").symlink_to(source / "fixture.txt")
    with pytest.raises(ValueError, match="Symlink"):
        fetch.hydrate(source, destination, manifest)
