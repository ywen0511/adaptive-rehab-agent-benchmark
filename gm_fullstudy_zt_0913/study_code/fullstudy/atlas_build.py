"""Tier A: all 9,703 atlas episodes + outcome-blind generalization splits (CPU).

Construction is the owner's `data.atlas_episodes` applied to every episode (verified equal on the
owner's own 12-episode selection). The observed outcome column is never loaded here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

from .common import file_inventory, hash_unit, new_run_dir, provenance, utc_now, write_json
from rehab_benchmark.data import (  # noqa: E402
    S33,
    SUPPLEMENT,
    atlas_episodes,
    json_hash,
    sha256,
    training_grid,
    verify_supplement,
)
from rehab_benchmark.environment import Episode  # noqa: E402
from rehab_benchmark.model import Parameters  # noqa: E402
from rehab_benchmark.policies import balanced_front_schedule, exact_oracle  # noqa: E402

STUDY_NS = "gm_fullstudy_v1"
BASE = {
    "fit_seed": 101,
    "horizon": 16,
    "dose_unit": 0.05,
    "quantiles": [0.1, 0.25, 0.5, 0.75, 0.9],
    "budget_multiplier": 1.0,
    "history_length": 16,
    "initialization": "deterministic",
}
SPLITS = ("known_patient_task", "new_patient", "new_task", "new_patient_new_task")


def build_episodes(base=BASE):
    supplement = verify_supplement()
    frozen = json.loads((S33 / "frozen_model_specification.json").read_text())
    if (frozen["observation_gamma"], frozen["learning_gamma"], frozen["candidate"]) != (0.3, 0.5, "GTP_FINE"):
        raise ValueError("Unexpected frozen model specification")
    columns = ["episode_id", "uid", "task", "observation_number", "gap_days", "normalized_dose",
               "frozen_split", "forward_train_n", "forward_validation_n", "forward_test_n"]
    d = pd.read_parquet(SUPPLEMENT / "stage34_observations.parquet", columns=columns)
    counts = {str(k): int(v) for k, v in d.frozen_split.value_counts().items()}
    if counts != {"train": 489519, "validation": 178054, "test": 172701}:
        raise ValueError("Frozen split counts mismatch")
    if (len(d), d.episode_id.nunique(), d.uid.nunique(), d.task.nunique()) != (840274, 9703, 1207, 20):
        raise ValueError("Frozen cohort mismatch")
    atlas = pd.read_csv(SUPPLEMENT / "patient_task_parameter_by_seed.csv")
    atlas = atlas[(atlas.seed == base["fit_seed"]) & (atlas.fit_scope == "descriptive_all")]
    if len(atlas) != 9703 or atlas.episode_id.duplicated().any():
        raise ValueError("Atlas rows missing/duplicated")
    registry = pd.read_csv(S33 / "atlas_fit_registry.csv")
    registry = registry[(registry.seed == base["fit_seed"]) & (registry.fit_scope == "descriptive_all")]
    if len(registry) != 1 or set(atlas.fit_id) != set(registry.fit_id):
        raise ValueError("Atlas/registry mismatch")
    g = registry.iloc[0]
    sigma, q = math.exp(g.mu_log_sigma), math.exp(g.mu_log_q)
    tasks = sorted(d.task.unique())
    grids = {}
    for task in tasks:
        training = d[(d.task == task) & (d.frozen_split == "train")]
        units, grid = training_grid(training.normalized_dose.to_numpy(), base["dose_unit"], base["quantiles"])
        grid["task_code"] = tasks.index(task)
        grid["median_units"] = float(np.median(training.normalized_dose) / grid["quantum"])
        grids[task] = grid
    d = d.sort_values(["episode_id", "observation_number"])
    by_episode = {k: v for k, v in d.groupby("episode_id", sort=False)}
    atlas = atlas.set_index("episode_id")
    order = sorted(atlas.index, key=lambda key: hashlib.sha256(key.encode()).hexdigest())
    patient_codes, episodes, meta = {}, [], []
    for number, key in enumerate(order):
        row = atlas.loc[key]
        obs = by_episode[key]
        if set(obs.uid) != {row.uid} or set(obs.task) != {row.task}:
            raise ValueError("Atlas-observation identity mismatch")
        n = len(obs)
        first = obs.iloc[0]
        expected = (["train"] * int(first.forward_train_n) + ["validation"] * int(first.forward_validation_n)
                    + ["test"] * int(first.forward_test_n))
        if obs.frozen_split.tolist() != expected or obs.observation_number.tolist() != list(range(1, n + 1)):
            raise ValueError("Chronology/split mismatch")
        grid = grids[row.task]
        horizon = min(base["horizon"], n)
        units = tuple(grid["action_units"])
        budget = round(grid["median_units"] * horizon * base["budget_multiplier"])
        budget = min(max(budget, units[0] * horizon), units[-1] * horizon)
        cluster = patient_codes.setdefault(row.uid, f"atlas_patient_{len(patient_codes):04d}")
        e = Episode(
            key=f"atlas_{number:05d}",
            patient_cluster=cluster,
            task_code=tasks.index(row.task),
            parameters=Parameters(float(row.b), float(row.D), float(row.kappa), float(row.tau), sigma, q),
            gaps=tuple(float(v) for v in obs.gap_days.iloc[:horizon]),
            action_units=units,
            dose_unit=grid["quantum"],
            budget_units=budget,
            history_length=base["history_length"],
            initialization=base["initialization"],
            provenance="descriptive_all_data_atlas_simulator_gm_fullstudy_v1",
        )
        episodes.append(e)
        meta.append({
            "key": e.key,
            "source_episode_sha256": hashlib.sha256(key.encode()).hexdigest(),
            "patient_hash_unit": hash_unit(STUDY_NS, "patient", row.uid),
            "task": row.task,
            "task_code": e.task_code,
            "n_visits_source": n,
            "horizon": horizon,
        })
    inputs = {
        "kind": "gm_fullstudy_atlas_all_episodes",
        "fit_scope": "descriptive_all",
        "fit_seed": base["fit_seed"],
        "source_outcomes_loaded": False,
        "source_split_counts": counts,
        "supplement_version": supplement["bundle_version"],
        "supplement_manifest_sha256": sha256(SUPPLEMENT / "MANIFEST.json"),
        "registry_sha256": sha256(S33 / "atlas_fit_registry.csv"),
        "model_spec_sha256": sha256(S33 / "frozen_model_specification.json"),
        "global_sigma": sigma,
        "global_q": q,
        "tasks": tasks,
        "grids": list(grids.values()),
        "base": base,
    }
    return episodes, meta, inputs


def assign_splits(meta, tasks):
    task_rank = sorted(tasks, key=lambda t: hashlib.sha256(f"{STUDY_NS}/task/{t}".encode()).hexdigest())
    test_tasks = set(task_rank[:4])
    for m in meta:
        test_patient = m["patient_hash_unit"] < 0.2
        test_task = m["task"] in test_tasks
        m["test_patient"], m["test_task"] = test_patient, test_task
        m["pool"] = (
            "train" if not test_patient and not test_task
            else "new_patient" if test_patient and not test_task
            else "new_task" if test_task and not test_patient
            else "new_patient_new_task"
        )
        m["validation"] = m["pool"] == "train" and hash_unit(STUDY_NS, "validation", m["source_episode_sha256"]) < 0.1
    candidates = sorted(
        (m for m in meta if m["pool"] == "train" and not m["validation"]),
        key=lambda m: hash_unit(STUDY_NS, "kpt", m["source_episode_sha256"]),
    )
    kpt = {m["key"] for m in candidates[:1000]}
    for m in meta:
        m["eval_split"] = (
            "known_patient_task" if m["key"] in kpt
            else m["pool"] if m["pool"] != "train"
            else None
        )
    return sorted(test_tasks)


def verify_against_owner(episodes):
    owner_config = {"episodes": 12, "history_length": BASE["history_length"], "initialization": BASE["initialization"],
                    "atlas": {k: BASE[k] for k in ("fit_seed", "horizon", "dose_unit", "quantiles", "budget_multiplier")}}
    owner, _ = atlas_episodes(owner_config)
    for mine, theirs in zip(episodes[:12], owner):
        a = asdict(replace(mine, key="x", provenance="x"))
        b = asdict(replace(theirs, key="x", provenance="x"))
        if a != b:
            raise ValueError("Episode construction differs from owner atlas_episodes")
    return len(owner)


def headroom(e):
    oracle_units, objective = exact_oracle(e)
    n = len(e.gaps)
    from .pilot_analysis import expected_utility

    uniform, remaining = [], e.budget_units
    for t in range(n):
        left = n - t
        feasible = [u for u in e.action_units if u + (left - 1) * e.action_units[0] <= remaining]
        u = min(feasible, key=lambda u: (abs(u - remaining / left), u))
        uniform.append(u)
        remaining -= u
    bf = balanced_front_schedule(n, e.action_units, e.budget_units)
    oracle_eu = e.parameters.b + objective / n
    return {
        "oracle_units": list(oracle_units),
        "oracle_expected_utility": oracle_eu,
        "uniform_expected_utility": expected_utility(e, uniform),
        "balanced_front_expected_utility": expected_utility(e, bf),
    }


def load_atlas(run_dir):
    """Episodes (privileged) and aligned metadata rows from a completed atlas build."""
    run_dir = Path(run_dir)
    plan = json.loads((run_dir / "episodes.privileged.json").read_text())["episodes"]
    episodes = []
    for row in plan:
        row = dict(row)
        row["parameters"] = Parameters(**row["parameters"])
        row["gaps"], row["action_units"] = tuple(row["gaps"]), tuple(row["action_units"])
        episodes.append(Episode(**row))
    meta = pd.read_parquet(run_dir / "episode_meta.parquet").to_dict("records")
    if [m["key"] for m in meta] != [e.key for e in episodes]:
        raise ValueError("Episode/meta misalignment")
    return episodes, meta


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.parse_args(argv)
    run_dir = new_run_dir("atlas_build")
    episodes, meta, inputs = build_episodes()
    owner_checked = verify_against_owner(episodes)
    test_tasks = assign_splits(meta, inputs["tasks"])
    for e, m in zip(episodes, meta):
        m.update(headroom(e))
        m["headroom_oracle_minus_uniform"] = m["oracle_expected_utility"] - m["uniform_expected_utility"]
        m["headroom_oracle_minus_balanced_front"] = m["oracle_expected_utility"] - m["balanced_front_expected_utility"]
        if m["headroom_oracle_minus_uniform"] < -1e-10:
            raise ValueError("Oracle below uniform")
    plan = [asdict(e) for e in episodes]
    write_json(run_dir / "episodes.privileged.json", {"access": "privileged_runner_only", "episodes": plan}, indent=None)
    pd.DataFrame(meta).to_parquet(run_dir / "episode_meta.parquet", index=False)
    summary = {
        "created_utc": utc_now(),
        "owner_equivalence_checked_episodes": owner_checked,
        "n_episodes": len(episodes),
        "test_tasks": test_tasks,
        "pool_counts": dict(Counter(m["pool"] for m in meta)),
        "eval_split_counts": dict(Counter(str(m["eval_split"]) for m in meta)),
        "validation_episodes": sum(m["validation"] for m in meta),
        "patients_by_pool": {p: len({e.patient_cluster for e, m in zip(episodes, meta) if m["pool"] == p}) for p in
                             ("train", "new_patient", "new_task", "new_patient_new_task")},
        "horizon_counts": dict(Counter(m["horizon"] for m in meta)),
        "headroom_oracle_minus_uniform": {q: float(np.quantile([m["headroom_oracle_minus_uniform"] for m in meta], q)) for q in (0.5, 0.9, 0.99)},
        "headroom_oracle_minus_balanced_front": {q: float(np.quantile([m["headroom_oracle_minus_balanced_front"] for m in meta], q)) for q in (0.5, 0.9, 0.99)},
        "episode_plan_sha256": json_hash(plan),
        "inputs": inputs,
    }
    write_json(run_dir / "summary.json", summary)
    write_json(run_dir / "provenance.json", provenance())
    write_json(run_dir / "manifest.json", {"artifact_type": "gm_atlas_build_v1", "status": "complete", "files": file_inventory(run_dir)})
    print(json.dumps({k: v for k, v in summary.items() if k != "inputs"}, indent=1))
    print("ATLAS_BUILD_DONE", run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
