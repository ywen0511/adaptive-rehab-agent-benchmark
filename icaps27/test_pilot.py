from itertools import product

import numpy as np

from .cpu_pilot import ceilings, proposals, scheduled_value


def test_own_prefix_oracle_and_tail():
    values = np.array([[1.0, 2.0], [0.0, 5.0], [0.0, 1.0], [2.0, 6.0]])
    true_values = values[::-1]
    units, budget = (1, 2), 6
    p, full = proposals(values, units, budget, (1, 3, 4))
    paths = [seq for seq in product(range(2), repeat=4) if sum(units[j] for j in seq) <= budget]
    assert full == max(sum(values[t, j] for t, j in enumerate(seq)) for seq in paths)
    for restricted in (False, True):
        bounds = ceilings(true_values, units, budget, p[1], p[3] if restricted else None)
        for k in range(5):
            feasible = []
            for seq in paths:
                b, changes, allowed = budget, 0, True
                for t, j in enumerate(seq):
                    if j != p[1][t, b]:
                        changes += 1
                        allowed &= not restricted or j == p[3][t, b]
                    b -= units[j]
                if allowed and changes <= k:
                    feasible.append(sum(true_values[t, j] for t, j in enumerate(seq)))
            assert bounds[k] == max(feasible)
    assert bounds[0] == scheduled_value(true_values, units, budget, p[1], p[3], ())
