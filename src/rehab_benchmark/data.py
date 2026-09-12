"""Read-only frozen inputs and bounded descriptive atlas diagnostics, never model fitting."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from .environment import Episode
from .model import Parameters

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "reference/adaptive_visit_ssm"
SUPPLEMENT = ROOT / "reference/supplemental_stage33_34"
S33 = BUNDLE / "results/stage33_equilibrium_model_migration"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def json_hash(value) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def verify_supplement() -> dict:
    verify_frozen_files(
        [
            "results/stage34_neural_benchmark/data_manifest.json",
            "results/stage33_equilibrium_model_migration/frozen_model_specification.json",
            "results/stage33_equilibrium_model_migration/atlas_fit_registry.csv",
        ]
    )
    manifest = json.loads((SUPPLEMENT / "MANIFEST.json").read_text())
    for item in manifest["files"]:
        name = Path(item["path"])
        if name.is_absolute() or ".." in name.parts:
            raise ValueError("Unsafe supplemental input path")
        path = SUPPLEMENT / name
        if (
            not path.is_file()
            or path.stat().st_size != item["size_bytes"]
            or sha256(path) != item["sha256"]
        ):
            raise ValueError(f"Supplemental input integrity failure: {name}")
    evidence = json.loads(
        (BUNDLE / "results/stage34_neural_benchmark/data_manifest.json").read_text()
    )
    if sha256(SUPPLEMENT / "stage34_observations.parquet") != evidence["output_sha256"]:
        raise ValueError("Supplement does not match frozen Stage-34 observation hash")
    return manifest


def verify_manuscript_supplement() -> dict:
    root = ROOT / "reference/supplemental_manuscript_20260911"
    manifest = json.loads((root / "MANIFEST.json").read_text())
    for item in manifest["files"]:
        path = root / item["path"]
        if (
            Path(item["path"]).name != item["path"]
            or not path.is_file()
            or path.stat().st_size != item["size_bytes"]
            or sha256(path) != item["sha256"]
        ):
            raise ValueError("Manuscript supplement integrity failure")
    return manifest


def verify_frozen_files(names: list[str]) -> None:
    manifest = json.loads((BUNDLE / "BUNDLE_MANIFEST.json").read_text())
    entries = {item["path"]: item for item in manifest["files"]}
    for name in names:
        entry = entries[name]
        path = BUNDLE / name
        if (
            not path.is_file()
            or path.stat().st_size != entry["size_bytes"]
            or sha256(path) != entry["sha256"]
        ):
            raise ValueError(f"Frozen source integrity failure: {name}")


def training_grid(doses, quantum: float, quantiles: list[float]) -> tuple[tuple[int, ...], dict]:
    """Caller supplies only training doses; no outcome-dependent grid construction."""
    values = np.asarray(doses, dtype=float)
    if (
        values.size == 0
        or not np.isfinite(values).all()
        or (values <= 0).any()
        or not math.isfinite(quantum)
        or quantum <= 0
    ):
        raise ValueError("Positive finite training doses and quantum required")
    if not quantiles or any(not 0 <= q <= 1 for q in quantiles):
        raise ValueError("Invalid training quantiles")
    lower, upper = float(values.min()), float(values.max())
    candidates = np.quantile(values, quantiles, method="linear")
    # Integer lattice is explicit: this is grid construction, never silent action repair.
    minimum = max(1, math.ceil(lower / quantum))
    maximum = math.floor(upper / quantum)
    if minimum > maximum:
        raise ValueError("Dose quantum too coarse for training support")
    units = tuple(
        sorted({min(maximum, max(minimum, round(float(v) / quantum))) for v in candidates})
    )
    return units, {
        "source": "patientwide_training_dose_covariates_only",
        "quantum": quantum,
        "quantiles": quantiles,
        "quantile_method": "linear",
        "rounding": "nearest_even_integer_lattice_then_training_support_bounds",
        "action_units": units,
        "training_rows": int(values.size),
        "support_min": lower,
        "support_max": upper,
        "training_dose_sha256": hashlib.sha256(values.astype("<f8").tobytes()).hexdigest(),
        "zero_action": False,
    }


def synthetic_episodes(config: dict) -> tuple[list[Episode], dict]:
    fixture = config["synthetic"]
    profiles = [Parameters(**row) for row in fixture["parameter_profiles"]]
    gaps = tuple(float(v) for v in fixture["gaps_days"])
    episodes = []
    for i in range(config["episodes"]):
        episodes.append(
            Episode(
                key=f"synthetic_{i:04d}",
                patient_cluster=f"synthetic_patient_{i // 2:04d}",
                task_code=i % len(profiles),
                parameters=profiles[i % len(profiles)],
                gaps=gaps,
                action_units=tuple(fixture["action_units"]),
                dose_unit=float(fixture["dose_unit"]),
                budget_units=fixture["budget_units"],
                history_length=config["history_length"],
                initialization=config["initialization"],
                zero_is_research_action=fixture["zero_research_action"],
            )
        )
    return episodes, {
        "kind": "synthetic_fixture",
        "clinical_data_used": False,
        "fixture_sha256": json_hash(fixture),
    }


def atlas_episodes(config: dict) -> tuple[list[Episode], dict]:
    """Engineering-only cold-start simulation using coherent all-data atlas seeds.

    The observed outcome column is intentionally NEVER loaded. The source split is used
    only for training-dose grid construction, not relabeled as a policy holdout split.
    """
    supplement = verify_supplement()
    frozen = json.loads((S33 / "frozen_model_specification.json").read_text())
    if (frozen["observation_gamma"], frozen["learning_gamma"], frozen["candidate"]) != (
        0.3,
        0.5,
        "GTP_FINE",
    ):
        raise ValueError("Unexpected frozen model specification")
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
            "forward_train_n",
            "forward_validation_n",
            "forward_test_n",
        ],
    )
    counts = {str(k): int(v) for k, v in d.frozen_split.value_counts().items()}
    if counts != {"train": 489519, "validation": 178054, "test": 172701}:
        raise ValueError("Frozen patient-wide split counts do not match")
    if (len(d), d.episode_id.nunique(), d.uid.nunique(), d.task.nunique()) != (
        840274,
        9703,
        1207,
        20,
    ):
        raise ValueError("Frozen cohort mismatch")
    atlas = pd.read_csv(SUPPLEMENT / "patient_task_parameter_by_seed.csv")
    seed = config["atlas"]["fit_seed"]
    atlas = atlas[(atlas.seed == seed) & (atlas.fit_scope == "descriptive_all")]
    if len(atlas) != 9703 or atlas.episode_id.duplicated().any():
        raise ValueError("Missing/duplicate coherent seed-specific atlas rows")
    registry = pd.read_csv(S33 / "atlas_fit_registry.csv")
    registry = registry[(registry.seed == seed) & (registry.fit_scope == "descriptive_all")]
    if len(registry) != 1 or set(atlas.fit_id) != set(registry.fit_id):
        raise ValueError("Atlas and global-noise registry do not match")
    global_row = registry.iloc[0]
    selected = sorted(atlas.episode_id, key=lambda key: hashlib.sha256(key.encode()).hexdigest())
    selected = selected[: config["episodes"]]  # outcome-blind, not scientific random sampling
    tasks = sorted(d.task.unique())
    patient_codes = {}
    episodes, grids = [], {}
    for number, key in enumerate(selected):
        row = atlas[atlas.episode_id == key].iloc[0]
        observations = d[d.episode_id == key].sort_values("observation_number")
        if set(observations.uid) != {row.uid} or set(observations.task) != {row.task}:
            raise ValueError("Atlas-to-observation identity mismatch")
        n = len(observations)
        first = observations.iloc[0]
        expected = (
            ["train"] * int(first.forward_train_n)
            + ["validation"] * int(first.forward_validation_n)
            + ["test"] * int(first.forward_test_n)
        )
        if (
            observations.frozen_split.tolist() != expected
            or observations.observation_number.tolist() != list(range(1, n + 1))
        ):
            raise ValueError("Frozen chronology or split boundary mismatch")
        if row.task not in grids:
            training = d[(d.task == row.task) & (d.frozen_split == "train")]
            units, grid = training_grid(
                training.normalized_dose.to_numpy(),
                config["atlas"]["dose_unit"],
                config["atlas"]["quantiles"],
            )
            grid["task_code"] = tasks.index(row.task)
            grid["median_units"] = float(np.median(training.normalized_dose) / grid["quantum"])
            grids[row.task] = grid
        grid = grids[row.task]
        horizon = min(config["atlas"]["horizon"], n)
        units = tuple(grid["action_units"])
        budget = round(grid["median_units"] * horizon * config["atlas"]["budget_multiplier"])
        budget = min(max(budget, units[0] * horizon), units[-1] * horizon)
        cluster = patient_codes.setdefault(row.uid, f"atlas_patient_{len(patient_codes):04d}")
        p = Parameters(
            float(row.b),
            float(row.D),
            float(row.kappa),
            float(row.tau),
            math.exp(global_row.mu_log_sigma),
            math.exp(global_row.mu_log_q),
        )
        episodes.append(
            Episode(
                key=f"atlas_diagnostic_{number:04d}",
                patient_cluster=cluster,
                task_code=tasks.index(row.task),
                parameters=p,
                gaps=tuple(float(v) for v in observations.gap_days.iloc[:horizon]),
                action_units=units,
                dose_unit=grid["quantum"],
                budget_units=budget,
                history_length=config["history_length"],
                initialization=config["initialization"],
                provenance="descriptive_all_data_atlas_not_heldout_evaluation",
            )
        )
    return episodes, {
        "kind": "descriptive_atlas_diagnostic",
        "fit_scope": "descriptive_all",
        "fit_seed": seed,
        "source_outcomes_loaded": False,
        "new_patient_generalization_claim": False,
        "source_split_counts": counts,
        "source_split": "patientwide_chronological",
        "supplement_manifest_sha256": sha256(SUPPLEMENT / "MANIFEST.json"),
        "supplement_version": supplement["bundle_version"],
        "grids": list(grids.values()),
        "registry_sha256": sha256(S33 / "atlas_fit_registry.csv"),
        "model_spec_sha256": sha256(S33 / "frozen_model_specification.json"),
        "warning": "All-data fitted simulator; no source clinical outcome is a treatment evaluation",
    }


def episode_plan(episodes: list[Episode]) -> list[dict]:
    """Privileged reproducibility artifact, never an agent-visible dataset."""
    return [asdict(e) for e in episodes]
