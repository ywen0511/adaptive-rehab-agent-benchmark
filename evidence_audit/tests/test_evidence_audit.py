"""The eight regressions required by the correction plan.

Each test fixes a specific defect found in the reviewed analysis, on a panel whose correct answer is
known by construction rather than by re-running the code under test.
"""

from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from evidence_audit import fixture, guards, rank_flips, selection, source_accounting

REPO = Path(__file__).resolve().parents[2]


def _write(rows, tmp_path, name="records.csv"):
    return fixture.write(rows, tmp_path / name)


# --------------------------------------------------------------------- 1
def test_conditional_and_unconditional_fallback_losses_differ(tmp_path):
    """E[L_default | invalid] is not E[L_default] and neither is the null-agent return."""
    path = _write(fixture.selection_panel(), tmp_path)
    rows = list(csv.DictReader(open(path)))
    easy = [r for r in rows if r["model_id"] == "easy_only"]
    all_states = np.mean([float(r["default_conditional_regret"]) for r in easy])
    on_invalid = np.mean([float(r["default_conditional_regret"]) for r in easy
                          if not int(r["first_valid"])])
    assert all_states == pytest.approx(0.55)   # (0.2 x 4 + 0.9 x 4) / 8
    assert on_invalid == pytest.approx(0.90)   # only the hard records are invalid
    assert on_invalid != pytest.approx(all_states), (
        "the failure-state conditional mean must not be substituted for the all-state mean; "
        "this substitution is what invalidated the retired inversion analysis")


# --------------------------------------------------------------------- 2
def test_two_and_three_source_identities_and_degenerate_rates(tmp_path):
    """Two-source identity for no-repair, three-source with repair, and v=0 / v=1 handling."""
    prod = tmp_path / "prod.csv"
    prod.write_text("model_id,condition,protocol,default,agent,view,measured_regret\n")

    rep = _write(fixture.repair_panel(), tmp_path, "repair.csv")
    s = source_accounting.analyse(rep, prod, tmp_path / "out_repair")
    assert s["three_source_max_abs_error_all_protocols"] < 1e-12
    assert s["source_label_agreement_min"] == 1.0

    deg = _write(fixture.degenerate_panel(), tmp_path, "deg.csv")
    source_accounting.analyse(deg, prod, tmp_path / "out_deg")
    out = list(csv.DictReader(open(tmp_path / "out_deg" / "source_accounting.csv")))
    never = [r for r in out if r["model_id"] == "never"][0]
    always = [r for r in out if r["model_id"] == "always"][0]
    # v = 0: no valid-only score exists, and it must be NA rather than 0 or a perfect value.
    assert never["valid_only_regret"] == "NA"
    assert float(never["valid_rate"]) == 0.0
    assert float(never["measured_regret"]) == pytest.approx(0.5)
    # v = 1: the fallback-on-invalid mean is undefined instead.
    assert always["fallback_on_invalid_regret"] == "NA"
    assert float(always["measured_regret"]) == pytest.approx(0.25)


# --------------------------------------------------------------------- 3
def test_actual_default_flip_matches_hand_computation(tmp_path):
    """A constructed pair flips between two real defaults, and the direction is the hand-computed one."""
    path = _write(fixture.two_default_panel(), tmp_path)
    rank_flips.analyse(path, tmp_path / "out", replicates=200)
    rows = list(csv.DictReader(open(tmp_path / "out" / "rank_flip_observed.csv")))
    row = [r for r in rows if {r["model_a"], r["model_b"]} == {"a", "b"}][0]
    gaps = {row["default_1"]: float(row["gap_default_1"]),
            row["default_2"]: float(row["gap_default_2"])}
    # a is constant at 0.30; b is 0.10 under the cheap fallback and 0.50 under the dear one.
    assert gaps["cheap"] == pytest.approx(0.30 - 0.10)
    assert gaps["dear"] == pytest.approx(0.30 - 0.50)
    assert int(row["observed_flip"]) == 1


def test_common_constant_loss_threshold_can_disagree_with_actual_scoring(tmp_path):
    """The retired affine threshold, fed all-state means, can point the wrong way."""
    path = _write(fixture.selection_panel(), tmp_path)
    rows = list(csv.DictReader(open(path)))
    stats = {}
    for m in ("easy_only", "broad"):
        g = [r for r in rows if r["model_id"] == m]
        v = np.mean([int(r["first_valid"]) for r in g])
        vo = [float(r["model_conditional_regret"]) for r in g if int(r["first_valid"])]
        stats[m] = (v, float(np.mean(vo)))
    (va, ma), (vb, mb) = stats["easy_only"], stats["broad"]
    ell_star = (vb * mb - va * ma) / (vb - va)
    all_state_mean = float(np.mean([float(r["default_conditional_regret"]) for r in rows]))
    # The threshold is expressed in failure-state units; comparing it against an all-state mean is
    # the category error the retired analysis made. Assert only that they are not interchangeable.
    assert not math.isclose(ell_star, all_state_mean, rel_tol=1e-6)


