import json
from pathlib import Path

import pytest

from evidence_audit.manuscript_inventory import inventory, main


def test_current_paper_index_is_not_empirical_acceptance():
    repo = Path(__file__).resolve().parents[2]
    result = inventory(repo / "paper2")
    assert result["structural_status"] == "pass"
    assert result["empirical_acceptance"] == "not_performed"
    assert result["pdf_layout"] == "not_inspected"
    assert "sec_method.tex" in result["reachable_tex"]
    item = next(
        m for m in result["macros"] if m["name"] == "FlipObserved" and m["reachable_definition"]
    )
    assert item["uses"] and "corrected_assets" in item["generator_hint"]


def test_missing_asset_duplicate_macro_and_unused_definitions(tmp_path):
    (tmp_path / "main.tex").write_text("\\input{child}\n\\input{absent}\n\\Foo\n")
    (tmp_path / "child.tex").write_text("\\newcommand{\\Foo}{1}\n\\newcommand{\\Foo}{2}\n")
    (tmp_path / "unused.tex").write_text("\\newcommand{\\Bar}{3}\n")
    result = inventory(tmp_path)
    assert result["structural_status"] == "fail"
    assert result["duplicate_reachable_macros"] == ["Foo"]
    assert len(result["missing_reachable_assets"]) == 1
    assert not next(m for m in result["macros"] if m["name"] == "Bar")["reachable_definition"]


def test_inventory_cli_no_overwrite_or_source_write(tmp_path):
    paper = tmp_path / "paper"
    paper.mkdir()
    (paper / "main.tex").write_text("\\newcommand{\\Foo}{1}\n\\Foo\n")
    out = tmp_path / "inventory.json"
    assert main(["--paper", str(paper), "--out", str(out)]) == 0
    assert json.loads(out.read_text())["macros"][0]["uses"] == [dict(source="main.tex", line=2)]
    with pytest.raises(FileExistsError):
        main(["--paper", str(paper), "--out", str(out)])
    with pytest.raises(ValueError, match="outside"):
        main(["--paper", str(paper), "--out", str(paper / "forbidden.json")])
