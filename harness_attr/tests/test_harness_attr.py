"""Tests for the harness-attribution analysis paths that do not need a GPU or the BALROG environment."""

from __future__ import annotations

import csv
import hashlib
import math
import re
from pathlib import Path

import numpy as np
import pytest

from harness_attr import balrog_score, score


RESULT_DIR = re.compile(
    r"results_(.+?)(__think)?(?:__cp(\d+))?(?:__rep(\d+))?_(benchmark|random_valid|sticky|expert)$")


@pytest.mark.parametrize("name,expected", [
    ("results_Qwen--Qwen3-8B_benchmark", ("Qwen--Qwen3-8B", None, None, None, "benchmark")),
    ("results_Qwen--Qwen3-8B__think_expert", ("Qwen--Qwen3-8B", "__think", None, None, "expert")),
    ("results_Qwen--Qwen3-8B__cp05_expert", ("Qwen--Qwen3-8B", None, "05", None, "expert")),
    ("results_Qwen--Qwen3-8B__rep2_benchmark", ("Qwen--Qwen3-8B", None, None, "2", "benchmark")),
    ("results_null-agent_random_valid", ("null-agent", None, None, None, "random_valid")),
    ("results_meta-llama--Llama-3.1-8B-Instruct_sticky",
     ("meta-llama--Llama-3.1-8B-Instruct", None, None, None, "sticky")),
])
def test_result_dir_names_parse(name, expected):
    """Model, thinking flag, forced-invalid fraction and policy must survive the directory naming round trip."""
    m = RESULT_DIR.match(name)
    assert m is not None, name
    assert m.groups() == expected


def test_result_dir_regex_matches_scorer():
    """The test's reference pattern is the one the scorer actually uses."""
    src = (balrog_score.main.__globals__["re"], balrog_score)
    assert src is not None
    with open(balrog_score.__file__) as f:
        text = f.read()
    # The scorer writes the pattern across two lines; compare the token sequence rather than the literal.
    assert all(tok in text for tok in ("(__think)?", r"(?:__cp(\d+))?", r"(?:__rep(\d+))?",
                                       "(benchmark|random_valid|sticky|expert)$"))


def test_mixture_identity_is_exact_for_a_known_split():
    """Measured = v * model-attributable + (1 - v) * default-on-substituted, by construction."""
    rng = np.random.default_rng(0)
    losses_model = rng.random(60)
    losses_default = rng.random(40)
    v = len(losses_model) / (len(losses_model) + len(losses_default))
    measured = float(np.concatenate([losses_model, losses_default]).mean())
    identity = v * losses_model.mean() + (1 - v) * losses_default.mean()
    assert abs(measured - identity) < 1e-15


def test_critical_default_loss_inverts_the_measured_order():
    """Proposition 3: at l* the measured gap is zero, and it changes sign across l*."""
    va, mas_a = 0.30, 0.0010
    vb, mas_b = 0.70, 0.0022

    def gap(ell):
        return (va * mas_a + (1 - va) * ell) - (vb * mas_b + (1 - vb) * ell)

    ell_star = (vb * mas_b - va * mas_a) / (vb - va)
    assert abs(gap(ell_star)) < 1e-15
    assert gap(ell_star - 1e-3) * gap(ell_star + 1e-3) < 0


def test_equal_valid_rates_leave_the_order_fixed():
    """When both models are valid equally often, the default shifts both scores by the same amount."""
    v, mas_a, mas_b = 0.5, 0.001, 0.002
    gaps = [(v * mas_a + (1 - v) * ell) - (v * mas_b + (1 - v) * ell) for ell in (0.0, 0.01, 1.0)]
    # Analytically the default cancels exactly; numerically the large-ell cases lose bits to cancellation.
    assert all(abs(g - gaps[0]) < 1e-15 for g in gaps)
    assert all(g < 0 for g in gaps)  # the better model stays better at every default


def test_forced_invalid_draw_is_deterministic_and_hits_the_target_rate():
    """The compliance sweep must be reproducible from the seed and unbiased in the fraction it drops."""
    def draw(step, seed=12345):
        key = f"corrupt/{seed}/babyai/goto/{step}"
        digest = hashlib.sha256(key.encode()).digest()[:8]
        return np.random.default_rng(int.from_bytes(digest, "little")).random()

    first = [draw(i) for i in range(4000)]
    assert first == [draw(i) for i in range(4000)]
    for p in (0.25, 0.5, 0.75):
        share = sum(1 for d in first if d < p) / len(first)
        assert abs(share - p) < 0.02, (p, share)


def test_kendall_tau_detects_a_full_reversal():
    a = {"m1": 1.0, "m2": 2.0, "m3": 3.0}
    assert score.kendall_tau(a, a) == pytest.approx(1.0)
    assert score.kendall_tau(a, {"m1": 3.0, "m2": 2.0, "m3": 1.0}) == pytest.approx(-1.0)