# --------------------------------------------------------------------- 4
def test_selection_bias_counterexample_and_coverage(tmp_path):
    """A model valid only on easy records wins on the conditional mean but not on the full panel."""
    path = _write(fixture.selection_panel(), tmp_path)
    selection.analyse(path, tmp_path / "out", replicates=100)
    cov = {r["model_id"]: r for r in csv.DictReader(open(tmp_path / "out" / "coverage_by_model.csv"))}
    assert float(cov["easy_only"]["valid_rate"]) == pytest.approx(0.5)
    assert float(cov["broad"]["valid_rate"]) == pytest.approx(1.0)
    assert float(cov["easy_only"]["valid_only_regret"]) == pytest.approx(0.10)
    assert float(cov["broad"]["valid_only_regret"]) == pytest.approx(0.30)
    # The conditional statistic prefers easy_only ...
    assert float(cov["easy_only"]["valid_only_regret"]) < float(cov["broad"]["valid_only_regret"])
    # ... while on the full panel with the fallback counted, broad is better.
    rows = list(csv.DictReader(open(path)))
    def measured(m):
        g = [r for r in rows if r["model_id"] == m]
        return float(np.mean([float(r["executed_conditional_regret"]) for r in g]))
    assert measured("broad") < measured("easy_only")


def test_tau_b_handles_ties_and_is_undefined_for_one_model():
    assert selection.kendall_tau_b({"a": 1.0, "b": 2.0}, {"a": 1.0, "b": 2.0}) == pytest.approx(1.0)
    assert selection.kendall_tau_b({"a": 1.0, "b": 2.0}, {"a": 2.0, "b": 1.0}) == pytest.approx(-1.0)
    tied = selection.kendall_tau_b({"a": 1.0, "b": 1.0, "c": 2.0}, {"a": 1.0, "b": 2.0, "c": 3.0})
    assert -1.0 <= tied <= 1.0            # defined and bounded despite the tie
    assert math.isnan(selection.kendall_tau_b({"a": 1.0}, {"a": 1.0}))


# --------------------------------------------------------------------- 5
def test_cluster_pairing_does_not_inflate_independent_units(tmp_path):
    """Repeated records must not be counted as new patients.

    The panel is heterogeneous across patients, so the cluster bootstrap has real variance. We then
    duplicate every record twice: once keeping the duplicate inside its original patient (no new
    information), and once relabelling it as a fresh patient (the inflation error). Correct pairing
    must leave the interval essentially unchanged in the first case and is expected to narrow it in
    the second, which is exactly the mistake the plan warns against.
    """
    base = fixture.heterogeneous_panel()
    within, across = [], []
    for r in base:
        within.append(r); across.append(r)
        c1 = dict(r); c1["record"] = int(r["record"]) + 100
        within.append(c1)                                  # same patient, repeated record
        c2 = dict(r); c2["record"] = int(r["record"]) + 100
        c2["patient_cluster"] = r["patient_cluster"] + "_dup"   # wrongly a new patient
        across.append(c2)

    def width(rows, name):
        out = tmp_path / (name + ".out")
        rank_flips.analyse(_write(rows, tmp_path, name + ".csv"), out, replicates=600)
        row = [r for r in csv.DictReader(open(out / "rank_flip_observed.csv"))
               if {r["model_a"], r["model_b"]} == {"a", "b"}][0]
        return float(row["gap_1_ci_hi"]) - float(row["gap_1_ci_lo"])

    w_base = width(base, "base")
    w_within = width(within, "within")
    w_across = width(across, "across")
    assert w_base > 0.01, f"fixture must have real cluster variance, got {w_base}"
    # Repeating records inside their own patients adds no information.
    assert w_within == pytest.approx(w_base, rel=0.25), (w_base, w_within)
    # Relabelling the repeats as new patients wrongly narrows the interval.
    assert w_across < 0.85 * w_base, (w_base, w_across)


# --------------------------------------------------------------------- 6
def test_unused_fallback_cannot_change_the_executed_series(tmp_path):
    """If a model is valid everywhere, every default must give an identical executed series."""
    rows = []
    for rec in range(6):
        for dk, ldef in (("cheap", 0.1), ("dear", 0.9), ("wild", 42.0)):
            rows.append(fixture.row("always", rec, f"p{rec // 2}", valid=True, lmodel=0.2,
                                    ldefault=ldef, default=dk))
    path = _write(rows, tmp_path)
    losses, _, _, _ = rank_flips.load(path)
    series = {k[4]: [v for _, v in sorted(d.items())] for k, d in losses.items()}
    assert series["cheap"] == series["dear"] == series["wild"]


