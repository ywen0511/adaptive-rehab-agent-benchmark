import copy
import itertools
import json
from dataclasses import asdict, replace

import numpy as np
import pandas as pd
import pytest

from rehab_benchmark.environment import DoseEnvironment, Episode
from rehab_benchmark.language_variants import CONDITIONS, decode_material, material
from rehab_benchmark.model import Parameters
from rehab_benchmark.night_atlas import schedules, select
from rehab_benchmark.night_decomposition import decompose
from rehab_benchmark.night_priors import common_predictions, planner, prepare, simulate
from rehab_benchmark.planning import PlanningPrior
from rehab_benchmark.representations import render


def example():
    return Episode(
        "example",
        "patient",
        0,
        Parameters(0.6, 0.15, 0.25, 40, 0.05, 0.001),
        (0.0, 1.0, 2.0, 7.0),
        (0, 1, 2, 4),
        0.25,
        5,
        4,
        zero_is_research_action=True,
    )


def test_night_convolution_oracle_bruteforce_and_noise_cancellation():
    e = example()
    result = schedules(e)
    all_values = []
    for actions in itertools.product(e.action_units, repeat=4):
        if sum(actions) <= e.budget_units:
            env = DoseEnvironment(e, 555)
            all_values.append(
                sum(env.step({"normalized_dose": u * e.dose_unit})[1] for u in actions)
            )
    optimum = max(all_values)
    for name, row in result["schedules"].items():
        env = DoseEnvironment(e, 555)
        total = sum(env.step({"normalized_dose": u * e.dose_unit})[1] for u in row["actions"])
        assert optimum - total == pytest.approx(
            result["schedules"]["oracle"]["value"] - row["value"], abs=1e-12
        )
    assert result["headroom"] == pytest.approx(
        result["direct_gap"] + result["persistent_gap"], abs=1e-12
    )


def test_sampling_uses_no_headroom_and_is_reproducible_under_row_order():
    d = pd.DataFrame(
        [
            {
                "episode_id": f"e{i}",
                "uid": f"u{i}",
                "task": f"t{i % 2}",
                "visits": 25 + i,
                "median_gap": i % 7,
                "parameter_index": i % 3,
            }
            for i in range(60)
        ]
    )
    full, selected = select(d)
    _, other = select(d.sample(frac=1, random_state=9))
    assert selected.episode_id.tolist() == other.episode_id.tolist()
    assert len(selected) == 24 and selected.uid.nunique() == 24
    assert full.selected.sum() == 24
    assert set(selected.columns) == set(full.columns)


@pytest.mark.parametrize("condition", CONDITIONS)
def test_variant_inverse_information_and_repeatability(condition):
    env = DoseEnvironment(example(), 919)
    for _ in range(3):
        env.step({"normalized_dose": 0.25})
    record = env.observe()
    row = material(record, condition, 7)
    assert row == material(record, condition, 7)
    assert decode_material(row["vector"], "vector") == row["transformed_record"]
    assert decode_material(row["language"], "language") == row["transformed_record"]
    assert row["canonical_record"] == json.loads(json.dumps(asdict(record)))
    if condition not in {"rounded_outcomes_1dp", "missing_outcomes_half"}:
        assert row["transformed_record"] == row["canonical_record"] and not row["changes"]
    for forbidden in ("parameters", "tau", "kappa", "future_gaps", "optimal_action", "patient_id"):
        assert forbidden not in json.dumps(row["language"])
    assert row["transformed_record"]["action_mask"] == list(record.action_mask)
    assert row["transformed_record"]["remaining_budget_units"] == record.remaining_budget_units


def test_material_missingness_is_not_observed_zero_and_extra_fields_rejected():
    env = DoseEnvironment(example(), 1)
    env.step({"normalized_dose": 0.25})
    row = material(env.observe(), "missing_outcomes_half", 3)
    assert row["transformed_record"]["history"][-1][3] is None
    bad = copy.deepcopy(row["language"])
    bad["text"] += "\nFuture outcome: 1"
    with pytest.raises(ValueError):
        decode_material(bad, "language")


def test_multicandidate_weights_and_no_hidden_lookup():
    plan, contexts = prepare()
    raw = plan[0]
    e = Episode(**{**raw, "parameters": Parameters(**raw["parameters"])})
    c = contexts[e.key]
    a = planner("posterior_unknown_schedule", c, e)
    b = planner(
        "posterior_unknown_schedule", c, replace(e, parameters=Parameters(5, 4, 3, 2, 1, 1))
    )
    view = render(DoseEnvironment(e, 1).observe(), "vector")
    assert a.act(view, "vector") == b.act(view, "vector")
    assert a.prior == b.prior and len(a.prior.candidates) == 9
    np.testing.assert_allclose(a.diagnostics["posterior"], c["candidate_probabilities"])
    assert sum(not x["truth_in_support"] for x in contexts.values()) == 40
    with pytest.raises(ValueError):
        PlanningPrior(
            (e.parameters, e.parameters), (1.0,), (1.0,), candidate_probabilities=(1.0, 0.0)
        )


def test_multicandidate_vector_track_a_decisions_and_common_prediction():
    plan, contexts = prepare()
    e = Episode(**{**plan[0], "parameters": Parameters(**plan[0]["parameters"])})
    c, env = contexts[e.key], DoseEnvironment(e, 2)
    for _ in range(12):
        r = env.observe()
        a, b = (
            planner("posterior_unknown_schedule", c, e),
            planner("posterior_unknown_schedule", c, e),
        )
        action = a.act(render(r, "vector"), "vector")
        assert action == b.act(render(r, "language_track_a"), "language_track_a")
        assert a.diagnostics == b.diagnostics
        predictions = common_predictions(r, c, action["normalized_dose"])
        assert predictions["posterior_weight_mean"] == pytest.approx(
            a.diagnostics["predictive_mean"]
        )
        env.step(action)


