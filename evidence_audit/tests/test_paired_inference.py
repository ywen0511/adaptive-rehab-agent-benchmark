"""The interval procedure is checked against exact cases and synthetic data with known structure."""
from __future__ import annotations

import numpy as np
import pytest

from evidence_audit.paired_inference import single_replicate_legacy, two_stage


def test_point_estimate_is_exact_on_a_hand_case():
    M = [[1.0, 0.0], [1.0, 1.0]]      # world means 1.0 and 0.5
    F = [[0.0, 0.0]]
    point, lo, hi, info = two_stage(M, F, ["t", "t"], stratify=False, draws=200)
    assert point == pytest.approx(0.75)
    assert info["model_replicates"] == 2 and info["floor_replicates"] == 1


def test_zero_variance_data_gives_a_degenerate_interval():
    M = [[0.5] * 20, [0.5] * 20]
    F = [[0.2] * 20]
    point, lo, hi, _ = two_stage(M, F, ["t"] * 20, stratify=False, draws=300)
    assert point == pytest.approx(0.3)
    assert lo == pytest.approx(0.3) and hi == pytest.approx(0.3)


def test_centre_and_spread_agree_unlike_the_legacy_procedure():
    """The defect: the legacy interval is wider because it draws one replicate but centres on two."""
    rng = np.random.default_rng(0)
    N = 200
    world = rng.normal(0, 1.0, N)
    M = np.array([world + rng.normal(0, 1.0, N) for _ in range(2)])   # large within-world noise
    F = np.zeros((1, N))
    _, lo_new, hi_new, _ = two_stage(M, F, ["t"] * N, stratify=False, draws=800)
    _, lo_old, hi_old, = single_replicate_legacy(M, F, ["t"] * N, stratify=False, draws=800)[:3]
    assert (hi_new - lo_new) < (hi_old - lo_old), "two-stage should be tighter than one-replicate"


def test_stratification_preserves_a_fixed_task_mixture():
    """With very different task means, stratified resampling must not reweight the mixture."""
    tasks = ["a"] * 50 + ["b"] * 50
    vals = np.array([1.0] * 50 + [0.0] * 50)
    M = np.array([vals, vals])
    F = np.zeros((1, 100))
    point, lo, hi, _ = two_stage(M, F, tasks, stratify=True, draws=500)
    assert point == pytest.approx(0.5)
    assert hi - lo < 1e-9, "a fixed 50/50 mixture of constants has no sampling variation"
    _, lo_u, hi_u, _ = two_stage(M, F, tasks, stratify=False, draws=500)
    assert hi_u - lo_u > 0.05, "unstratified resampling reweights the mixture and adds variance"


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_legacy_estimator_avoids_catastrophic_undercoverage_in_one_cell_noise_case(seed):
    """An 80% floor is only a regression alarm, not certification of nominal 95% coverage."""
    rng = np.random.default_rng(seed)
    truth, N, R = 0.30, 60, 2
    covered = 0
    trials = 60
    for _ in range(trials):
        world = rng.normal(0, 0.5, N)
        M = np.array([truth + world + rng.normal(0, 0.3, N) for _ in range(R)])
        F = np.array([world + rng.normal(0, 0.3, N) for _ in range(R)])
        point, lo, hi, _ = two_stage(M, F, ["t"] * N, stratify=False, draws=400,
                                     seed=int(rng.integers(1 << 30)))
        covered += lo <= truth <= hi
    assert covered >= int(0.80 * trials), f"coverage {covered}/{trials} is far below nominal"


def test_floor_replication_is_reported_without_asserting_it_must_widen():
    rng = np.random.default_rng(7)
    N = 120
    M = np.array([rng.normal(0.3, 0.2, N) for _ in range(2)])
    F1 = np.array([rng.normal(0.0, 0.4, N)])
    F5 = np.array([rng.normal(0.0, 0.4, N) for _ in range(5)])
    _, lo1, hi1, i1 = two_stage(M, F1, ["t"] * N, stratify=False, draws=600)
    _, lo5, hi5, i5 = two_stage(M, F5, ["t"] * N, stratify=False, draws=600)
    assert i1["conditional_on_single_floor_realisation"] is True
    assert i1["floor_variance_identified"] is False
    assert i5["floor_variance_identified"] is True
    assert i5["within_world_floor_sd"] is not None


def test_mismatched_world_counts_are_refused():
    with pytest.raises(ValueError, match="worlds"):
        two_stage([[1.0, 2.0]], [[1.0]], ["t", "t"], stratify=False, draws=10)
