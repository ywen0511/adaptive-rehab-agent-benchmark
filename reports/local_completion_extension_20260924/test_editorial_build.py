"""Editorial integrity tests only; no real-model or clinical validation."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import reviewed_build as b


@pytest.fixture
def original(tmp_path):
    src = Path(os.environ["REVIEW_EVIDENCE_ROOT"]).resolve() / "payload/bundle_root/paper_v4"
    target = tmp_path / "original"
    target.mkdir()
    manifest, _ = b.specification()
    for row in manifest["source_files"]:
        dest = target / row["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / row["path"], dest)
    return target


def test_rebuild_exact_candidate_and_preserve_input(original, tmp_path):
    manifest, _ = b.specification()
    before = b.validate_source(original, manifest["source_files"], "original_sha256")
    result = b.build(original, tmp_path / "candidate")
    assert result["source_files"] == 42
    assert b.verify(tmp_path / "candidate")["status"] == "exact_reviewed_sources_verified"
    assert b.validate_source(original, manifest["source_files"], "original_sha256") == before


def test_tampered_original_stops_before_output(original, tmp_path):
    with (original / "main.tex").open("a") as f:
        f.write("% unexpected historical change\n")
    with pytest.raises(ValueError, match="digest"):
        b.build(original, tmp_path / "candidate")
    assert not (tmp_path / "candidate").exists()


def test_missing_original_stops_before_output(original, tmp_path):
    (original / "macros.tex").unlink()
    with pytest.raises(FileNotFoundError):
        b.build(original, tmp_path / "candidate")
    assert not (tmp_path / "candidate").exists()


def test_refuses_overwrite(original, tmp_path):
    out = tmp_path / "candidate"
    out.mkdir()
    (out / "keep.txt").write_text("original work")
    with pytest.raises(ValueError, match="new output"):
        b.build(original, out)
    assert (out / "keep.txt").read_text() == "original work"


def test_refuses_output_inside_source(original):
    with pytest.raises(ValueError, match="new output"):
        b.build(original, original / "candidate")


def test_refuses_symlink_source(original, tmp_path):
    link = tmp_path / "source-link"
    link.symlink_to(original, target_is_directory=True)
    with pytest.raises(ValueError, match="Symlink"):
        b.build(link, tmp_path / "candidate")


def test_refuses_symlink_output_parent(original, tmp_path):
    link = tmp_path / "parent-link"
    link.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError, match="Symlink"):
        b.build(original, link / "candidate")


def test_edited_manifest_and_rehashed_fields_do_not_change_trust(original, tmp_path, monkeypatch):
    spec = tmp_path / "spec"
    spec.mkdir()
    manifest, patch = b.specification()
    manifest["source_files"][0]["candidate_sha256"] = "0" * 64
    (spec / "CANDIDATE_SOURCES.json").write_text(json.dumps(manifest))
    (spec / "MANUSCRIPT_CHANGES.patch").write_text(patch)
    monkeypatch.setattr(b, "PRIOR", spec)
    with pytest.raises(ValueError, match="specification changed"):
        b.build(original, tmp_path / "candidate")


def test_changed_patch_rejected(original, tmp_path, monkeypatch):
    spec = tmp_path / "spec"
    shutil.copytree(b.PRIOR, spec, ignore=shutil.ignore_patterns("checks", "__pycache__"))
    with (spec / "MANUSCRIPT_CHANGES.patch").open("a") as f:
        f.write("unexpected change\n")
    monkeypatch.setattr(b, "PRIOR", spec)
    with pytest.raises(ValueError, match="specification changed"):
        b.build(original, tmp_path / "candidate")


def test_old_generator_overwrite_is_detected(original, tmp_path):
    out = tmp_path / "candidate"
    b.build(original, out)
    shutil.copy2(original / "tables/default_swap.tex", out / "tables/default_swap.tex")
    with pytest.raises(ValueError, match="digest"):
        b.verify(out)


def test_extra_source_is_rejected(original, tmp_path):
    out = tmp_path / "candidate"
    b.build(original, out)
    (out / "unreviewed.tex").write_text("Unexpected source")
    with pytest.raises(ValueError, match="membership"):
        b.verify(out)


@pytest.mark.parametrize("path", ["../file", "/file", "a/../b", "./file"])
def test_path_escape_rejected(path):
    with pytest.raises(ValueError):
        b.safe_relative(path)


def test_patch_context_is_exact():
    patch = "--- a/a.tex\n+++ b/a.tex\n@@ -1 +1 @@\n-old\n+new\n"
    assert b.apply_delta({"a.tex": b"old\n"}, patch)["a.tex"] == b"new\n"
    with pytest.raises(ValueError, match="context"):
        b.apply_delta({"a.tex": b"different\n"}, patch)


def test_cli_works_outside_project_cwd(original, tmp_path):
    other = tmp_path / "unrelated-directory"
    other.mkdir()
    out = tmp_path / "candidate"
    result = subprocess.run(
        [
            sys.executable,
            str(Path(b.__file__).resolve()),
            "--revision",
            "v5",
            "build",
            "--original",
            str(original),
            "--out",
            str(out),
        ],
        cwd=other,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert b.verify(out)["files"] == 42


def test_v6_rebuild_and_scoped_claims(original, tmp_path):
    out = tmp_path / "v6"
    b.build(original, out, "v6")
    assert b.verify(out, "v6")["revision"] == "v6"
    with pytest.raises(ValueError, match="digest"):
        b.verify(out, "v5")
    table = (out / "tables/harness_survey.tex").read_text()
    assert "cannot occur" not in table and "error observation" in table
    assert "map / pass / re-prompt" in table and "Prior tag" in table
    main = (out / "main.tex").read_text()
    assert "not submission-ready" in main and "does not" in main
    assert "publication-reporting" in main and "historical" in main


def test_v6_preserves_empirical_numbers(original, tmp_path):
    out = tmp_path / "v6"
    b.build(original, out, "v6")
    for name in ("macros.tex", "macros_corrected.tex", "macros_paired.tex"):
        assert (original / name).read_bytes() == (out / name).read_bytes()
    for p in (original / "figures").iterdir():
        assert p.read_bytes() == (out / "figures" / p.name).read_bytes()

    def numeric_rows(path):
        return [
            line
            for line in path.read_text().splitlines()
            if "&" in line and re.search(r"&\s*[-+]?\d", line)
        ]

    for folder in ("tables", "tables_corrected"):
        for p in (original / folder).glob("*.tex"):
            assert numeric_rows(p) == numeric_rows(out / folder / p.name)


def test_v6_detects_restored_wrong_survey(original, tmp_path):
    out = tmp_path / "v6"
    b.build(original, out, "v6")
    shutil.copy2(original / "tables/harness_survey.tex", out / "tables/harness_survey.tex")
    with pytest.raises(ValueError, match="digest"):
        b.verify(out, "v6")


def test_unknown_revision_rejected():
    with pytest.raises(ValueError, match="Unknown"):
        b.specification("latest")


def test_truncated_patch_rejected():
    with pytest.raises(ValueError, match="header"):
        b.apply_delta({"a.tex": b"old\n"}, "--- a/a.tex\n")


def test_source_findings_do_not_claim_historical_recovery():
    report = json.loads((Path(__file__).parent / "SOURCE_AUDIT.json").read_text())
    assert report["rows"] == 20 and not report["historical_reporting_audit"]
    assert not report["prevalence_estimation"] and not report["source_execution"]
    for row in report["findings"]:
        for ref in row["refs"]:
            assert re.fullmatch(r"[0-9a-f]{40}", ref["commit"])
            assert re.fullmatch(r"[0-9a-f]{64}", ref["sha256"])
            assert f"/blob/{ref['commit']}/" in ref["url"]


def test_relocated_minimal_handoff_builds_without_project_imports(original, tmp_path):
    handoff = tmp_path / "standalone_handoff"
    target = handoff / "reports/local_completion_extension_20260924"
    target.mkdir(parents=True)
    for revision in ("v5", "v6"):
        source, _, _ = b.profile(revision)
        dest = handoff / "reports" / source.name
        dest.mkdir(exist_ok=True)
        for name in ("CANDIDATE_SOURCES.json", "MANUSCRIPT_CHANGES.patch"):
            shutil.copy2(source / name, dest / name)
    script = target / "reviewed_build.py"
    shutil.copy2(Path(b.__file__), script)
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            str(script),
            "--revision",
            "v6",
            "build",
            "--original",
            str(original),
            "--out",
            str(handoff / "candidate"),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert b.verify(handoff / "candidate", "v6")["files"] == 42
