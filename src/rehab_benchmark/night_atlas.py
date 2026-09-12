"""Result-blind coverage sample and exact M1 allocation diagnostics, no outcome loading."""

from __future__ import annotations

import hashlib
import json
import math
import os
import time
import uuid
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import environment_provenance, file_inventory, utc_now, write_json
from .data import ROOT, S33, SUPPLEMENT, json_hash, sha256, training_grid, verify_supplement
from .environment import Episode
from .model import Parameters
from .night_resources import load_config, require_supervisor
from .planning import PlanningPrior, allocation, expected_values

CONFIG = load_config(
    "night_atlas", "ff102195078b3e9b4edb7b00ef06f43a51df1cdd404b97f606ddafbb3cb6598b"
)


def select(metadata: pd.DataFrame, per_task: int = 12):
    """No allocation result is an input. Preserve ranks and incomplete cross-strata."""
    d = metadata.copy()
    d["selection_hash"] = d.episode_id.map(lambda x: hashlib.sha256(x.encode()).hexdigest())
    d = d.sort_values("selection_hash").reset_index(drop=True)
    for column, bins in (("visits", 3), ("median_gap", 2), ("parameter_index", 2)):
        rank = d.groupby("task")[column].rank(method="first", pct=True)
        d[column + "_bin"] = np.minimum((rank * bins).astype(int), bins - 1)
    d["selected"] = False
    d["selection_reason"] = "not_selected_quota"
    selected_patients, selected = set(), []
    strata = ["visits_bin", "median_gap_bin", "parameter_index_bin"]
    for _, group in d.groupby("task", sort=True):
        chosen = []
        for _, cell in group.groupby(strata, sort=True):
            candidates = cell.sort_values("selection_hash")
            novel = candidates[~candidates.uid.isin(selected_patients)]
            index = (novel if not novel.empty else candidates).index[0]
            chosen.append(index)
            selected_patients.add(d.loc[index, "uid"])
            d.loc[index, "selection_reason"] = "occupied_cross_stratum"
        if len(chosen) > per_task:
            raise ValueError("Quota cannot cover occupied strata")
        while len(chosen) < min(per_task, len(group)):
            candidates = group.drop(index=chosen).sort_values("selection_hash")
            novel = candidates[~candidates.uid.isin(selected_patients)]
            index = (novel if not novel.empty else candidates).index[0]
            chosen.append(index)
            selected_patients.add(d.loc[index, "uid"])
            d.loc[index, "selection_reason"] = "hash_fill_patient_preferred"
        selected.extend(chosen)
    d.loc[selected, "selected"] = True
    return d, d.loc[selected].copy()


def schedules(e: Episode):
    table = expected_values(
        PlanningPrior((e.parameters,), (1.0,), (1.0,)),
        [1.0],
        len(e.gaps),
        e.action_units,
        e.dose_unit,
        e.gaps,
    )
    oracle, objective = allocation(table, e.action_units, e.budget_units)
    result = {"oracle": list(oracle)}
    for policy in ("uniform", "front", "back"):
        remaining, actions = e.budget_units, []
        for t in range(len(e.gaps)):
            left = len(e.gaps) - t
            feasible = [
                u for u in e.action_units if u + (left - 1) * min(e.action_units) <= remaining
            ]
            if policy == "uniform":
                u = min(feasible, key=lambda u: (abs(u - remaining / left), u))
            elif policy == "front":
                u = max(feasible)
            else:
                required = max(0, remaining - (left - 1) * max(e.action_units))
                u = next((u for u in feasible if u >= required), max(feasible))
            actions.append(u)
            remaining -= u
        result[policy] = actions
    # Pure current-outcome greedy under future minimum reservation equals front loading.
    result["myopic_direct"] = list(result["front"])
    times, p = np.cumsum(e.gaps), e.parameters
    # Independent triangular impulse convolution, not expected_values/DP recurrence.
    distance = times[None, :] - times[:, None]
    retention = np.triu(np.exp(-np.maximum(distance, 0) / p.tau), k=1)
    terms = {}
    for name, actions in result.items():
        doses = np.asarray(actions) * e.dose_unit
        direct = float(np.sum(p.D * doses**p.observation_gamma) / len(doses))
        persistent = float(
            np.sum((p.kappa * doses**p.learning_gamma)[:, None] * retention) / len(doses)
        )
        terms[name] = {
            "actions": actions,
            "direct": direct,
            "persistent": persistent,
            "value": direct + persistent,
            "unspent_units": e.budget_units - sum(actions),
        }
    if not np.isclose(terms["oracle"]["value"], objective / len(e.gaps), rtol=1e-12, atol=1e-12):
        raise ValueError("Independent convolution disagrees with oracle")
    headroom = terms["oracle"]["value"] - terms["uniform"]["value"]
    if headroom < -1e-12:
        raise ValueError("Oracle below feasible uniform schedule")
    return {
        "schedules": terms,
        "headroom": headroom,
        "direct_gap": terms["oracle"]["direct"] - terms["uniform"]["direct"],
        "persistent_gap": terms["oracle"]["persistent"] - terms["uniform"]["persistent"],
        "relative_headroom": headroom / terms["oracle"]["value"],
        "oracle_direct_share": terms["oracle"]["direct"] / terms["oracle"]["value"],
    }


