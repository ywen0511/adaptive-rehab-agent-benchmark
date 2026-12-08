"""Step 1: freeze the population, roles, grids, priors and the held-out test panel (CPU, result-blind).

Nothing here reads an observed outcome or any policy return. Every choice is a function of identifiers,
covariates (doses, gaps) and fixed hashes.

Roles are assigned per patient (uid) and hold across all of that patient's tasks:
  * ``test``  : hash < 0.15 and not previously inspected (historical Stage C, Stage D or the CPU pilot)
  * ``dev``   : remaining patients with hash < 0.40 (includes previously inspected patients)
  * ``train`` : hash >= 0.40 (dose grid, gap law and ordinary prior are fitted on these patients only)
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

from fullstudy.atlas_build import BASE, assign_splits, build_episodes
from followup24 import interface as ix
from followup24.permissions import build_prior
from rehab_benchmark.data import SUPPLEMENT, training_grid

NAMESPACE = "icaps27_budgeted_replanning_v1"
TEST_HASH = 0.15
DEV_HASH = 0.40
TEST_PATIENTS = 32
HORIZON = 16


def h(*parts) -> float:
    """Typed SHA-256 unit interval value (never Python's salted hash())."""
    digest = hashlib.sha256(json.dumps([NAMESPACE, *parts]).encode()).digest()
    return int.from_bytes(digest[:8], "little") / 2**64


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def historical_panels(episodes, meta, inputs):
    """Re-derive the historical Stage C (16) / Stage D (32) patients and the 32 CPU-pilot patients."""
    from icaps27.cpu_pilot import select as pilot_select

    meta = [dict(m) for m in meta]
    assign_splits(meta, inputs["tasks"])
    by_key = {e.key: e for e in episodes}
    for m in meta:
        m["patient_cluster"] = by_key[m["key"]].patient_cluster
    horizons = {e.key: len(e.gaps) for e in episodes}
    sel_c = ix.select(meta, horizons, 4, "stage_c")
    sel_d = ix.select(meta, horizons, 8, "stage_d", exclude_patients={s["patient_cluster"] for s in sel_c})
    pilot = pilot_select(meta, 32)
    out = {"stage_c": [s["key"] for s in sel_c], "stage_d": [s["key"] for s in sel_d],
           "pilot": [m["key"] for m in pilot]}
    patients = {name: sorted({by_key[k].patient_cluster for k in keys}) for name, keys in out.items()}
    if [len(v) for v in patients.values()] != [16, 32, 32]:
        raise ValueError("historical panel reconstruction failed")
    return out, patients, meta


def episode_uids(meta):
    atlas = pd.read_csv(SUPPLEMENT / "patient_task_parameter_by_seed.csv", usecols=["episode_id", "uid", "seed", "fit_scope"])
    atlas = atlas[(atlas.seed == BASE["fit_seed"]) & (atlas.fit_scope == "descriptive_all")]
    by_sha = {hashlib.sha256(k.encode()).hexdigest(): (k, u) for k, u in zip(atlas.episode_id, atlas.uid)}
    return {m["key"]: by_sha[m["source_episode_sha256"]] for m in meta}


def refit_grids(train_uids, tasks):
    """Per-task dose grid and median dose from temporal-training rows of TRAINING patients only."""
    d = pd.read_parquet(SUPPLEMENT / "stage34_observations.parquet", columns=["uid", "task", "normalized_dose", "frozen_split"])
    d = d[(d.frozen_split == "train") & d.uid.isin(train_uids)]
    grids = {}
    for task in tasks:
        rows = d[d.task == task].normalized_dose.to_numpy()
        units, grid = training_grid(rows, BASE["dose_unit"], BASE["quantiles"])
        grid["median_units"] = float(np.median(rows) / grid["quantum"])
        grid["task_code"] = tasks.index(task)
        grid["training_patients"] = int(d[d.task == task].uid.nunique())
        grids[task] = grid
    return grids


def regrid(e, grid):
    """Same patient parameters, schedule and noise key; new legal dose units and budget rule."""
    units = tuple(grid["action_units"])
    horizon = len(e.gaps)
    budget = round(grid["median_units"] * horizon * BASE["budget_multiplier"])
    budget = min(max(budget, units[0] * horizon), units[-1] * horizon)
    return replace(e, action_units=units, dose_unit=grid["quantum"], budget_units=int(budget),
                   provenance="icaps27_training_patient_grid")


def freeze(*, all_test=False):
    """Returns (restricted dict with privileged episodes, public summary). Deterministic."""
    episodes, meta, inputs = build_episodes()
    panels, panel_patients, meta = historical_panels(episodes, meta, inputs)
    inspected = set().union(*panel_patients.values())
    uid_of = episode_uids(meta)
    by_key = {e.key: e for e in episodes}
    patient_of_uid = {}
    for m in meta:
        patient_of_uid.setdefault(uid_of[m["key"]][1], by_key[m["key"]].patient_cluster)
    role = {}
    for uid, patient in sorted(patient_of_uid.items(), key=lambda kv: kv[1]):
        u = h("patient", patient)
        role[patient] = ("test" if u < TEST_HASH and patient not in inspected
                         else "dev" if u < DEV_HASH else "train")
    train_uids = sorted(uid for uid, p in patient_of_uid.items() if role[p] == "train")
    grids = refit_grids(train_uids, inputs["tasks"])
    old_grids = {g["task_code"]: g for g in inputs["grids"]}
    new = {}
    for e in episodes:
        task = inputs["tasks"][e.task_code]
        new[e.key] = regrid(e, grids[task])
    grid_map = []
    for task in inputs["tasks"]:
        g, o = grids[task], old_grids[inputs["tasks"].index(task)]
        old_budget = min(max(round(o["median_units"] * HORIZON), o["action_units"][0] * HORIZON), o["action_units"][-1] * HORIZON)
        new_budget = min(max(round(g["median_units"] * HORIZON), g["action_units"][0] * HORIZON), g["action_units"][-1] * HORIZON)
        grid_map.append({"task_code": g["task_code"], "historical_action_units": list(o["action_units"]),
                         "new_action_units": list(g["action_units"]), "dose_quantum": g["quantum"],
                         "historical_median_units": o["median_units"], "new_median_units": g["median_units"],
                         "historical_budget_units_h16": old_budget, "new_budget_units_h16": new_budget,
                         "new_grid_training_patients": g["training_patients"], "new_grid_training_rows": g["training_rows"],
                         "budget_rounding": "round(median_units*16) (Python banker's rounding), clipped to [min_unit*16, max_unit*16]"})
    # Priors and gap law: training-role patients, all of their episodes, per task (+ global).
    train_eps = [new[m["key"]] for m in meta if role[by_key[m["key"]].patient_cluster] == "train"]
    priors = {"global": build_prior(train_eps, "icaps27/global")}
    for code in sorted({e.task_code for e in train_eps}):
        priors[f"task/{code}"] = build_prior([e for e in train_eps if e.task_code == code], f"icaps27/task/{code}")
    # Cases: horizon-16 episodes, one per patient, fixed hash order. Development keeps every eligible patient.
    eligible = {r: [] for r in ("train", "dev", "test")}
    for m in meta:
        e = new[m["key"]]
        if len(e.gaps) == HORIZON:
            eligible[role[e.patient_cluster]].append(e)
    def one_per_patient(rows, label):
        chosen = {}
        for e in sorted(rows, key=lambda e: (h(label, "episode", e.key), e.key)):
            chosen.setdefault(e.patient_cluster, e)
        return sorted(chosen.values(), key=lambda e: (h(label, "patient", e.patient_cluster), e.patient_cluster))
    dev_cases = one_per_patient(eligible["dev"], "dev")
    test_all = one_per_patient(eligible["test"], "test")
    if len(test_all) < TEST_PATIENTS:
        raise ValueError(f"only {len(test_all)} eligible test patients")
    test_cases = test_all if all_test else test_all[:TEST_PATIENTS]
    for e in dev_cases + test_cases:
        ctx = priors[f"task/{e.task_code}"]
        if any(by_key[k].patient_cluster == e.patient_cluster for k in ctx["candidate_keys"]):
            raise ValueError("prior candidate from an evaluated patient")
    run_ids = {e.key: f"test{i:02d}" for i, e in enumerate(test_cases)}
    run_ids.update({e.key: f"dev{i:03d}" for i, e in enumerate(dev_cases)})
    counts = Counter(role.values())
    exclusion = {
        "previously_inspected_patients": len(inspected),
        "inspected_by_panel": {k: len(v) for k, v in panel_patients.items()},
        "inspected_with_test_hash_moved_to_dev": sum(1 for p in inspected if h("patient", p) < TEST_HASH),
        "patients_by_role": dict(counts),
        "h16_episodes_by_role": {r: len(v) for r, v in eligible.items()},
        "h16_patients_by_role": {r: len({e.patient_cluster for e in v}) for r, v in eligible.items()},
        "test_patients_eligible": len(test_all), "test_patients_selected": len(test_cases),
        "dev_cases": len(dev_cases),
        "test_overlap_with_inspected": len({e.patient_cluster for e in test_cases} & inspected),
        "test_overlap_with_dev_or_train": 0,
        "rule": ("patient role by typed SHA-256 hash in namespace " + NAMESPACE + "; test < 0.15 excluding inspected "
                 "patients, dev < 0.40, else train; one horizon-16 episode per patient by hashed episode order; "
                 "test patients taken in hashed patient order"),
    }
    if exclusion["test_overlap_with_inspected"]:
        raise ValueError("test contains an inspected patient")
    restricted = {
        "namespace": NAMESPACE, "historical_panels": panels, "historical_patients": panel_patients,
        "roles": role, "dev_keys": [e.key for e in dev_cases], "test_keys": [e.key for e in test_cases],
        "run_ids": run_ids, "episodes": {e.key: asdict(e) for e in dev_cases + test_cases},
        "priors": priors, "grids": grids, "uid_count": len(patient_of_uid),
    }
    public = {
        "namespace": NAMESPACE, "exclusion_ledger": exclusion, "grid_mapping": grid_map,
        "test_case_ids": [run_ids[e.key] for e in test_cases],
        "test_task_mix": dict(sorted(Counter(e.task_code for e in test_cases).items())),
        "dev_task_mix": dict(sorted(Counter(e.task_code for e in dev_cases).items())),
        "test_key_digest": digest([e.key for e in test_cases]),
        "dev_key_digest": digest([e.key for e in dev_cases]),
        "historical_panel_digests": {k: digest(v) for k, v in panels.items()},
        "prior_digest": digest(priors),
        "simulator_inputs": inputs["supplement_manifest_sha256"],
        "atlas_episodes": len(episodes),
        "seeds": {"namespace": NAMESPACE, "env_seed_rule": "followup24.permissions.typed_seed('icaps27', 'env', key)"},
    }
    return restricted, public


def load_restricted(path):
    from rehab_benchmark.environment import Episode
    from rehab_benchmark.model import Parameters

    data = json.loads(Path(path).read_text())
    eps = {}
    for key, row in data["episodes"].items():
        row = dict(row)
        row["parameters"] = Parameters(**row["parameters"])
        eps[key] = Episode(**row)
    data["episode_objects"] = eps
    return data
