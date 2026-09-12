import copy
import itertools
import json
from dataclasses import replace

import numpy as np
import pytest

from rehab_benchmark.data import ROOT
from rehab_benchmark.environment import DoseEnvironment
from rehab_benchmark.evaluation import replay, run, validate_config
from rehab_benchmark.feasibility import make_planner, prepare_study, validate_study
from rehab_benchmark.model import Parameters
from rehab_benchmark.planning import FinitePriorPlanner, PlanningPrior, allocation, expected_values
from rehab_benchmark.policies import exact_oracle
from rehab_benchmark.representations import render


@pytest.fixture
def config():
    return json.loads((ROOT / "configs/experiments/cpu_information_pilot.json").read_text())


def test_generic_allocation_matches_brute_force():
    values = np.array([[0.2, 0.6, 1.0], [0.3, 0.7, 0.8], [0.1, 0.2, 0.9]])
    units = (1, 2, 4)
    actions, value = allocation(values, units, 7)
    feasible = [
        (sum(values[t, units.index(u)] for t, u in enumerate(a)), a)
        for a in itertools.product(units, repeat=3)
        if sum(a) <= 7
    ]
    assert value == pytest.approx(max(v for v, _ in feasible))
    assert sum(actions) <= 7 and min(actions) >= 1


def test_known_parameter_schedule_recovers_original_exact_oracle(config):
    episodes, _, contexts = prepare_study(config)
    for e in episodes:
        context = copy.deepcopy(contexts[e.key])
        from dataclasses import asdict

        context["candidates"] = [asdict(e.parameters)]
        planner = make_planner("prior_known_schedule", context, e)
        expected, _ = exact_oracle(e)
        env = DoseEnvironment(e, 101)
        actual = []
        while not env.terminated:
            _, _, _, info = env.step(planner.act(render(env.observe(), "vector"), "vector"))
            actual.append(info["executed_units"])
        assert tuple(actual) == expected


def test_unknown_gap_expectation_averages_retention_not_gap():
    p = Parameters(0.5, 0.2, 0.3, 3, 0.1, 0.001)
    prior = PlanningPrior((p,), (1, 9), (0.5, 0.5))
    expected = expected_values(prior, [1.0], 3, (0, 1), 1.0)
    tables = []
    for a, b in itertools.product((1, 9), repeat=2):
        tables.append(expected_values(prior, [1.0], 3, (0, 1), 1.0, (0, a, b)))
    np.testing.assert_allclose(expected, np.mean(tables, axis=0), atol=1e-12)
    assert expected[0, 1] > 0.2 + 0.3 * (np.exp(-5 / 3) + np.exp(-10 / 3))


def test_no_hidden_true_parameter_lookup_in_ordinary_planner(config):
    episodes, _, contexts = prepare_study(config)
    e = episodes[-1]
    altered = replace(e, parameters=Parameters(10, 5, 2, 500, 3, 1), gaps=(0, *([500.0] * 11)))
    a = make_planner("posterior_unknown_schedule", contexts[e.key], e)
    b = make_planner("posterior_unknown_schedule", contexts[e.key], altered)
    view = render(DoseEnvironment(e, 101).observe(), "vector")
    assert a.act(view, "vector") == b.act(view, "vector")
    assert a.prior == b.prior and a.known_schedule is None


def test_feedback_updates_posterior_from_completed_outcome_only(config):
    episodes, _, _ = prepare_study(config)
    p0, p1 = Parameters(0.1, 0, 0, 10, 0.01, 0), Parameters(1.0, 0, 0, 10, 0.01, 0)
    e = replace(episodes[0], parameters=p1)
    prior = PlanningPrior((p0, p1), (1,), (1.0,))
    planner = FinitePriorPlanner("posterior_unknown_schedule", prior)
    env = DoseEnvironment(e, 101)
    planner.act(render(env.observe(), "vector"), "vector")
    assert planner.diagnostics["posterior"] == [0.5, 0.5]
    env.step({"normalized_dose": 0.25})
    planner.act(render(env.observe(), "vector"), "vector")
    assert planner.diagnostics["posterior"][1] > 0.999


def test_homogeneous_prior_feedback_cannot_change_actions(config):
    episodes, _, contexts = prepare_study(config)
    e = episodes[0]  # homogeneous condition
    prior = make_planner("prior_unknown_schedule", contexts[e.key], e)
    posterior = make_planner("posterior_unknown_schedule", contexts[e.key], e)
    env = DoseEnvironment(e, 101)
    while not env.terminated:
        view = render(env.observe(), "vector")
        assert prior.act(view, "vector") == posterior.act(view, "vector")
        env.step(prior.act(view, "vector"))


def test_full_matrix_preflight_and_unsafe_limits(config):
    main = json.loads((ROOT / "configs/experiments/cpu_information_feasibility.json").read_text())
    assert validate_study(main)["transitions"] == 46080
    config["study"]["memory_limit_mib"] = 10000
    with pytest.raises(ValueError, match="resource cap"):
        validate_config(config)


def test_feasibility_end_to_end_parity_and_replay(config, tmp_path):
    config["study"]["conditions"] = config["study"]["conditions"][-1:]
    config["episodes"] = 2
    config["seeds"] = [101]
    path = run(config, tmp_path)
    assert replay(path) == 2 * 10 * 2 * 12
    assert all(row["mean"] == 0 for row in json.loads((path / "paired_metrics.json").read_text()))


def test_analytic_convolution_matches_seeded_rollout_difference(config):
    from rehab_benchmark.analytic_headroom import solve

    episodes, _, _ = prepare_study(config)
    for e in episodes:
        result = solve(e)
        utilities = []
        for actions in (result["oracle_action_units"], result["uniform_action_units"]):
            env = DoseEnvironment(e, 787)
            utilities.append(
                sum(env.step({"normalized_dose": u * e.dose_unit})[1] for u in actions)
            )
        assert utilities[0] - utilities[1] == pytest.approx(result["headroom"], abs=1e-12)
