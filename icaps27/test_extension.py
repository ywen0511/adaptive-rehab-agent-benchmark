"""Check batched calendar evaluation independently of the population study."""

from itertools import combinations

import numpy as np
import pytest

from icaps27.extension import schedule_values
from icaps27.test_study import synthetic


@pytest.mark.parametrize("quota", [1, 2, 4])
def test_calendar_enumeration_preserves_each_trajectory(quota):
    case = synthetic(seed=7)
    plans = case.planners({1, 5})
    base, reviewer = plans[1]["policy"], plans[5]["policy"]
    schedules = list(combinations(range(case.n), quota))
    actual = schedule_values(case, base, reviewer, schedules)
    expected = [case.scheduled(base, reviewer, set(s))[0] for s in schedules]
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)
    ceiling = case.ceilings(base, quota, reviewer)[0][0, quota, case.B]
    assert max(actual) <= ceiling + 1e-12


def test_identical_reviewer_ties_every_calendar():
    case = synthetic(seed=3)
    policy = case.planners({1})[1]["policy"]
    schedules = list(combinations(range(case.n), 2))
    expected = case.rollout(case.follow(policy))
    values = schedule_values(case, policy, policy, schedules)
    np.testing.assert_allclose(values, expected, rtol=0, atol=1e-12)
