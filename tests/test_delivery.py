from __future__ import annotations

import json
import subprocess
import sys

import pytest

from rehab_benchmark import delivery


@pytest.mark.parametrize(
    "operation", ["local_gpu", "subscription_cli", "paid_api", "upload", "unknown"]
)
def test_live_operations_locked(operation):
    with pytest.raises(ValueError, match="ZERO-COST LOCK"):
        delivery.require_operation(operation)


@pytest.mark.parametrize(
    "key,value",
    [
        ("live_model_calls", True),
        ("uploads", True),
        ("incremental_cost_limit_usd", 1),
        ("gpu_execution", 0),
        ("allowed_backends", ["local_gpu"]),
    ],
)
def test_policy_edits_not_authorization(tmp_path, key, value):
    (tmp_path / "configs").mkdir()
    policy = {**delivery.POLICY, key: value}
    (tmp_path / "configs/execution_policy.json").write_text(json.dumps(policy))
    with pytest.raises(ValueError, match="policy changed"):
        delivery.check_policy(tmp_path)


def test_readiness_does_not_consult_credentials(monkeypatch):
    import os

    monkeypatch.setattr(os, "getenv", lambda *a, **k: pytest.fail("credential lookup"))
    state = delivery.readiness()
    assert state["network_requests"] == 0
    assert not state["credentials_inspected"]
    assert not state["subscription_cli"]["released"]
    assert (
        state["remote_delivery"]
        == json.loads((delivery.ROOT / "configs/remotes.json").read_text())["handoff_status"]
    )
    assert state["remote_status_basis"] == "saved_registry_not_live_account_query"
    assert (
        state["input_revision"]
        == json.loads((delivery.ROOT / "configs/remotes.json").read_text())["hugging_face"][
            "input_dataset"
        ]["revision"]
    )


@pytest.mark.parametrize("kind", ["INPUTS", "RUNS"])
def test_dataset_card_license_link_is_https(kind):
    from urllib.parse import urlparse

    import yaml

    text = (delivery.ROOT / f"docs/cards/{kind}_README.md").read_text()
    metadata = yaml.safe_load(text.split("---", 2)[1])
    url = urlparse(metadata["license_link"])
    assert url.scheme == "https" and url.netloc == "huggingface.co"
    assert url.path == (
        f"/datasets/adaptive-rehab-research/adaptive-rehab-{kind.lower()}/blob/main/README.md"
    )


@pytest.mark.parametrize("namespace", ["ywen0511", "adaptive-rehab-research"])
def test_only_exact_approved_destination_routes(namespace):
    config = json.loads((delivery.ROOT / "configs/remotes.json").read_text())
    hf = config["hugging_face"]
    hf["input_dataset"]["repo_id"] = namespace + "/adaptive-rehab-inputs"
    hf["output_dataset"]["repo_id"] = namespace + "/adaptive-rehab-runs"
    delivery.check_destinations(config)
    hf["input_dataset"]["repo_id"] = "unapproved/adaptive-rehab-inputs"
    with pytest.raises(ValueError, match="owner review"):
        delivery.check_destinations(config)


def test_mixed_destination_route_and_unapproved_model_rejected():
    config = json.loads((delivery.ROOT / "configs/remotes.json").read_text())
    hf = config["hugging_face"]
    hf["input_dataset"]["repo_id"] = "adaptive-rehab-research/adaptive-rehab-inputs"
    hf["output_dataset"]["repo_id"] = "ywen0511/adaptive-rehab-runs"
    with pytest.raises(ValueError, match="owner review"):
        delivery.check_destinations(config)
    hf["output_dataset"]["repo_id"] = "adaptive-rehab-research/adaptive-rehab-runs"
    hf["output_model"]["repo_id"] = "adaptive-rehab-research/adaptive-rehab-models"
    with pytest.raises(ValueError, match="owner review"):
        delivery.check_destinations(config)


@pytest.mark.parametrize("value", ["../x", "/x", "a/../x", "a\\b", "./x", "a//b", "", "."])
def test_delivery_path_rejection(value):
    with pytest.raises(ValueError):
        delivery.safe_relative(value)


def test_symlink_inventory_rejected(tmp_path):
    (tmp_path / "x").symlink_to("not-present")
    with pytest.raises(ValueError, match="Symlinks"):
        delivery.inventory(tmp_path)