# --------------------------------------------------------------------- 7
def test_component_tampering_is_caught_by_the_recomputed_identity(tmp_path):
    """Editing a stored executed loss breaks the identity even though the file hashes fine."""
    prod = tmp_path / "prod.csv"
    prod.write_text("model_id,condition,protocol,default,agent,view,measured_regret\n")
    rows = fixture.repair_panel()
    path = _write(rows, tmp_path, "clean.csv")
    clean = source_accounting.analyse(path, prod, tmp_path / "out_clean")
    assert clean["three_source_max_abs_error_all_protocols"] < 1e-12

    tampered = list(csv.DictReader(open(path)))
    tampered[0]["executed_conditional_regret"] = str(
        float(tampered[0]["executed_conditional_regret"]) + 0.5)
    out = tmp_path / "tampered.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(tampered[0].keys()))
        w.writeheader(); w.writerows(tampered)
    # The file is internally consistent and would hash cleanly against itself; the identity, which
    # is recomputed from the components, is what detects the edit.
    bad = source_accounting.analyse(out, prod, tmp_path / "out_bad")
    assert bad["three_source_max_abs_error_all_protocols"] > 1e-3


def test_source_label_tampering_is_detected(tmp_path):
    prod = tmp_path / "prod.csv"
    prod.write_text("model_id,condition,protocol,default,agent,view,measured_regret\n")
    rows = list(csv.DictReader(open(_write(fixture.repair_panel(), tmp_path, "r.csv"))))
    rows[0]["executed_source"] = "repair"        # was model_first
    out = tmp_path / "bad_labels.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    s = source_accounting.analyse(out, prod, tmp_path / "o")
    assert s["source_label_agreement_min"] < 1.0


# --------------------------------------------------------------------- 8
def test_guards_reject_oversize_and_overlong_requests(tmp_path):
    ledger = guards.Ledger(tmp_path / "led.jsonl", "t")
    with pytest.raises(ValueError):
        guards.run_job(ledger, job="j", purpose="p", question="q", stopping_rule="s",
                       argv=[sys.executable, "-c", "pass"], expected_seconds=1,
                       mem_gib_limit=guards.MAX_MEM_GIB + 1)
    with pytest.raises(ValueError):
        guards.run_job(ledger, job="j", purpose="p", question="q", stopping_rule="s",
                       argv=[sys.executable, "-c", "pass"], expected_seconds=1,
                       seconds_limit=guards.JOB_SECONDS + 1)


def test_guard_terminates_a_job_that_exceeds_its_wall_limit(tmp_path):
    ledger = guards.Ledger(tmp_path / "led.jsonl", "t")
    rec = guards.run_job(ledger, job="sleeper", purpose="p", question="q", stopping_rule="s",
                         argv=[sys.executable, "-c", "import time; time.sleep(30)"],
                         expected_seconds=1, seconds_limit=2)
    assert rec.status == "timeout"
    assert rec.seconds < 10
    assert json.loads((tmp_path / "led.jsonl").read_text().splitlines()[-1])["gpu_seconds"] == 0.0


def test_cpu_entry_point_refuses_when_the_policy_is_unlocked(tmp_path):
    good = tmp_path / "locked.json"
    good.write_text(json.dumps({"live_model_calls": False, "gpu_execution": False}))
    assert guards.assert_cpu_only(good) is True
    bad = tmp_path / "unlocked.json"
    bad.write_text(json.dumps({"live_model_calls": False, "gpu_execution": True}))
    with pytest.raises(RuntimeError, match="gpu_execution"):
        guards.assert_cpu_only(bad)


def test_single_thread_env_disables_gpu_visibility():
    env = guards.single_thread_env()
    for var in guards.SINGLE_THREAD_VARS:
        assert env[var] == "1"
    assert env["CUDA_VISIBLE_DEVICES"] == ""


def test_reproduce_entry_point_runs_from_outside_the_repo(tmp_path):
    """The documented CPU-only entry point must work with an external working directory."""
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, "-m", "evidence_audit.reproduce", "--repo", str(REPO),
         "--run-id", "fixture_demo", "--fixture", "--out", str(out), "--replicates", "100"],
        cwd=str(tmp_path), capture_output=True, text=True,
        env={**guards.single_thread_env(), "PYTHONPATH": str(REPO)})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    summary = json.loads((out / "reproduce_summary.json").read_text())
    assert summary["mode"] == "fixture"
    assert "SOFTWARE VALIDATION" in summary["disclaimer"].upper()
