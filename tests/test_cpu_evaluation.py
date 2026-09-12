import copy
import json
import socket

import pandas as pd
import pytest
from jsonschema import validate

from rehab_benchmark.artifacts import validate_run
from rehab_benchmark.data import ROOT, synthetic_episodes, training_grid, verify_supplement
from rehab_benchmark.environment import DoseEnvironment
from rehab_benchmark.evaluation import replay, run, validate_config
from rehab_benchmark.representations import render


@pytest.fixture
def config():
    value = json.loads((ROOT / "configs/experiments/cpu_smoke.json").read_text())
    value["episodes"] = 2
    value["seeds"] = [101]
    return value


def test_no_network_end_to_end(config, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Network forbidden")

    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    run_dir = run(config, tmp_path)
    manifest = validate_run(run_dir)
    assert manifest["status"] == "complete_local_unpublished"
    assert manifest["api_calls"] == 0 and manifest["environment"]["gpu_used"] is False
    frame = pd.read_parquet(run_dir / "episode_metrics.parquet")
    assert len(frame) == 2 * 7 * 2
    assert (frame.oracle_regret > -1e-10).all()
    paired = json.loads((run_dir / "paired_metrics.json").read_text())
    assert all(row["mean"] == 0 for row in paired)
    assert replay(run_dir) == 2 * 7 * 2 * 8
    (run_dir / "summary.md").write_text("tampered")
    with pytest.raises(ValueError, match="hash"):
        validate_run(run_dir)


@pytest.mark.parametrize(
    "field,value",
    [
        ("device", "cuda"),
        ("publish", True),
        ("allow_network", True),
        ("episodes", 1000),
        ("mode", "full"),
        ("seeds", [101, 101]),
    ],
)
def test_unsafe_configs_rejected_before_writes(config, tmp_path, field, value):
    config[field] = value
    with pytest.raises(ValueError):
        run(config, tmp_path)
    assert not list(tmp_path.iterdir())


def test_unknown_or_llm_policy_rejected(config):
    config["policies"].append("llm_direct")
    with pytest.raises(ValueError):
        validate_config(config)


@pytest.mark.parametrize("artifact", ["language_cache", "information_label", "llm_calls"])
def test_rehashed_auxiliary_semantic_corruption_rejected(config, tmp_path, artifact):
    import gzip

    from rehab_benchmark.artifacts import file_inventory, write_json

    path = run(config, tmp_path)
    if artifact == "language_cache":
        (path / "language_records.jsonl.gz").write_bytes(gzip.compress(b"", mtime=0))
    elif artifact == "llm_calls":
        (path / "llm_calls.jsonl.gz").write_bytes(gzip.compress(b'{"fake_call":true}\n', mtime=0))
    else:
        table = pd.read_parquet(path / "trajectories.parquet")
        table.loc[table.policy_id == "privileged_oracle", "information_condition"] = (
            "observable_history_only"
        )
        table.to_parquet(path / "trajectories.parquet", index=False)
    manifest = json.loads((path / "manifest.json").read_text())
    manifest["files"] = file_inventory(path)
    write_json(path / "manifest.json", manifest)
    with pytest.raises(ValueError, match="Language cache|information-condition|LLM calls"):
        validate_run(path)


def test_json_observation_schemas(config):
    e = synthetic_episodes(config)[0][0]
    record = DoseEnvironment(e, 1).observe()
    for representation, name in (
        ("vector", "vector_observation"),
        ("language_track_a", "language_observation"),
    ):
        schema = json.loads((ROOT / f"schemas/{name}.schema.json").read_text())
        validate(render(record, representation), schema)


def test_training_grid_is_positive_and_support_bounded():
    units, meta = training_grid([0.13, 0.21, 0.4, 0.8], 0.05, [0.1, 0.5, 0.9])
    assert min(units) > 0
    assert min(units) * 0.05 >= meta["support_min"] and max(units) * 0.05 <= meta["support_max"]
    with pytest.raises(ValueError):
        training_grid([0, 0.1], 0.05, [0.5])


def test_degenerate_normalization_is_null(config, tmp_path):
    config = copy.deepcopy(config)
    for p in config["synthetic"]["parameter_profiles"]:
        p["D"] = p["kappa"] = 0
    path = run(config, tmp_path)
    metrics = json.loads((path / "metrics.json").read_text())
    assert all(c["normalized_score"] is None for c in metrics["cells"])


def test_supplement_has_correct_source_hash_if_present():
    path = ROOT / "reference/supplemental_stage33_34/stage34_observations.parquet"
    if not path.exists():
        pytest.skip("Restricted supplemental inputs not hydrated")
    with path.open("rb") as handle:
        if handle.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
            pytest.skip("Restricted input is an unhydrated LFS pointer")
    assert verify_supplement()["bundle_version"] == "supplemental_stage33_34_v1"


def test_supplement_per_seed_values_reproduce_frozen_median_atlas():
    path = ROOT / "reference/supplemental_stage33_34/patient_task_parameter_by_seed.csv"
    original = (
        ROOT
        / "reference/adaptive_visit_ssm/results/stage33_equilibrium_model_migration/patient_task_total_parameter_atlas.csv"
    )
    if not path.exists() or not original.exists():
        pytest.skip("Restricted input payloads not hydrated")
    for candidate in (path, original):
        with candidate.open("rb") as handle:
            if handle.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
                pytest.skip("Restricted input is an unhydrated LFS pointer")
    d = pd.read_csv(path)
    assert set(d.seed) == {101, 202, 303}
    assert set(d.fit_scope) == {"descriptive_all"}
    assert len(d) == 9703 * 3
    fields = ["b", "D", "kappa", "tau"]
    median = d.groupby("episode_id")[fields].median().sort_index()
    expected = pd.read_csv(original).set_index("episode_id")[fields].sort_index()
    pd.testing.assert_frame_equal(median, expected, check_exact=False, rtol=1e-12, atol=1e-12)


def test_invalid_policy_response_fallback_is_retained(config, tmp_path, monkeypatch):
    from rehab_benchmark.policies import Baseline

    original_act = Baseline.act

    def fail(self, view, representation):
        if self.policy_id == "last_outcome_heuristic":
            raise ValueError("deliberate synthetic policy failure")
        return original_act(self, view, representation)

    monkeypatch.setattr(Baseline, "act", fail)
    path = run(config, tmp_path)
    manifest = validate_run(path)
    assert manifest["policy_errors"] == 2 * 2 * 8
    rows = pd.read_parquet(path / "episode_metrics.parquet")
    assert (rows[rows.policy_id == "last_outcome_heuristic"].fallbacks == 8).all()


def test_synthetic_run_does_not_require_reference_payload(config, tmp_path, monkeypatch):
    import rehab_benchmark.data as data

    monkeypatch.setattr(data, "BUNDLE", tmp_path / "missing")
    monkeypatch.setattr(data, "SUPPLEMENT", tmp_path / "missing2")
    assert validate_run(run(config, tmp_path))["status"] == "complete_local_unpublished"


@pytest.mark.parametrize(
    "response", [{"normalized_dose": float("nan")}, "not json", '{"normalized_dose":0}']
)
def test_raw_policy_output_is_preserved_even_if_invalid(config, tmp_path, monkeypatch, response):
    from rehab_benchmark.policies import Baseline

    original = Baseline.act

    def injected(self, view, representation):
        return (
            response
            if self.policy_id == "last_outcome_heuristic"
            else original(self, view, representation)
        )

    monkeypatch.setattr(Baseline, "act", injected)
    path = run(config, tmp_path)
    rows = pd.read_parquet(path / "trajectories.parquet")
    selected = rows[rows.policy_id == "last_outcome_heuristic"]
    if response != '{"normalized_dose":0}':
        assert selected.fallback_used.all()
    assert replay(path) == len(rows)


@pytest.mark.parametrize(
    "target", ["episode_metrics.parquet", "metrics.json", "summary.csv", "paired_metrics.json"]
)
def test_rehashed_wrong_metrics_are_rejected(config, tmp_path, target):
    from rehab_benchmark.artifacts import file_inventory, write_json

    path = run(config, tmp_path)
    if target.endswith("parquet"):
        frame = pd.read_parquet(path / target)
        frame.loc[0, "utility"] += 1
        frame.to_parquet(path / target, index=False)
    elif target.endswith("csv"):
        frame = pd.read_csv(path / target)
        frame.loc[0, "utility"] += 1
        frame.to_csv(path / target, index=False)
    else:
        value = json.loads((path / target).read_text())
        if target == "metrics.json":
            value["cells"][0]["utility"] += 1
        else:
            value[0]["mean"] += 1
        write_json(path / target, value)
    manifest = json.loads((path / "manifest.json").read_text())
    manifest["files"] = file_inventory(path)
    write_json(path / "manifest.json", manifest)
    with pytest.raises(ValueError, match="reconstruction mismatch"):
        validate_run(path)