def summaries(rows):
    d = pd.DataFrame([{k: v for k, v in row.items() if k != "schedules"} for row in rows])
    outputs = {}
    base = ["requested_horizon", "budget_multiplier", "grid"]
    for name, extra in {
        "cells": [],
        "task": ["task_id"],
        "length": ["visits_bin"],
        "gaps": ["median_gap_bin"],
        "parameters": ["parameter_index_bin"],
    }.items():
        outputs[name] = (
            d.groupby(base + extra)
            .agg(
                cases=("headroom", "size"),
                patients=("patient_cluster_id", "nunique"),
                mean=("headroom", "mean"),
                median=("headroom", "median"),
                p90=("headroom", lambda x: x.quantile(0.9)),
                p95=("headroom", lambda x: x.quantile(0.95)),
                maximum=("headroom", "max"),
                above_001=("headroom", lambda x: float((x > 0.01).mean())),
                above_005=("headroom", lambda x: float((x > 0.05).mean())),
                tiny_denominator=("headroom", lambda x: int((x <= 1e-10).sum())),
                mean_direct_gap=("direct_gap", "mean"),
                mean_persistent_gap=("persistent_gap", "mean"),
                mean_relative=("relative_headroom", "mean"),
                direct_share=("oracle_direct_share", "mean"),
                min_actual_horizon=("actual_horizon", "min"),
                max_actual_horizon=("actual_horizon", "max"),
            )
            .reset_index()
        )
    return outputs


def validate(path: Path):
    manifest = json.loads((path / "manifest.json").read_text())
    if (
        manifest["files"] != file_inventory(path)
        or manifest["status"] != "complete_local_unpublished"
    ):
        raise ValueError("Night atlas inventory/status mismatch")
    plan = json.loads((path / "episode_plan.json").read_text())
    config = json.loads((path / "config.json").read_text())
    if config != CONFIG or json_hash(config) != manifest["config_sha256"]:
        raise ValueError("Night atlas configuration mismatch")
    rows = json.loads((path / "results.json").read_text())
    if len(plan) != len(rows) or json_hash(plan) != manifest["plan_sha256"]:
        raise ValueError("Night atlas plan mismatch")
    eligible = pd.read_parquet(path / "eligible_metadata.parquet")
    selected = pd.read_parquet(path / "selected_metadata.parquet")
    reranked, reselected = select(eligible, CONFIG["per_task"])
    pd.testing.assert_frame_equal(eligible, reranked)
    pd.testing.assert_frame_equal(
        selected.reset_index(drop=True), reselected.reset_index(drop=True)
    )
    preflight = json.loads((path / "preflight.json").read_text())
    expected_cases = {
        (f"night_atlas_{i:04d}", grid, horizon, budget)
        for i in range(len(selected))
        for grid in CONFIG["grids"]
        for horizon in CONFIG["horizons"]
        for budget in CONFIG["budget_multipliers"]
    }

    def key(row):
        return (
            row["base_episode"],
            row["grid"],
            row["requested_horizon"],
            row["budget_multiplier"],
        )

    excluded = preflight["excluded"]
    if any(e["operations"] <= CONFIG["per_case_dp_operations"] for e in excluded):
        raise ValueError("Unjustified pre-solve exclusion")
    actual_cases = [key(row) for row in rows]
    if (
        len(set(actual_cases)) != len(rows)
        or set(actual_cases) | {key(e) for e in excluded} != expected_cases
    ):
        raise ValueError("Missing or duplicate factorial cells")
    work = sum(len(e["gaps"]) * (e["budget_units"] + 1) * len(e["action_units"]) for e in plan)
    if work != preflight["dp_operations"] or len(rows) != preflight["cases"]:
        raise ValueError("Preflight work accounting mismatch")
    coverage = json.loads((path / "coverage.json").read_text())
    if coverage["selected_patients"] != selected.uid.nunique() or coverage[
        "selected_episodes"
    ] != len(selected):
        raise ValueError("Coverage count mismatch")
    for raw, row in zip(plan, rows):
        if (
            row["actual_horizon"] != len(raw["gaps"])
            or row["budget_units"] != raw["budget_units"]
            or row["task_id"] != raw["task_code"]
            or row["patient_cluster_id"] != raw["patient_cluster"]
            or row["grid_size"] != len(raw["action_units"])
        ):
            raise ValueError("Night atlas result descriptor mismatch")
        expected = schedules(Episode(**{**raw, "parameters": Parameters(**raw["parameters"])}))
        if json_hash(expected) != json_hash({k: row[k] for k in expected}):
            raise ValueError("Night atlas semantic reconstruction mismatch")
    for name, summary in summaries(rows).items():
        pd.testing.assert_frame_equal(
            pd.read_csv(path / f"summary_{name}.csv"),
            summary,
            check_dtype=False,
            check_like=True,
            rtol=1e-10,
            atol=1e-12,
        )
    return len(rows)


