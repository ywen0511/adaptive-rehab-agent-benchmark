"""Synthetic delivery controls, not verification of private empirical artifacts."""

import argparse
import json
from pathlib import Path

import pytest

from evidence_audit import evidence_bundle as bundle
from evidence_audit import manuscript_acceptance as paper_check
from scripts import replay_evidence


@pytest.fixture
def material(tmp_path, monkeypatch):
    root = tmp_path / "private"
    (root / "paper").mkdir(parents=True)
    (root / "paper/main.tex").write_text("synthetic fixture, not a manuscript")
    (root / "paper/main.pdf").write_bytes(b"%PDF-1.4\nsynthetic header only")
    artifacts = [
        {"path": "paper/main.tex", "role": "paper_source"},
        {"path": "paper/main.pdf", "role": "paper_pdf"},
    ]
    for role in sorted(bundle.REQUIRED - {"paper_source", "paper_pdf"}):
        name = role + ".json"
        (root / name).write_text(json.dumps({"status": "failed", "fixture": True}))
        artifacts.append({"path": name, "role": role})
    monkeypatch.setattr(bundle, "packaging_source", lambda _: {"fixture": True})
    selection = dict(
        schema="manuscript_evidence_selection_v1",
        artifacts=artifacts,
        generation_source=dict(
            commit="a" * 40, branch="fixture", dirty=False, basis="synthetic test only"
        ),
    )
    return root, selection


def test_bundle_roundtrip_is_not_semantic_acceptance(material, tmp_path):
    root, selection = material
    value = bundle.build(root, selection, root)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(value))
    result = bundle.validate(root, manifest, bundle.digest(manifest))
    assert result["status"] == "listed_bytes_verified_not_semantic_acceptance"
    assert value["remote_revision"] is None
    assert json.loads((root / "fixed_acceptance.json").read_text())["status"] == "failed"
    with pytest.raises(ValueError, match="trusted"):
        bundle.validate(root, manifest, "b" * 64)
    (root / "paper/main.tex").write_text("changed")
    with pytest.raises(ValueError, match="mismatch"):
        bundle.validate(root, manifest, bundle.digest(manifest))


@pytest.mark.parametrize(
    "path", [".venv-inspect", ".venv-wrong311", ".cache", ".ssh", "renamed-env"]
)
def test_nested_environments_are_excluded(material, path):
    root, selection = material
    selection["artifacts"][0]["path"] = "paper"
    nested = root / "paper" / path
    nested.mkdir()
    (nested / "pyvenv.cfg").write_text("fixture")
    (nested / "large.json").write_text("not payload")
    result = bundle.build(root, selection, root)
    assert "paper/" + path in {e["path"] for e in result["excluded"]}
    assert not any(path in e["path"] for e in result["entries"])


@pytest.mark.parametrize(
    "path", ["../elsewhere", "/elsewhere", "paper//main.tex", ".venv/main.tex"]
)
def test_bad_selection_paths_refused(material, path):
    root, selection = material
    selection["artifacts"][0]["path"] = path
    with pytest.raises(ValueError):
        bundle.build(root, selection, root)


@pytest.mark.parametrize(
    "field,value",
    [
        ("commit", "<unavailable>"),
        ("branch", "unknown"),
        ("basis", ""),
        ("dirty", 0),
        ("dirty", True),
    ],
)
def test_producer_provenance_fail_closed(material, field, value):
    root, selection = material
    selection["generation_source"][field] = value
    with pytest.raises(ValueError):
        bundle.build(root, selection, root)


def test_missing_role_duplicate_selection_and_missing_file(material):
    root, selection = material
    selection["artifacts"].append(selection["artifacts"][0].copy())
    with pytest.raises(ValueError, match="duplicate"):
        bundle.build(root, selection, root)
    selection["artifacts"].pop()
    removed = selection["artifacts"].pop()
    with pytest.raises(ValueError, match="Missing required"):
        bundle.build(root, selection, root)
    selection["artifacts"].append(removed)
    (root / removed["path"]).unlink()
    with pytest.raises(ValueError, match="missing"):
        bundle.build(root, selection, root)


def test_symlink_secret_archives_budget(material, tmp_path, monkeypatch):
    root, selection = material
    target = root / "paper/main.tex"
    target.unlink()
    target.symlink_to(tmp_path / "outside.tex")
    with pytest.raises(ValueError, match="Symlink"):
        bundle.build(root, selection, root)
    target.unlink()
    target.write_text("hf_" + "A" * 30)  # Deliberately fake credential-shaped content.
    with pytest.raises(ValueError, match="Credential-shaped"):
        bundle.build(root, selection, root)
    target.write_text("safe fixture")
    monkeypatch.setattr(bundle, "MAX_BYTES", 1)
    with pytest.raises(ValueError, match="budget"):
        bundle.build(root, selection, root)
    monkeypatch.setattr(bundle, "MAX_BYTES", 2 * 1024**3)
    archive = root / "x.zip"
    archive.write_text("fixture")
    selection["artifacts"].append(dict(path="x.zip", role="other_evidence"))
    with pytest.raises(ValueError, match="Unsupported"):
        bundle.build(root, selection, root)


