"""Independent checks of the announced-gap conditioning and information boundary."""

from dataclasses import replace
from itertools import product

import numpy as np

from followup24.permissions import planning_prior
from icaps27.appointment_updates import RollingPlanner, futures
from icaps27.test_study import synthetic
from rehab_benchmark.planning import expected_values


def fixture():
    ep = replace(synthetic().e, gaps=(0.0, *range(1, 16)), budget_units=38)
    params = vars(ep.parameters)
    ctx = dict(
        candidate_probabilities=[1.0],
        candidates=[params],
        gap_values=[2.0, 6.0],
        gap_probabilities=[0.5, 0.5],
    )
    return ep, ctx


def test_conditional_forecast_and_cached_policies():
    ep, ctx = fixture()
    prior = planning_prior(ctx, ep.initialization)
    planner = RollingPlanner(ep, ctx, np.array([2.0, 6.0]))
    base, review, margin = planner.tables(ep.gaps)
    for t in (0, 5, 12, 14, 15):
        g = ep.gaps[t + 1] if t < 15 else 0.0
        full = planner.forecast.copy()
        full[t] = planner.values_now(t, g)
        slow = planner.ordinary.planners({1, 8}, values=full)
        np.testing.assert_array_equal(base[t], slow[1]["policy"][t])
        np.testing.assert_array_equal(review[t], slow[8]["policy"][t])
        for b in np.flatnonzero(slow[1]["nlegal"][t] > 1):
            true_margin = (slow[1]["top"][t, b] - slow[1]["second"][t, b]) * 1000
            np.testing.assert_allclose(margin[t, b], true_margin, atol=1e-10)
        if t == 12:
            # Integrate the two unknown suffix gaps explicitly under the independent gap law.
            full_info = [
                expected_values(prior, [1.0], 4, ep.action_units, ep.dose_unit, [0.0, g, *suffix])[
                    0
                ]
                / 16
                for suffix in product((2.0, 6.0), repeat=2)
            ]
            np.testing.assert_allclose(full[t], np.mean(full_info, axis=0), rtol=1e-12, atol=1e-14)


def test_versions_have_shared_initial_information():
    ep, ctx = fixture()
    p = RollingPlanner(ep, ctx, np.array([2.0, 6.0]))
    versions = futures(ep.gaps)
    assert len(set(versions)) == 3 and len({v[:3] for v in versions}) == 1
    cache = [p.tables(v) for v in versions]
    for t in range(15):
        for i, j in product(range(3), repeat=2):
            if versions[i][t + 1] == versions[j][t + 1]:
                for m in range(3):
                    np.testing.assert_array_equal(cache[i][m][t], cache[j][m][t])
