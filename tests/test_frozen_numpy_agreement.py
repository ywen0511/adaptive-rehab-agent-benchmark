"""Isolate hash-verified PURE NumPy functions, without importing historical pipelines.

No torch imports, checkpoint deserialization, training, or original module top-level
code is executed. These are tiny golden reference calls, not historical experiments.
"""

import ast
import math

import numpy as np
import pytest

from rehab_benchmark.data import BUNDLE, verify_frozen_files
from rehab_benchmark.model import Belief, Parameters, filter_step, generate_step


def pure_functions(path, names, namespace):
    if not path.exists():
        pytest.skip("Frozen reference code is not hydrated")
    verify_frozen_files([path.relative_to(BUNDLE).as_posix()])
    tree = ast.parse(path.read_text())
    selected = [
        node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names
    ]
    assert {node.name for node in selected} == set(names)
    assert not any(
        isinstance(node, (ast.Import, ast.ImportFrom))
        for node in ast.walk(ast.Module(body=selected, type_ignores=[]))
    )
    isolated = ast.Module(body=selected, type_ignores=[])
    exec(compile(isolated, "frozen_pure_numpy_reference", "exec"), namespace)


def test_filter_matches_actual_frozen_numpy_function():
    namespace = {"np": np}
    pure_functions(BUNDLE / "src/adaptive_ssm_core.py", ["exact_ou_transition_numpy"], namespace)
    pure_functions(BUNDLE / "src/stage33_equilibrium_core.py", ["numpy_filter_episode"], namespace)
    gaps, doses, y, mask = (
        [0, 1e-10, 7, 100],
        [0, 0.2, 1.0, 0.5],
        [0.4, 0.9, 0.8, 0.6],
        [True, True, False, True],
    )
    p = Parameters(0.55, 0.4, 0.08, 30, 0.1, 0.001)
    expected = namespace["numpy_filter_episode"](
        dt=gaps,
        u=doses,
        y=y,
        tau=p.tau,
        kappa=p.kappa,
        direct=p.D,
        baseline=p.b,
        sigma=p.sigma,
        q=p.q,
        observation_gamma=0.3,
        learning_gamma=0.5,
        correction_mask=mask,
    )
    belief = Belief()
    for i in range(4):
        belief, prediction, innovation = filter_step(
            p, belief, gaps[i], doses[i], y[i] if mask[i] else None
        )
        assert prediction == pytest.approx(expected["prediction"][i], abs=1e-12)
        assert innovation == pytest.approx(expected["innovation_variance"][i], abs=1e-12)
        assert belief.mean == pytest.approx(expected["post_impulse_state"][i], abs=1e-12)


def test_generator_matches_actual_frozen_stage35_simulator():
    namespace = {"np": np, "math": math}
    pure_functions(
        BUNDLE / "src/run_stage35_simulation_representativeness.py",
        ["exact_step", "simulate_episode"],
        namespace,
    )
    gaps, doses = [0, 1, 7, 100], [1, 0.5, 0, 0.25]
    normals = [0.2, -0.7, 0.4, 0.8, -0.5, 0.3, 0.1, -0.2]

    class NoiseTape:
        def __init__(self):
            self.tape = iter(normals)

        def normal(self, size):
            assert size == 1
            return np.array([next(self.tape)])

    p = Parameters(0.55, 0.4, 0.08, 30, 0.1, 0.001)
    expected = namespace["simulate_episode"](
        {"n": 4, "train_n": 0, "dt": gaps, "u": doses},
        {
            "tau": p.tau,
            "kappa": p.kappa,
            "direct": p.D,
            "baseline": p.b,
            "sigma": p.sigma,
            "q": p.q,
        },
        0.3,
        0.5,
        1,
        NoiseTape(),
        heldout=False,
    )
    post = 0.0
    for i in range(4):
        actual = generate_step(p, post, gaps[i], doses[i], normals[2 * i], normals[2 * i + 1])
        # Source stores float32 draws; production scalar math preserves float64.
        assert actual.outcome == pytest.approx(float(expected[i, 0]), rel=1e-7, abs=1e-7)
        post = actual.post