def run():
    require_supervisor()
    if os.environ.get("REHAB_NIGHT_SUPERVISED") != "night_20260911_v1":
        raise ValueError("Use scripts/night_cpu.py atlas to enforce cumulative resource limits")
    started = time.monotonic()
    path = (
        ROOT
        / "outputs/runs"
        / f"{utc_now()[:19].replace('-', '').replace(':', '')}Z_night_atlas_{uuid.uuid4().hex[:8]}"
    )
    path.mkdir(parents=True)
    manifest = {
        "status": "running",
        "artifact_type": "night_analytic_coverage_v1",
        "environment": environment_provenance(),
        "files": [],
        "config_sha256": json_hash(CONFIG),
    }
    write_json(path / "manifest.json", manifest)
    write_json(path / "config.json", CONFIG)
    try:
        source = verify_supplement()
        d = pd.read_parquet(
            SUPPLEMENT / "stage34_observations.parquet",
            columns=[
                "episode_id",
                "uid",
                "task",
                "observation_number",
                "gap_days",
                "normalized_dose",
                "frozen_split",
            ],
        )
        atlas = pd.read_csv(SUPPLEMENT / "patient_task_parameter_by_seed.csv")
        atlas = atlas[(atlas.seed == 101) & (atlas.fit_scope == "descriptive_all")].copy()
        registry = pd.read_csv(S33 / "atlas_fit_registry.csv")
        registry = registry[(registry.seed == 101) & (registry.fit_scope == "descriptive_all")]
        if len(atlas) != 9703 or len(registry) != 1 or set(atlas.fit_id) != set(registry.fit_id):
            raise ValueError("Coherent atlas fit mismatch")
        meta = (
            d.groupby(["episode_id", "uid", "task"]).agg(visits=("gap_days", "size")).reset_index()
        )
        medians = d[d.gap_days > 0].groupby("episode_id").gap_days.median()
        meta["median_gap"] = meta.episode_id.map(medians).fillna(0)
        meta = meta.merge(
            atlas[["episode_id", "uid", "task", "kappa", "tau", "D"]],
            on=["episode_id", "uid", "task"],
            validate="one_to_one",
        )
        meta["parameter_index"] = meta.kappa * meta.tau / meta.D
        eligible, chosen = select(meta, CONFIG["per_task"])
        eligible.to_parquet(path / "eligible_metadata.parquet", index=False)
        chosen.to_parquet(path / "selected_metadata.parquet", index=False)
        coverage = {
            "eligible_episodes": len(meta),
            "eligible_patients": int(meta.uid.nunique()),
            "selected_episodes": len(chosen),
            "selected_patients": int(chosen.uid.nunique()),
            "tasks": int(chosen.task.nunique()),
            "population_weighted": False,
            "not_selected_reason": "fixed per-task coverage quota; no headroom inspected",
            "source_outcomes_loaded": False,
            "all_data_fitted_parameters": True,
            "length_range": [int(meta.visits.min()), int(meta.visits.max())],
            "selected_length_range": [int(chosen.visits.min()), int(chosen.visits.max())],
        }
        write_json(path / "coverage.json", coverage)
        write_json(
            path / "input_provenance.json",
            {
                "supplement": source,
                "manifest_sha256": sha256(SUPPLEMENT / "MANIFEST.json"),
                "registry_sha256": sha256(S33 / "atlas_fit_registry.csv"),
                "plan_sha256": sha256(ROOT / "reports/night_20260911/PLAN.md"),
            },
        )
        tasks = sorted(d.task.unique())
        training = {
            task: group.normalized_dose.to_numpy()
            for task, group in d[d.frozen_split == "train"].groupby("task")
        }
        groups = {
            key: group.sort_values("observation_number")
            for key, group in d[d.episode_id.isin(chosen.episode_id)].groupby("episode_id")
        }
        params = atlas.set_index("episode_id")
        patients = {
            uid: f"night_patient_{i:04d}" for i, uid in enumerate(sorted(chosen.uid.unique()))
        }
        plans, descriptors, excluded, grids = [], [], [], {}
        for i, row in enumerate(chosen.itertuples(index=False)):
            r = params.loc[row.episode_id]
            observations = groups[row.episode_id]
            if observations.observation_number.tolist() != list(range(1, len(observations) + 1)):
                raise ValueError("Noncontiguous source history")
            p = Parameters(
                float(r.b),
                float(r.D),
                float(r.kappa),
                float(r.tau),
                math.exp(registry.iloc[0].mu_log_sigma),
                math.exp(registry.iloc[0].mu_log_q),
            )
            # JSON object ordering is not part of config identity. Preserve the v1
            # explicitly declared matrix sequence independently of serialization order.
            for grid_name in ("coarse", "standard", "fine"):
                quantiles = CONFIG["grids"][grid_name]
                grid_key = f"{tasks.index(row.task)}_{grid_name}"
                if grid_key not in grids:
                    units, grid = training_grid(training[row.task], 0.05, quantiles)
                    grids[grid_key] = grid
                units = tuple(grids[grid_key]["action_units"])
                for h in CONFIG["horizons"]:
                    n = min(h, row.visits)
                    base = min(
                        max(round(float(np.median(training[row.task])) / 0.05 * n), min(units) * n),
                        max(units) * n,
                    )
                    for mult in CONFIG["budget_multipliers"]:
                        budget = min(max(round(base * mult), min(units) * n), max(units) * n)
                        desc = {
                            "base_episode": f"night_atlas_{i:04d}",
                            "task_id": tasks.index(row.task),
                            "patient_cluster_id": patients[row.uid],
                            "requested_horizon": h,
                            "actual_horizon": n,
                            "budget_multiplier": mult,
                            "grid": grid_name,
                            "grid_size": len(units),
                            "budget_units": budget,
                            **{
                                k: int(getattr(row, k))
                                for k in ("visits_bin", "median_gap_bin", "parameter_index_bin")
                            },
                        }
                        work = n * (budget + 1) * len(units)
                        if work > CONFIG["per_case_dp_operations"]:
                            excluded.append(
                                {**desc, "reason": "pre-solve per-DP cap", "operations": work}
                            )
                            continue
                        e = Episode(
                            key=f"night_{i}_{grid_name}_{h}_{mult}",
                            patient_cluster=patients[row.uid],
                            task_code=tasks.index(row.task),
                            parameters=p,
                            gaps=tuple(float(x) for x in observations.gap_days.iloc[:n]),
                            action_units=units,
                            dose_unit=0.05,
                            budget_units=budget,
                            history_length=16,
                            initialization="deterministic",
                            provenance="descriptive_all_not_independent_test",
                        )
                        plans.append(asdict(e))
                        descriptors.append(desc)
        operations = sum(
            len(e["gaps"]) * (e["budget_units"] + 1) * len(e["action_units"]) for e in plans
        )
        write_json(
            path / "preflight.json",
            {
                "cases": len(plans),
                "excluded": excluded,
                "dp_operations": operations,
                "estimated_memory_mib": 900,
                "limits": CONFIG,
            },
        )
        write_json(path / "grids.json", grids)
        write_json(path / "episode_plan.json", plans)
        if operations > CONFIG["max_dp_operations"]:
            raise ValueError("Whole matrix exceeds prospective aggregate DP cap")
        rows = []
        for raw, desc in zip(plans, descriptors):
            if time.monotonic() - started > 570:
                raise TimeoutError("Stop before supervisor's 600-second cap")
            e = Episode(**{**raw, "parameters": Parameters(**raw["parameters"])})
            rows.append({**desc, **schedules(e)})
        write_json(path / "results.json", rows)
        for name, summary in summaries(rows).items():
            summary.to_csv(path / f"summary_{name}.csv", index=False)
        manifest.update(
            status="complete_local_unpublished",
            plan_sha256=json_hash(plans),
            elapsed_seconds=time.monotonic() - started,
            files=file_inventory(path),
        )
        write_json(path / "manifest.json", manifest)
        print(
            f"NIGHT ATLAS {path} cases={len(rows)} elapsed={time.monotonic() - started:.3f}",
            flush=True,
        )
    except Exception as error:
        manifest.update(
            status="failed",
            failure=repr(error),
            elapsed_seconds=time.monotonic() - started,
            files=file_inventory(path),
        )
        write_json(path / "manifest.json", manifest)
        raise
    return path


if __name__ == "__main__":
    run()
