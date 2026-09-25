"""Receiving-review regression checks, not empirical model or raw-study tests."""

import hashlib
import json
import os
import re
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def material():
    evidence = Path(os.environ["REVIEW_EVIDENCE_ROOT"]).resolve()
    candidate = Path(os.environ["REVIEW_PAPER_ROOT"]).resolve()
    original = evidence / "payload/bundle_root/paper_v4"
    assert original.is_dir() and candidate.is_dir(), "Explicit local review inputs required"
    return evidence, original, candidate


def test_received_pdf_keeps_original_digest(material):
    _, original, _ = material
    assert hashlib.sha256((original / "main.pdf").read_bytes()).hexdigest() == (
        "180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038"
    )


def test_all_original_generated_macros_unchanged(material):
    _, original, candidate = material
    for name in ("macros.tex", "macros_corrected.tex", "macros_paired.tex"):
        assert (original / name).read_bytes() == (candidate / name).read_bytes()


def test_figures_and_bibliography_unchanged(material):
    _, original, candidate = material
    for p in [
        *original.joinpath("figures").iterdir(),
        original / "refs.bib",
        original / "main.bbl",
    ]:
        assert p.read_bytes() == (candidate / p.relative_to(original)).read_bytes()


def data_rows(path):
    return [
        line
        for line in path.read_text().splitlines()
        if "&" in line and re.search(r"&\s*[-+]?\d", line)
    ]


def test_all_table_numeric_rows_unchanged(material):
    _, original, candidate = material
    for folder in ("tables", "tables_corrected"):
        for p in (original / folder).glob("*.tex"):
            assert data_rows(p) == data_rows(candidate / folder / p.name), p.name


def test_fixed_call_denominator_uses_actual_receipt(material):
    evidence, _, candidate = material
    f = json.loads((evidence / "payload/bundle_root/receipts/fixed_acceptance.json").read_text())
    first = sum(r["first_attempts"] for r in f["models"].values())
    repairs = sum(r["conditional_repairs"] for r in f["models"].values())
    assert first == 9 * 64 * 3 * 2 * 2 == 6912
    assert repairs == 2730
    assert first + repairs == sum(r["journal_rows"] for r in f["models"].values()) == 9642
    intro = (candidate / "sec_intro.tex").read_text()
    assert "20{,}736" not in intro
    assert "6{,}912" in intro and "2{,}730" in intro and "9{,}642" in intro


def test_ratio_uses_unrounded_values_not_display_cells(material):
    evidence, _, candidate = material
    f = json.loads(
        (evidence / "payload/bundle_root/receipts/figure_candidate_receipt.json").read_text()
    )
    ratio = max(max(s["y"]) / min(s["y"]) for s in f["plotted_series"])
    assert ratio == pytest.approx(480.79856175755094)
    assert (
        rf"\newcommand{{\ReviewedDefaultSpread}}{{{ratio:.1f}}}"
        in (candidate / "main.tex").read_text()
    )
    # Rounded small denominator manufactures the old 482x display.
    assert 192.67 / 0.40 > ratio


def test_no_unsupported_global_survey_or_release_claim(material):
    _, _, candidate = material
    main = (candidate / "main.tex").read_text()
    intro = (candidate / "sec_intro.tex").read_text()
    assert "every one\nof them resolves" not in main
    assert "13 of 20 commit fields are empty" in main
    assert "public release is not claimed" in main
    assert "only when an exact or appropriately validated per-step" in intro


def test_theory_scope_and_empty_groups_are_explicit(material):
    _, _, candidate = material
    method = (candidate / "sec_method.tex").read_text()
    assert "no-repair case" in method and "stochastic default" in method
    assert "undefined (NA)" in method and "successful-repair" in method
    assert "does not identify an unconstrained" in method


def test_candidate_is_not_promoted_to_raw_acceptance(material):
    _, _, candidate = material
    main = (candidate / "main.tex").read_text()
    assert "not submission-ready" in main
    assert "not the underlying raw trajectories, which are absent here" in main
    assert "direct-agent/JSON slice" in main