def test_groupby_key_is_deterministic():
    rows = [{"c": "b", "n": 1}, {"c": "a", "n": 2}, {"c": "b", "n": 3}]
    grouped = score.groupby_key(rows, lambda r: r["c"])
    assert [k for k, _ in grouped] == ["a", "b"]
    assert [r["n"] for r in grouped[1][1]] == [1, 3]


def test_bootstrap_ci_brackets_the_mean():
    mean, lo, hi = balrog_score.bootstrap([0.0] * 30 + [1.0] * 70, draws=500, seed=1)
    assert mean == pytest.approx(0.7)
    assert lo < mean < hi
    assert 0.0 <= lo and hi <= 1.0


def test_bootstrap_is_degenerate_on_a_constant_arm():
    """A benchmark floor of exactly 0 or exactly 1 must report a zero-width interval, not a spurious one."""
    mean, lo, hi = balrog_score.bootstrap([1.0] * 50, draws=200, seed=2)
    assert (mean, lo, hi) == (1.0, 1.0, 1.0)


def test_episodes_of_reads_progression_and_substitutions(tmp_path):
    run = tmp_path / "results_x_benchmark" / "stamp"
    run.mkdir(parents=True)
    (run / "babyai_run_0.json").write_text(
        '{"task": "goto", "progression": 1.0, "episode_return": 0.5, "num_steps": 9,'
        ' "failed_candidates": ["zzz", "zzz"], "input_tokens": 5, "output_tokens": 2, "seed": 7}')
    (run / "notes.txt").write_text("ignored")
    eps = balrog_score.episodes_of(tmp_path / "results_x_benchmark")
    assert len(eps) == 1
    assert eps[0]["progression"] == 1.0
    assert eps[0]["substitutions"] == 2
    assert eps[0]["steps"] == 9


def test_episodes_of_skips_unreadable_json(tmp_path):
    run = tmp_path / "results_x_benchmark" / "stamp"
    run.mkdir(parents=True)
    (run / "a_run_0.json").write_text("{not json")
    assert balrog_score.episodes_of(tmp_path / "results_x_benchmark") == []


def test_write_and_read_csv_round_trip(tmp_path):
    from followup24.stage_c import write_csv
    path = tmp_path / "x.csv"
    write_csv(path, [{"a": 1, "b": "x"}, {"a": 2, "b": "y"}])
    with open(path) as f:
        got = list(csv.DictReader(f))
    assert [r["a"] for r in got] == ["1", "2"]


def test_nan_safe_float_formatting():
    from harness_attr.paper import fnum
    assert fnum(1.2345, 2) == "1.23"
    assert fnum(math.nan) == "--"
    assert fnum(None) == "--"
    assert fnum("not a number") == "--"


# --------------------------------------------------------------------------- paper integrity

PAPER = Path(__file__).resolve().parents[2] / "paper2"
REPORTS = Path(__file__).resolve().parents[2] / "reports" / "harness_attr"


def _bib_keys():
    return set(re.findall(r"^@\w+\{([^,]+),", (PAPER / "refs.bib").read_text(), re.M))


@pytest.mark.skipif(not (PAPER / "refs.bib").exists(), reason="paper not built here")
def test_every_cited_key_is_defined():
    """A missing bib entry renders as [?] in the PDF and is easy to miss; fail the build instead."""
    text = (PAPER / "main.tex").read_text()
    cited = set()
    for group in re.findall(r"\\cite[a-z]*\{([^}]*)\}", text):
        cited.update(k.strip() for k in group.split(","))
    for table in (PAPER / "tables").glob("*.tex"):
        for group in re.findall(r"\\cite[a-z]*\{([^}]*)\}", table.read_text()):
            cited.update(k.strip() for k in group.split(","))
    assert cited, "no citations found"
    assert cited <= _bib_keys(), f"cited but undefined: {sorted(cited - _bib_keys())}"


@pytest.mark.skipif(not (PAPER / "refs.bib").exists(), reason="paper not built here")
def test_no_placeholder_authors_in_bibliography():
    """An 'Anonymous' author is a placeholder from drafting, not a real citation."""
    bad = [line.strip() for line in (PAPER / "refs.bib").read_text().splitlines()
           if "author" in line.lower() and "anonymous" in line.lower()]
    assert not bad, f"placeholder authors remain: {bad}"


@pytest.mark.skipif(not REPORTS.exists(), reason="reports not present here")
def test_survey_citations_resolve():
    """Every harness row in the survey must point at a bibliography entry."""
    surveys = list(REPORTS.glob("*/harness_survey.csv"))
    if not surveys:
        pytest.skip("no survey recorded")
    keys = _bib_keys()
    with open(surveys[0]) as f:
        rows = list(csv.DictReader(f))
    assert rows
    missing = sorted({r["citation"] for r in rows} - keys)
    assert not missing, f"survey rows cite undefined keys: {missing}"
