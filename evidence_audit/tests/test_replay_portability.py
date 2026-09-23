"""State identity is an exact hash, so it is not portable across float environments.

Synthetic only. These tests record a design property discovered during the receiving acceptance
of 2026-09-23: replaying the closed loop under the repository's locked environment
(Python 3.11.16 / numpy 2.4.6) failed to reproduce 276 of 2048 recorded state hashes produced
under the environment that generated them (Python 3.12.14 / numpy 2.3.5), while every scalar
agreed to within one unit in the last place (max relative difference 2.189e-16).

Nothing here asserts that a tolerance *should* be adopted. It pins the current behaviour so that
a silent change of `canonical_hash` to a rounding or tolerant comparison is caught, and so the
portability limit is visible in the test suite rather than only in a report.
"""

import math

from rehab_benchmark.representations import canonical_hash

def _record(elapsed_days):
    from rehab_benchmark.environment import Record

    return Record(
        task_code=1,
        visit=2,
        horizon=8,
        gap_days=7.0,
        elapsed_days=elapsed_days,
        dose_unit=0.25,
        initial_budget_units=40,
        remaining_budget_units=31,
        action_units=(0, 1, 2, 3),
        action_mask=(True, True, True, False),
        history=((0.0, 0.0, 0.5, 54.9972196473),),
        padding_mask=(True,),
    )


def test_one_ulp_changes_the_state_hash():
    """A single last-bit difference produces a different state identity."""
    base = 54.9972196473
    nudged = math.nextafter(base, math.inf)
    assert base != nudged
    assert abs(nudged - base) / base < 1e-15  # one ULP, far below any physical tolerance
    assert canonical_hash(_record(base)) != canonical_hash(_record(nudged))


def test_state_hash_is_stable_for_identical_input():
    """The hash is deterministic within one environment; only cross-environment drift breaks it."""
    base = 54.9972196473
    assert canonical_hash(_record(base)) == canonical_hash(_record(base))


def test_one_ulp_is_within_the_outcome_tolerance():
    """The same difference that breaks state identity passes the 1e-9 outcome comparison.

    This is the whole asymmetry: outcomes are compared with a tolerance and agree, while state
    identity is compared exactly and does not. Whether that asymmetry is intended is an owner
    decision recorded in reports/receiving_acceptance/.../REPLAY_PORTABILITY.md.
    """
    base = 54.9972196473
    nudged = math.nextafter(base, math.inf)
    assert abs(nudged - base) <= 1e-9