def test_upload_execute_stops_without_optional_sdk():
    script = delivery.ROOT / "scripts/publish_run.py"
    result = subprocess.run(
        [sys.executable, str(script), "nonexistent-run", "--execute"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode != 0
    assert "ZERO-COST LOCK" in result.stderr


def test_no_automatic_hosted_ci():
    import yaml

    workflow = yaml.safe_load((delivery.ROOT / ".github/workflows/ci.yml").read_text())
    # PyYAML's YAML 1.1 parser treats the GitHub `on` key as boolean True.
    triggers = workflow.get("on", workflow.get(True))
    assert set(triggers) == {"workflow_dispatch"}
    job = workflow["jobs"]["contract"]
    assert job["runs-on"] == ["self-hosted", "rehab-zero-cost"]
    assert "owner_verified" in job["if"]


def test_code_allowlist_excludes_data_and_caches():
    selected = delivery.code_files(delivery.ROOT)
    assert {p for p in selected if p.startswith("reference/")} == set(delivery.MANIFESTS)
    assert not any(p.startswith(("outputs/", "legacy/", ".venv/", "delivery/")) for p in selected)
    assert "CLAUDE.md" in selected


def test_secret_pattern_detection():
    fake = ("hf_" + "x" * 30).encode()
    assert any(pattern.search(fake) for pattern in delivery.SECRET_PATTERNS)


def test_inventory_detects_changed_and_extra_files(tmp_path):
    (tmp_path / "a").write_text("original")
    first = delivery.inventory(tmp_path)
    (tmp_path / "a").write_text("modified")
    assert delivery.inventory(tmp_path) != first
    (tmp_path / "b").write_text("extra")
    assert len(delivery.inventory(tmp_path)) == 2


def test_checked_rejects_ancestor_symlink(tmp_path):
    target = tmp_path / "actual"
    target.mkdir()
    (target / "data").write_text("test")
    (tmp_path / "link").symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match="Symlinks"):
        delivery.checked(tmp_path, "link/data")


def test_supervisor_requires_bounded_time():
    result = subprocess.run(
        [
            sys.executable,
            str(delivery.ROOT / "scripts/prepare_delivery.py"),
            "build",
            "--seconds",
            "121",
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode != 0
    assert "maximum 120 seconds" in result.stderr


@pytest.fixture
def tiny_delivery(tmp_path, monkeypatch):
    monkeypatch.setattr(delivery, "TOP_FILES", ())
    monkeypatch.setattr(delivery, "CODE_DIRS", ("configs", "docs"))
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs/execution_policy.json").write_text(json.dumps(delivery.POLICY))
    (tmp_path / "configs/remotes.json").write_bytes(
        (delivery.ROOT / "configs/remotes.json").read_bytes()
    )
    (tmp_path / "docs/cards").mkdir(parents=True)
    for card in ("INPUTS", "RUNS"):
        (tmp_path / f"docs/cards/{card}_README.md").write_text("Restricted fixture card")
    for name in delivery.MANIFESTS:
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"files": []}))
    (tmp_path / "outputs/runs/failed_fixture").mkdir(parents=True)
    (tmp_path / "outputs/runs/failed_fixture/errors.jsonl").write_text("{}\n")
    return delivery.build(tmp_path)


def test_full_delivery_copy_and_failed_run_preservation(tiny_delivery):
    result = delivery.verify(tiny_delivery)
    assert result["status"] == "verified_local_not_uploaded"
    assert (tiny_delivery / "huggingface_runs/runs/failed_fixture/errors.jsonl").is_file()
    assert result["payloads"]["huggingface_inputs"]["files"] == 4


def test_delivery_corruption_rejected(tiny_delivery):
    (tiny_delivery / "huggingface_runs/runs/failed_fixture/errors.jsonl").write_text("changed")
    with pytest.raises(ValueError, match="inventory mismatch"):
        delivery.verify(tiny_delivery)


@pytest.mark.parametrize(
    "payload,relative",
    [("github", ".env"), ("github", "reference/private.csv"), ("huggingface_inputs", "extra.json")],
)
def test_rehashed_forbidden_payload_rejected(tiny_delivery, payload, relative):
    path = tiny_delivery / payload / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("unexpected file")
    manifest_path = tiny_delivery / "DELIVERY_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["payloads"][payload] = delivery.inventory(tiny_delivery / payload)
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        delivery.verify(tiny_delivery)


def test_input_corruption_cannot_be_hidden_by_delivery_rehash(tmp_path):
    # The trusted frozen input manifest is independent of transfer inventories.
    path = tmp_path / delivery.MANIFESTS[0]
    path.parent.mkdir(parents=True)
    data = path.parent / "data.txt"
    data.write_text("original")
    path.write_text(
        json.dumps(
            {"files": [{"path": "data.txt", "size_bytes": 8, "sha256": delivery.sha256(data)}]}
        )
    )
    data.write_text("modified")
    with pytest.raises(ValueError, match="Frozen input integrity failure"):
        delivery.input_files(tmp_path)


@pytest.mark.parametrize("change", ["public", "different_owner", "mutable_revision"])
def test_remote_destination_tampering(change):
    remote = json.loads((delivery.ROOT / "configs/remotes.json").read_text())
    if change == "public":
        remote["hugging_face"]["visibility"] = "public"
    elif change == "different_owner":
        remote["hugging_face"]["input_dataset"]["repo_id"] = "unapproved/inputs"
    else:
        remote["hugging_face"]["input_dataset"]["revision"] = "main"
    with pytest.raises(ValueError):
        delivery.check_destinations(remote)
