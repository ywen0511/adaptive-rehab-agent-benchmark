"""Independent checks of the study driver on synthetic cases (no restricted inputs needed)."""

from itertools import combinations

import numpy as np
import pytest

from icaps27 import timing as tm
from icaps27.planner import Case, brute_force
from rehab_benchmark.environment import Episode
from rehab_benchmark.model import Parameters
from rehab_benchmark.planning import allocation


def synthetic(n=6, budget=14, seed=0, units=(1, 2, 3, 5)):
    rng = np.random.default_rng(seed)
    gaps = (0.0,) + tuple(float(g) for g in rng.integers(1, 15, size=n - 1))
    p = Parameters(1.0, float(rng.uniform(.05, .5)), float(rng.uniform(.01, .2)), float(rng.uniform(3, 40)), .3, .01)
    e = Episode("synthetic", "synthetic_patient", 0, p, gaps, units, 0.05, budget, history_length=16)
    forecast = rng.uniform(0.0, 0.02, size=(n, len(units))).cumsum(axis=1)  # increasing in dose, otherwise arbitrary
    return Case(e, forecast=forecast)


@pytest.mark.parametrize("seed", range(6))
def test_ceilings_match_bruteforce_and_endpoints(seed):
    c = synthetic(seed=seed)
    tabs = c.planners({1, 2, 3, c.n})
    assert c.check_full(tabs[c.n])
    for H in (1, 2, 3):
        base = tabs[H]["policy"]
        F, act, spent = c.ceilings(base, c.n)
        bf = brute_force(c, base, c.n)
        assert np.allclose(F[0, :, c.B], bf, atol=1e-12)
        base_ret = c.rollout(c.follow(base))
        assert abs(F[0, 0, c.B] - base_ret) < 1e-12
        assert abs(F[0, c.n, c.B] - c.vstar[0, c.B]) < 1e-12
        assert np.all(np.diff(F[0, :, c.B]) >= -1e-12)
        for k in range(c.n + 1):
            acts, calls = c.witness(F, act, spent, k)
            assert len(calls) <= k and abs(c.rollout(acts) - F[0, k, c.B]) < 1e-12
        rev = tabs[c.n]["policy"]
        Fr, _, _ = c.ceilings(base, 2, rev)
        assert np.all(Fr[0, :, c.B] <= F[0, :3, c.B] + 1e-12)
        exhaustive = max([base_ret] + [c.scheduled(base, rev, {t})[0] for t in range(c.n)]
                         + [c.scheduled(base, rev, set(p))[0] for p in combinations(range(c.n), 2)])
        assert abs(exhaustive - Fr[0, 2, c.B]) < 1e-12


def test_window_is_monotone_under_fixed_forecast():
    c = synthetic(n=8, budget=20, seed=3)
    tabs = c.planners(set(range(1, 9)))
    roots = [tabs[h]["top"][0, c.B] for h in range(1, 9)]
    assert np.all(np.diff(roots) >= -1e-12)
    assert abs(roots[-1] - allocation(c.forecast, c.units, c.B)[1]) < 1e-12


def test_ridge_recovers_linear_signal_and_ignores_constants():
    rng = np.random.default_rng(0)
    X = np.column_stack([rng.normal(size=200), np.ones(200), rng.normal(size=200)])
    y = 2 * X[:, 0] - X[:, 2] + 0.5
    m = tm.Ridge(("a", "c", "b"), 1e-9).fit(X, y, np.ones(200))
    assert m.coef[1] == 0.0
    assert np.allclose(m.score(X), y, atol=1e-6)


def test_intake_distance_components():
    a = (1, 40, (True, True, False))
    b = (2, 50, (True, False, False, True))
    assert tm.intake_distance(a, b, 10.0) == pytest.approx(1 + 1 + 2 / 4)
    assert tm.intake_distance(a, a, 0.0) == 0.0


def test_state_rule_respects_quota_and_forced_visits():
    c = synthetic(n=8, budget=20, seed=5)
    tabs = c.planners({1, 8})

    class Never:
        def score(self, X):
            return np.full(len(X), -1e9)

    total, calls, forced = tm.run_state_rule(c, tabs[1], tabs[8]["policy"], 2, Never(), 0.0, tm.FEATURES)
    assert calls == [6, 7] and forced == 2
    total, calls, forced = tm.run_state_rule(c, tabs[1], tabs[8]["policy"], 2, Never(), 0.0, tm.FEATURES, optional=True)
    assert calls == [] and forced == 0