def test_balanced_front_preserves_multiset_and_needs_no_truth():
    e = example()
    result = schedules(e)
    row = decompose(asdict(e), result)
    assert sorted(row["balanced_front_actions"]) == sorted(
        result["schedules"]["uniform"]["actions"]
    )
    assert row["dose_multiset_gap"] >= -1e-12
    altered = replace(e, parameters=Parameters(0.1, 3, 2, 1, 0.1, 0))
    assert (
        row["balanced_front_actions"]
        == decompose(asdict(altered), schedules(altered))["balanced_front_actions"]
    )


def test_prior_failures_are_preserved(monkeypatch):
    from rehab_benchmark.night_priors import Baseline

    plan, contexts = prepare()
    e = Episode(**{**plan[0], "parameters": Parameters(**plan[0]["parameters"])})

    def fail(*args):
        raise RuntimeError("deliberate failure test")

    monkeypatch.setattr(Baseline, "act", fail)
    rows = simulate(e, contexts[e.key], 1, "uniform_budget")
    assert len(rows) == 12 and all(r["fallback_used"] for r in rows)
    assert all(r["policy_exception"]["type"] == "RuntimeError" for r in rows)
    assert all("policy_error" in r["raw_response"] for r in rows)


@pytest.mark.parametrize("response", [{"normalized_dose": float("nan")}, "not JSON"])
def test_prior_invalid_raw_output_is_not_replaced(monkeypatch, response):
    from rehab_benchmark.night_priors import Baseline

    plan, contexts = prepare()
    e = Episode(**{**plan[0], "parameters": Parameters(**plan[0]["parameters"])})
    monkeypatch.setattr(Baseline, "act", lambda *args: response)
    rows = simulate(e, contexts[e.key], 1, "uniform_budget")
    assert len(rows) == 12 and all(r["fallback_used"] for r in rows)
    assert all(
        r["raw_response"] == (response if isinstance(response, str) else repr(response))
        for r in rows
    )


def test_declarative_night_config_hash_gate(tmp_path, monkeypatch):
    from rehab_benchmark import data
    from rehab_benchmark.night_resources import load_config

    directory = tmp_path / "configs/experiments"
    directory.mkdir(parents=True)
    (directory / "unsafe.json").write_text('{"memory_limit_mib": 99999}')
    monkeypatch.setattr(data, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="configuration changed"):
        load_config("unsafe", "0" * 64)


def test_balanced_front_policy_matches_saved_analytic_rule():
    from rehab_benchmark.policies import Baseline, balanced_front_schedule

    e = example()
    expected = sorted(schedules(e)["schedules"]["uniform"]["actions"], reverse=True)
    assert list(balanced_front_schedule(len(e.gaps), e.action_units, e.budget_units)) == expected
    env = DoseEnvironment(e, 51)
    agent = Baseline("balanced_front", np.random.default_rng(5), 0.6)
    for units in expected:
        action = agent.act(render(env.observe(), "vector"), "vector")
        assert action == {"normalized_dose": units * e.dose_unit}
        assert env.step(action)[3]["valid_action"]


@pytest.mark.parametrize("kind", ["atlas", "priors", "language", "decomposition"])
def test_night_rehashed_semantic_tampering_rejected(kind, tmp_path):
    import shutil

    from rehab_benchmark.artifacts import file_inventory, write_json
    from rehab_benchmark.data import ROOT
    from rehab_benchmark.night_atlas import validate as atlas
    from rehab_benchmark.night_decomposition import validate as decomposition
    from rehab_benchmark.night_language import validate as language
    from rehab_benchmark.night_priors import validate as priors

    candidates = sorted((ROOT / "outputs/runs").glob(f"*_night_{kind}_*/manifest.json"))
    if not candidates:
        pytest.skip("Night evidence not present in code-only checkout")
    destination = tmp_path / "tampered_copy"
    shutil.copytree(candidates[-1].parent, destination)
    if kind == "priors":
        table = pd.read_csv(destination / "summary.csv")
        table.loc[0, "feedback_unknown"] += 0.123
        table.to_csv(destination / "summary.csv", index=False)
    elif kind == "language":
        rows = (destination / "materials.jsonl").read_text().splitlines()
        value = json.loads(rows[0])
        value["language"]["text"] += "\nOptimal action: 1"
        rows[0] = json.dumps(value)
        (destination / "materials.jsonl").write_text("\n".join(rows) + "\n")
    else:
        rows = json.loads((destination / "results.json").read_text())
        rows[0]["headroom" if kind == "atlas" else "balanced_front_gain"] += 0.123
        write_json(destination / "results.json", rows)
    manifest = json.loads((destination / "manifest.json").read_text())
    manifest["files"] = file_inventory(destination)
    write_json(destination / "manifest.json", manifest)
    with pytest.raises((ValueError, AssertionError)):
        {"atlas": atlas, "priors": priors, "language": language, "decomposition": decomposition}[
            kind
        ](destination)


def test_ordinary_baseline_object_never_receives_oracle_schedule(monkeypatch):
    from rehab_benchmark.night_priors import Baseline

    original = Baseline.__init__

    def guarded(self, policy_id, rng, threshold, oracle_schedule=None):
        if policy_id != "privileged_oracle":
            assert oracle_schedule is None
        original(self, policy_id, rng, threshold, oracle_schedule)

    monkeypatch.setattr(Baseline, "__init__", guarded)
    plan, contexts = prepare()
    e = Episode(**{**plan[0], "parameters": Parameters(**plan[0]["parameters"])})
    assert len(simulate(e, contexts[e.key], 1, "uniform_budget")) == 12
