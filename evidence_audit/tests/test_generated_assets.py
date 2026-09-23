"""The manuscript's generated assets must match what the data regenerate.

A number that is edited into a table by hand, or a table left behind after its inputs changed, is
exactly the failure this project has had to correct repeatedly. These tests regenerate the assets
from the episode records and compare, so drift fails the build instead of reaching a reader.
"""
from __future__ import annotations

import re
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
PAPER = REPO / "paper2"
RUN_ROOT = REPO / "outputs" / "runs" / "harness_attr_20260916T034836Z" / "balrog"
GENERATED = ("babyai_paired.tex", "crafter_paired.tex", "leaderboard_audit.tex")

MANIFEST = os.environ.get("ARB_PUBLIC_PANEL_MANIFEST", "")

needs_data = pytest.mark.skipif(not RUN_ROOT.exists(), reason="run outputs not present here")


@pytest.fixture(scope="module")
def regenerated(tmp_path_factory):
    out = tmp_path_factory.mktemp("assets")
    r = subprocess.run(
        [sys.executable, str(REPO / "evidence_audit" / "paper_assets.py"),
         "--panel-manifest", MANIFEST, "--root", str(RUN_ROOT),
         "--out-macros", str(out / "macros_paired.tex"),
         "--out-tables", str(out),
         "--lineage", str(out / "lineage.json")],
        capture_output=True, text=True, cwd=str(REPO))
    assert r.returncode == 0, r.stderr[-2000:]
    return out


@needs_data
@pytest.mark.parametrize("name", GENERATED)
def test_committed_table_matches_regeneration(regenerated, name):
    """A committed table must be byte-identical to what the data produce."""
    committed = (PAPER / "tables" / name).read_text()
    fresh = (regenerated / name).read_text()
    assert committed == fresh, f"{name} differs from a fresh generation; regenerate, do not edit"


@needs_data
def test_committed_macros_match_regeneration(regenerated):
    committed = (PAPER / "macros_paired.tex").read_text()
    fresh = (regenerated / "macros_paired.tex").read_text()
    assert committed == fresh, "macros_paired.tex differs from a fresh generation"


def _defined_macros():
    names = set()
    for f in PAPER.glob("macros*.tex"):
        names |= set(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}", f.read_text()))
    return names


def _used_macros():
    used = set()
    latex_builtins = None
    for f in list(PAPER.glob("*.tex")) + list(PAPER.glob("tables/*.tex")) \
            + list(PAPER.glob("tables_corrected/*.tex")):
        if f.name.startswith("macros"):
            continue
        text = "\n".join(l for l in f.read_text().splitlines() if not l.lstrip().startswith("%"))
        used |= set(re.findall(r"\\([A-Z][A-Za-z]*)\b", text))
    assert latex_builtins is None
    return used


def test_every_project_macro_used_in_the_paper_is_defined():
    """An undefined macro renders as a LaTeX error, or silently as nothing in a caption."""
    defined = _defined_macros()
    # Only check names that look like this project's data macros: defined somewhere in macros*.tex
    # is the authority, so we test the reverse direction -- used-and-undefined -- restricted to the
    # capitalised style the generators emit and excluding LaTeX/package commands.
    latex = {"LaTeX", "TeX", "Pr", "S", "P", "E", "Roman", "Alph", "Large", "Huge", "Big", "Bigg",
             "Left", "Right", "Table", "Figure", "Definition", "Proposition", "P", "N", "R"}
    used = {u for u in _used_macros() if u not in latex}
    unknown = sorted(u for u in used if u not in defined)
    # Commands provided by packages are legion; restrict to names that collide with our namespace.
    ours = [u for u in unknown if re.match(r"^(Baby|Craft|Crafter|Flip|Agree|Coverage|Paired|"
                                           r"Expert|Repro|Sweep|Phi|Floor|Survey|Interface|"
                                           r"Episodes|Babyai)", u)]
    assert not ours, f"used but undefined: {ours}"


def test_no_hardcoded_replication_constants():
    """The replication counts must be computed; they were wrong for months while hardcoded."""
    src = (REPO / "evidence_audit" / "corrected_assets.py").read_text()
    body = src[src.index("def replication_unit"):]
    for bad in ('"8"', '"43"', '"0.097"', '"0.018"'):
        assert bad not in body, f"hardcoded replication constant {bad} is back"
    assert "CrafterDistinct" not in src, "the withdrawn 8-world Crafter constant is back"


def test_superseded_crafter_table_is_not_included():
    """tables/crafter.tex carried a withdrawn claim; it must stay out of the build."""
    assert "\\input{tables/crafter}" not in (PAPER / "main.tex").read_text()
    assert "SUPERSEDED" in (PAPER / "tables" / "crafter.tex").read_text()
