"""Bounded exact longer-horizon sensitivity, no generated outcomes or agent training."""

from __future__ import annotations

import argparse
import json
import time
import uuid
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import environment_provenance, file_inventory, utc_now, write_json
from .data import ROOT, atlas_episodes, json_hash
from .environment import Episode
from .feasibility import check_memory, consumed_feasibility_seconds
from .model import Parameters
from .planning import PlanningPrior, allocation, expected_values


def solve(episode: Episode) -> dict:
    e = episode
    prior = PlanningPrior((e.parameters,), (1.0,), (1.0,))
    table = expected_values(prior, [1.0], len(e.gaps), e.action_units, e.dose_unit, e.gaps)
    oracle, optimum = allocation(table, e.action_units, e.budget_units)
    remaining, uniform = e.budget_units, []
    for t in range(len(e.gaps)):
        left = len(e.gaps) - t
        feasible = [u for u in e.action_units if u + (left - 1) * min(e.action_units) <= remaining]
        u = min(feasible, key=lambda u: (abs(u - remaining / left), u))
        uniform.append(u)
        remaining -= u
    uniform_value = sum(table[t, e.action_units.index(u)] for t, u in enumerate(uniform))
    # Independent O(T^2) direct convolution, rather than trusting the DP objective.
    times = np.cumsum(e.gaps)

    def convolution(actions):
        doses = np.asarray(actions) * e.dose_unit
        return float(
            sum(e.parameters.D * u**e.parameters.observation_gamma for u in doses)
            + sum(
                e.parameters.kappa
                * doses[s] ** e.parameters.learning_gamma
                * np.exp(-(times[t] - times[s]) / e.parameters.tau)
                for s in range(len(doses))
                for t in range(s + 1, len(doses))
            )
        )

    if not np.isclose(convolution(oracle), optimum, rtol=1e-12, atol=1e-12):
        raise ValueError("Independent oracle objective reconstruction failed")
    if not np.isclose(convolution(uniform), uniform_value, rtol=1e-12, atol=1e-12):
        raise ValueError("Independent uniform objective reconstruction failed")
    return {
        "episode_id": e.key,
        "patient_cluster_id": e.patient_cluster,
        "task_id": e.task_code,
        "actual_horizon": len(e.gaps),
        "budget_units": e.budget_units,
        "oracle_action_units": list(oracle),
        "uniform_action_units": uniform,
        "oracle_action_value_per_visit": optimum / len(e.gaps),
        "uniform_action_value_per_visit": uniform_value / len(e.gaps),
        "headroom": (optimum - uniform_value) / len(e.gaps),
        "headroom_fraction_action_value": (optimum - uniform_value) / optimum
        if optimum > 0
        else None,
    }


def summarize(rows):
    return (
        pd.DataFrame(rows)
        .groupby(["requested_horizon", "budget_multiplier"])
        .agg(
            n=("headroom", "size"),
            mean_headroom=("headroom", "mean"),
            median_headroom=("headroom", "median"),
            max_headroom=("headroom", "max"),
            mean_relative_action_headroom=("headroom_fraction_action_value", "mean"),
            actual_horizon_min=("actual_horizon", "min"),
            actual_horizon_max=("actual_horizon", "max"),
        )
        .reset_index()
    )


def validate(path: Path) -> int:
    manifest = json.loads((path / "manifest.json").read_text())
    if (
        manifest["files"] != file_inventory(path)
        or manifest["status"] != "complete_local_unpublished"
    ):
        raise ValueError("Analytic artifact integrity/status mismatch")
    config = json.loads((path / "config.resolved.json").read_text())
    if json_hash(config) != manifest["config_sha256"]:
        raise ValueError("Analytic config hash mismatch")
    plan = json.loads((path / "episode_plan.json").read_text())
    if json_hash(plan) != manifest["episode_plan_sha256"]:
        raise ValueError("Analytic plan hash mismatch")
    results = json.loads((path / "analytic_results.json").read_text())
    if len(plan) != len(results):
        raise ValueError("Analytic result count mismatch")
    for raw, result in zip(plan, results):
        raw = dict(raw)
        raw["parameters"] = Parameters(**raw["parameters"])
        expected = solve(Episode(**raw))
        for name, value in expected.items():
            if isinstance(value, float):
                if not np.isclose(result[name], value, rtol=1e-12, atol=1e-12):
                    raise ValueError(f"Analytic result reconstruction mismatch: {name}")
            elif result[name] != value:
                raise ValueError(f"Analytic result reconstruction mismatch: {name}")
    expected_csv = pd.DataFrame(results)
    for name in ("oracle_action_units", "uniform_action_units"):
        expected_csv[name] = expected_csv[name].map(str)
    try:
        pd.testing.assert_frame_equal(
            pd.read_csv(path / "analytic_results.csv"),
            expected_csv,
            check_dtype=False,
            check_like=True,
            rtol=1e-12,
            atol=1e-12,
        )
        pd.testing.assert_frame_equal(
            pd.read_csv(path / "summary.csv"),
            summarize(results),
            check_dtype=False,
            rtol=1e-12,
            atol=1e-12,
        )
    except AssertionError as error:
        raise ValueError("Analytic CSV reconstruction mismatch") from error
    return len(results)