@pytest.mark.parametrize("text", ["{}", "[]", '{"x":1,"x":2}', '{"x":NaN}'])
def test_invalid_control_receipts(material, text):
    root, selection = material
    (root / "environment.json").write_text(text)
    with pytest.raises(ValueError):
        bundle.build(root, selection, root)


def test_bad_pdf_header_and_manifest_metadata(material, tmp_path):
    root, selection = material
    value = bundle.build(root, selection, root)
    value["entries"][0]["size_bytes"] = True
    manifest = tmp_path / "bad.json"
    manifest.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="types"):
        bundle.validate(root, manifest, bundle.digest(manifest))
    (root / "paper/main.pdf").write_text("not PDF")
    with pytest.raises(ValueError, match="header"):
        bundle.build(root, selection, root)


def test_bundle_cli_retains_failure_and_never_overwrites(material, tmp_path):
    root, selection = material
    selection["generation_source"]["commit"] = "unknown"
    source, out = tmp_path / "selection.json", tmp_path / "failure.json"
    source.write_text(json.dumps(selection))
    args = ["build", "--root", str(root), "--selection", str(source), "--out", str(out)]
    assert bundle.main(args) == 1
    assert json.loads(out.read_text())["status"] == "failed"
    with pytest.raises(ValueError, match="new output"):
        bundle.main(args)
    with pytest.raises(ValueError, match="outside"):
        bundle.main(args[:-1] + [str(root / "would_write.json")])


@pytest.fixture
def manuscript(tmp_path, monkeypatch):
    paper = tmp_path / "source/paper"
    paper.mkdir(parents=True)
    (paper / "main.tex").write_text("\\input{macros_paired}\n")
    for name in paper_check.ASSETS:
        p = paper / name
        p.parent.mkdir(exist_ok=True)
        p.write_text("fixture asset\n")
    root = tmp_path / "source/panel"
    root.mkdir()
    manifest = root / "manifest.json"
    manifest.write_text('{"fixture":true}')

    def generate(args):
        out = Path(args[args.index("--out-dir") + 1])
        out.mkdir()
        for name in paper_check.ASSETS:
            p = out / name
            p.parent.mkdir(exist_ok=True)
            p.write_text("fixture asset\n")
        for name in ("candidate_receipt.json", "lineage.json"):
            (out / name).write_text('{"fixture":true}')
        return 0

    monkeypatch.setattr(paper_check, "generate", generate)
    return paper, ["--root", str(root), "--panel-manifest", str(manifest), "--paper", str(paper)]


def test_new_paper_exact_assets_and_not_visual(manuscript, tmp_path):
    paper, args = manuscript
    out = tmp_path / "accepted"
    assert paper_check.main(args + ["--out-dir", str(out)]) == 0
    receipt = json.loads((out / "acceptance.json").read_text())
    assert len(receipt["assets"]) == 5
    assert receipt["pdf_visual_acceptance"] == "not_performed"
    assert receipt["manuscript_claim_acceptance"] == "not_performed"
    with pytest.raises(FileExistsError):
        paper_check.main(args + ["--out-dir", str(out)])
    (paper / "macros_paired.tex").write_text("tampered, even if rehashed")
    out2 = tmp_path / "refused"
    assert paper_check.main(args + ["--out-dir", str(out2)]) == 1
    assert "exactly match" in json.loads((out2 / "acceptance.json").read_text())["error"]


def test_no_empty_generated_success(manuscript, tmp_path, monkeypatch):
    _, args = manuscript
    monkeypatch.setattr(paper_check, "generate", lambda _: 0)
    out = tmp_path / "empty"
    assert paper_check.main(args + ["--out-dir", str(out)]) == 1
    assert "incomplete" in json.loads((out / "acceptance.json").read_text())["error"]


def test_structure_and_historical_refusal(manuscript, tmp_path, monkeypatch):
    paper, args = manuscript
    (paper / "main.tex").write_text("\\input{missing}\n")
    assert paper_check.main(args + ["--out-dir", str(tmp_path / "structural")]) == 1
    monkeypatch.setattr(paper_check, "HISTORICAL", paper)
    with pytest.raises(ValueError, match="historical"):
        paper_check.main(args + ["--out-dir", str(tmp_path / "history")])


def test_launcher_routes_new_gate():
    args = argparse.Namespace(
        tool="paper-check",
        panel_root=Path("panel"),
        panel_manifest=Path("manifest"),
        paper=Path("newpaper"),
    )
    result = replay_evidence.task_arguments(args, Path("out"))
    assert result[-1] == "out/paper_acceptance"
    assert replay_evidence.TOOLS["paper-check"] == "evidence_audit.manuscript_acceptance"
