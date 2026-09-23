"""Synthetic regression tests for local fixes; no empirical score regeneration."""

import json
import subprocess

import pytest

from evidence_audit.environment_snapshot import differences, snapshot
from evidence_audit.environment_snapshot import main as environment_main
from evidence_audit.paper_assets import expert_stats, matched_keys
from evidence_audit.paper_assets import main as assets
from evidence_audit.public_panel import PanelInvalid, PublicStudy
from rehab_benchmark import artifacts


@pytest.mark.parametrize("failure", ["missing", "timeout", "status_unavailable"])
def test_git_is_optional_but_unknown_status_is_not_clean(monkeypatch, failure):
    def run(args, **kwargs):
        if failure == "missing":
            raise FileNotFoundError("git unavailable")
        if failure == "timeout":
            raise subprocess.TimeoutExpired(args, 10)
        return subprocess.CompletedProcess(
            args,
            0 if args[1] == "rev-parse" else 128,
            stdout="a" * 40 if args[1] == "rev-parse" else "",
        )

    monkeypatch.setattr(artifacts.subprocess, "run", run)
    p = artifacts.environment_provenance()
    assert p["git"]["dirty"] and not p["git"]["status_available"]
    assert p["git"]["commit"] == (
        "a" * 40 if failure == "status_unavailable" else "UNCOMMITTED_NO_GIT"
    )
    assert p["source_files"] and p["source_tree_sha256"]


def test_environment_inventory_never_copies_secrets_or_claims_replay(tmp_path, monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "synthetic-secret-must-not-appear")
    p = snapshot(tmp_path)
    assert "synthetic-secret" not in json.dumps(p)
    assert p["packages"]["numpy"] and differences(p, p) == {}
    q = dict(p, python="other")
    assert set(differences(q, p)) == {"python"}
    out = tmp_path / "inventory.json"
    assert environment_main(["--repo", str(tmp_path), "--out", str(out)]) == 0
    assert json.loads(out.read_text())["status"] == "inventory_recorded"
    with pytest.raises(FileExistsError):
        environment_main(["--repo", str(tmp_path), "--out", str(out)])


@pytest.mark.parametrize("counts", [(None, 0), (1, None), (True, 0), (-1, 0), (1, 2)])
def test_expert_instrumentation_absence_is_not_zero(counts):
    with pytest.raises(PanelInvalid):
        expert_stats(
            {
                ("t", 1): {
                    "metadata": dict(zip(("ha_expert_invocations", "ha_expert_exceptions"), counts))
                }
            }
        )


def test_expert_instrumentation_uses_validated_metadata():
    p = {("t", 1): {"metadata": {"ha_expert_invocations": 4, "ha_expert_exceptions": 1}}}
    assert expert_stats(p) == (4, 1)
    assert matched_keys(p, dict(p)) == [("t", 1)]
    with pytest.raises(PanelInvalid):
        matched_keys(p, {("t", 2): p[("t", 1)]})


def test_paper_cli_rejects_duplicate_worlds_before_writing_any_asset(tmp_path):
    directory = tmp_path / "condition"
    directory.mkdir()
    for i in (0, 1):
        p = directory / f"t_run_{i}.json"
        p.write_text(
            json.dumps(dict(task="t", ha_episode_seed=1, progression=0.5, failed_candidates=[]))
        )
        p.with_suffix(".csv").write_text("Action\nmove\n")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            dict(
                schema="public_panel_manifest_v1",
                design_source="synthetic",
                conditions=[dict(directory="condition", worlds=[dict(task="t", seed=1)])],
            )
        )
    )
    with pytest.raises(PanelInvalid, match="duplicate world"):
        PublicStudy(tmp_path, manifest)
    with pytest.raises(PanelInvalid, match="duplicate world"):
        assets(
            [
                "--root",
                str(tmp_path),
                "--panel-manifest",
                str(manifest),
                "--out-macros",
                str(tmp_path / "macros.tex"),
                "--out-tables",
                str(tmp_path / "tables"),
                "--lineage",
                str(tmp_path / "lineage.json"),
            ]
        )
    assert not any((tmp_path / n).exists() for n in ("macros.tex", "tables", "lineage.json"))
