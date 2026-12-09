"""Compare target construction and deployment constraints against scalar enumeration."""

from functools import lru_cache

import numpy as np

from icaps27.test_study import synthetic
from icaps27.trigger_sensitivity import K, exact_values, spacing
from icaps27 import timing as tm


def test_exact_label_and_confirmation_against_all_call_paths():
    c = synthetic(n=6, budget=14, seed=7)
    tabs = c.planners({1, 5})
    tab, adv = tabs[1], tabs[5]["policy"]
    base = tab["policy"]

    @lru_cache(None)
    def best(t, b, k):
        if t == c.n:
            return 0 if k == 0 else -np.inf
        opts = []
        for call in (False, True):
            if call and (k == 0 or (c.n - t != k and tab["nlegal"][t, b] <= 1)):
                continue
            if not call and c.n - t == k:
                continue
            j = (adv if call else base)[t, b]
            opts.append(c.truth[t, j] + best(t + 1, b - c.units[j], k - int(call)))
        return max(opts)

    F = exact_values(c, tab, adv)
    x, y, w = tm.training_states(c, tab, F, K, tm.FEATURES, reviewer=adv)
    expected = []
    confirmations = 0
    for t, reachable in enumerate(c.reachable()):
        for b in reachable:
            for k in range(min(c.n - t, K) + 1):
                assert abs(F[t, k, b] - best(t, b, k)) < 1e-12
                if k and k < c.n - t and tab["nlegal"][t, b] > 1:
                    a, u = adv[t, b], base[t, b]
                    spend = c.truth[t, a] + best(t + 1, b - c.units[a], k - 1)
                    save = c.truth[t, u] + best(t + 1, b - c.units[u], k)
                    expected.append(1000 * (spend - save))
                    confirmations += int(a == u)
    assert confirmations > 0 and len(x) == len(y) and np.isclose(sum(w), 1)
    np.testing.assert_allclose(y, expected, rtol=0, atol=1e-10)


def test_spacing_keeps_duration_and_moves_only_shortest_block():
    gaps = (0, 15, 1, 14, 2, 13, 3, 12, 4, 11, 5, 10, 6, 9, 7, 8)
    early, middle = (spacing(gaps, s) for s in ("early", "middle"))
    assert early[1:6] == middle[6:11] == (1, 2, 3, 4, 5)
    assert sorted(early) == sorted(middle) == sorted(gaps)
    assert early[6:] == middle[1:6] + middle[11:]
