"""Synthetic checks, not acceptance of absent empirical artifacts."""

import argparse
import json
from pathlib import Path

import pytest

from evidence_audit import candidate_assets, report_manifest
from evidence_audit.paper_assets import record_interval
from scripts import replay_evidence


def manifest_fixture(tmp_path):
    source = tmp_path / "reports/source"
    source.mkdir(parents=True)
    item = source / "result.json"
    item.write_text('{"passed":false}\n')
    manifest = source / "MANIFEST.sha256"
    manifest.write_text(f"{report_manifest.digest(item)}  reports/source/result.json\n")
    return item, manifest


def test_snapshot_preserves_old_failure(tmp_path):
    item, manifest = manifest_fixture(tmp_path)
    before = manifest.read_bytes()
    item.write_text('{"passed":true}\n')
    out = tmp_path / "reports/supplement"
    assert (
        report_manifest.main(
            ["--repo", str(tmp_path), "--manifest", str(manifest), "--out-dir", str(out)]
        )
        == 1
    )
    assert manifest.read_bytes() == before
    assert report_manifest.audit(tmp_path, manifest)["counts"]["mismatch"] == 1
    assert report_manifest.audit(tmp_path, out / "CURRENT_BYTES.sha256")["verdict"] == "pass"
    assert json.loads((out / "ORIGINAL_AUDIT.json").read_text())["verdict"] == "fail"
    with pytest.raises(FileExistsError):
        report_manifest.main(
            ["--repo", str(tmp_path), "--manifest", str(manifest), "--out-dir", str(out)]
        )


@pytest.mark.parametrize(
    "name", ["../private", "/tmp/private", "src/file", "reports/../private", "reports//x"]
)
def test_manifest_rejects_bad_paths(tmp_path, name):
    _, manifest = manifest_fixture(tmp_path)
    manifest.write_text("0" * 64 + "  " + name + "\n")
    with pytest.raises(ValueError):
        report_manifest.audit(tmp_path, manifest)


def test_manifest_missing_duplicates_empty_and_symlink(tmp_path):
    item, manifest = manifest_fixture(tmp_path)
    line = manifest.read_text()
    manifest.write_text(line + line)
    with pytest.raises(ValueError):
        report_manifest.audit(tmp_path, manifest)
    manifest.write_text("# empty\n")
    with pytest.raises(ValueError):
        report_manifest.audit(tmp_path, manifest)
    manifest.write_text(line)
    item.unlink()
    assert report_manifest.audit(tmp_path, manifest)["counts"]["missing"] == 1
    other = tmp_path / "other"
    other.write_text("secret")
    item.symlink_to(other)
    with pytest.raises(ValueError):
        report_manifest.audit(tmp_path, manifest)


def test_restricted_not_called_verified(tmp_path):
    _, manifest = manifest_fixture(tmp_path)
    manifest.write_text(manifest.read_text() + "0" * 64 + "  RESTRICTED:private/raw\n")
    result = report_manifest.audit(tmp_path, manifest)
    assert result["restricted_references"][0]["status"] == "not_verified"


def test_interval_preserves_precision_and_rejects_nonfinite():
    lineage = {}
    record_interval(lineage, "Example", 0.123456789, 0.012345678, 0.456789123)
    assert lineage["unrounded_macro_values"]["ExampleLo"] == 0.012345678
    for triple in ((0, float("nan"), 1), (0, 2, 1)):
        with pytest.raises(ValueError):
            record_interval(lineage, "Bad", *triple)


def test_wrong_interpreter_refuses_before_evidence(monkeypatch):
    monkeypatch.setattr(replay_evidence.platform, "python_version", lambda: "3.11.99")
    with pytest.raises(ValueError, match="3.12.14"):
        replay_evidence.preflight()


def test_changed_lock_refuses(tmp_path, monkeypatch):
    (tmp_path / "configs").mkdir()
    source = replay_evidence.REPO / "configs/replay_environment.json"
    (tmp_path / "configs/replay_environment.json").write_bytes(source.read_bytes())
    (tmp_path / "uv.lock").write_text("changed")
    monkeypatch.setattr(replay_evidence.platform, "python_version", lambda: "3.12.14")
    monkeypatch.setattr(replay_evidence.sys, "prefix", "isolated")
    with pytest.raises(ValueError, match="lock mismatch"):
        replay_evidence.preflight(tmp_path)


def test_global_interpreter_refuses(monkeypatch):
    monkeypatch.setattr(replay_evidence.platform, "python_version", lambda: "3.12.14")
    monkeypatch.setattr(replay_evidence.sys, "prefix", replay_evidence.sys.base_prefix)
    with pytest.raises(ValueError, match="isolated"):
        replay_evidence.preflight()


def test_fixed_cannot_omit_summary():
    args = argparse.Namespace(
        tool="fixed", run_dir=Path("run"), atlas_run=Path("atlas"), report_dir=None
    )
    with pytest.raises(ValueError, match="report-dir"):
        replay_evidence.task_arguments(args, Path("out"))


def test_launcher_preserves_refusal_and_no_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(replay_evidence, "REPO", tmp_path)

    def refuse():
        raise ValueError("fixture refused")

    monkeypatch.setattr(replay_evidence, "preflight", refuse)
    out = tmp_path / "outputs/refused"
    assert replay_evidence.main(["--out-dir", str(out)]) == 1
    assert json.loads((out / "entry_receipt.json").read_text())["status"] == "refused"
    with pytest.raises(FileExistsError):
        replay_evidence.main(["--out-dir", str(out)])
    with pytest.raises(ValueError):
        replay_evidence.main(["--out-dir", str(tmp_path / "elsewhere")])


def test_candidate_missing_and_generator_failure(tmp_path, monkeypatch):
    root, paper = tmp_path / "source/panel", tmp_path / "source/paper"
    root.mkdir(parents=True)
    paper.mkdir()
    manifest = tmp_path / "source/panel.json"
    manifest.write_text("{}")
    out = tmp_path / "candidate"
    args = [
        "--root",
        str(root),
        "--paper",
        str(paper),
        "--panel-manifest",
        str(manifest),
        "--out-dir",
        str(out),
    ]
    with pytest.raises(ValueError, match="macros"):
        candidate_assets.main(args)
    (paper / "macros_paired.tex").write_text("unchanged")

    def refuse(_):
        raise ValueError("fixture malformed panel")

    monkeypatch.setattr(candidate_assets, "generate", refuse)
    assert candidate_assets.main(args) == 1
    assert json.loads((out / "candidate_receipt.json").read_text())["status"] == "failed"
    assert (paper / "macros_paired.tex").read_text() == "unchanged"