def run(config: dict) -> Path:
    if (
        config["authorization"] != "posthoc_cpu_analytic_horizon_sensitivity"
        or type(config["base_episodes"]) is not int
        or not 1 <= config["base_episodes"] <= 12
        or not config["horizons"]
        or max(config["horizons"]) > 64
        or len(config["budget_multipliers"]) > 3
        or len(config["horizons"]) > 4
    ):
        raise ValueError("Analytic sensitivity exceeds explicitly authorized bounds")
    if (
        any(type(h) is not int or h < 1 for h in config["horizons"])
        or len(set(config["horizons"])) != len(config["horizons"])
        or not config["budget_multipliers"]
        or any(not np.isfinite(b) or b <= 0 for b in config["budget_multipliers"])
    ):
        raise ValueError("Invalid analytic matrix values")
    if (
        not 0 < config["max_runtime_seconds"] <= 120
        or not 128 <= config["memory_limit_mib"] <= 1536
    ):
        raise ValueError("Invalid analytic resource limits")
    if config.get("budget_rule") != "round_base_then_scale_then_round_and_clip_matching_rollout":
        raise ValueError("Analytic run must declare matching rollout budget rule")
    if consumed_feasibility_seconds() + config["max_runtime_seconds"] > 1800:
        raise ValueError("Cumulative feasibility wall-time allowance exhausted")
    clock, started = time.monotonic(), utc_now()
    source_config = {
        "episodes": config["base_episodes"],
        "history_length": 16,
        "initialization": "deterministic",
        "atlas": {**config["atlas"], "horizon": max(config["horizons"])},
    }
    base, inputs = atlas_episodes(source_config)
    run_id = f"{started[:19].replace('-', '').replace(':', '')}Z_analytic_horizon_v2_{uuid.uuid4().hex[:8]}"
    path = ROOT / "outputs/runs" / run_id
    path.mkdir(parents=True, exist_ok=False)
    manifest = {
        "artifact_type": "analytic_headroom_not_rollout",
        "status": "running",
        "started_utc": started,
        "run_id": run_id,
        "config_sha256": json_hash(config),
        "environment": environment_provenance(),
        "inputs": [inputs],
        "selection_status": "posthoc_after_short_horizon_feasibility",
        "files": [],
    }
    write_json(path / "manifest.json", manifest)
    write_json(path / "config.resolved.json", config)
    write_json(path / "input_provenance.json", inputs)
    rows, plan, dp_operations = [], [], 0
    try:
        for e in base:
            for requested_horizon in config["horizons"]:
                horizon = min(requested_horizon, len(e.gaps))
                grid = next(g for g in inputs["grids"] if g["task_code"] == e.task_code)
                for multiplier in config["budget_multipliers"]:
                    if time.monotonic() - clock > config["max_runtime_seconds"]:
                        raise TimeoutError("Analytic sensitivity wall-time cap")
                    base_budget = min(
                        max(round(grid["median_units"] * horizon), min(e.action_units) * horizon),
                        max(e.action_units) * horizon,
                    )
                    budget = min(
                        max(
                            round(base_budget * multiplier),
                            min(e.action_units) * horizon,
                        ),
                        max(e.action_units) * horizon,
                    )
                    variant = replace(
                        e,
                        key=f"{e.key}_h{requested_horizon}_b{multiplier}",
                        gaps=e.gaps[:horizon],
                        budget_units=budget,
                    )
                    dp_operations += horizon * (budget + 1) * len(e.action_units)
                    if dp_operations > 100_000_000:
                        raise ValueError("Aggregate analytic DP operation cap")
                    row = solve(variant)
                    row.update(requested_horizon=requested_horizon, budget_multiplier=multiplier)
                    rows.append(row)
                    plan.append(asdict(variant))
                    check_memory({"study": config})
        write_json(path / "episode_plan.json", plan)
        write_json(path / "analytic_results.json", rows)
        pd.DataFrame(rows).to_csv(path / "analytic_results.csv", index=False)
        summary = (
            pd.DataFrame(rows)
            .groupby(["requested_horizon", "budget_multiplier"])
            .agg(
                n=("headroom", "size"),
                mean_headroom=("headroom", "mean"),
                median_headroom=("headroom", "median"),
                max_headroom=("headroom", "max"),
                mean_relative_action_headroom=("headroom_fraction_action_value", "mean"),
                actual_horizon_min=("actual_horizon", "min"),
                actual_horizon_max=("actual_horizon", "max"),
            )
            .reset_index()
        )
        summary.to_csv(path / "summary.csv", index=False)
        (path / "summary.md").write_text(
            "# Post-hoc analytic horizon sensitivity\n\nNo stochastic rollouts or clinical outcomes are generated. Exact action-dependent utility uses the unchanged M1 model. Only the first available 8/16/32/64 visits are used; requested horizon can exceed actual recorded length. These are related variants of 12 descriptive atlas patients, not 144 independent patients. Action sequences, privileged plan and independent convolution checks are saved.\n"
        )
        manifest.update(
            status="complete_local_unpublished",
            episode_plan_sha256=json_hash(plan),
            elapsed_seconds=time.monotonic() - clock,
            dp_candidate_operations=dp_operations,
            peak_rss_mib=check_memory({"study": config}),
            files=file_inventory(path),
        )
        write_json(path / "manifest.json", manifest)
        validate(path)
        if time.monotonic() - clock > config["max_runtime_seconds"]:
            raise TimeoutError("Analytic validation exceeded wall limit")
    except Exception as error:
        manifest.update(
            status="failed",
            elapsed_seconds=time.monotonic() - clock,
            failure_type=type(error).__name__,
            files=file_inventory(path),
        )
        write_json(path / "manifest.json", manifest)
        raise
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--validate", type=Path)
    args = parser.parse_args()
    if args.validate:
        print(f"ANALYTIC RECONSTRUCTION PASS rows={validate(args.validate)}")
    elif args.config:
        print(run(json.loads(args.config.read_text())))
    else:
        parser.error("Choose --config or --validate")


if __name__ == "__main__":
    main()
