"""Exploratory dose-multiset ordering contrast; no model/reward changes."""

import json
import uuid
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import environment_provenance, file_inventory, utc_now, write_json
from .data import ROOT, sha256
from .environment import Episode
from .model import Parameters
from .night_resources import require_supervisor


def decompose(raw, row):
    e = Episode(**{**raw, "parameters": Parameters(**raw["parameters"])})
    times, p = np.cumsum(e.gaps), e.parameters
    weights = np.array(
        [p.kappa * sum(np.exp(-(times[t + 1 :] - times[t]) / p.tau)) for t in range(len(times))]
    )
    uniform = row["schedules"]["uniform"]["actions"]
    balanced = sorted(uniform, reverse=True)
    privileged = np.zeros(len(uniform), dtype=int)
    privileged[np.argsort(weights, kind="stable")] = sorted(uniform)

    def value(actions):
        doses = np.asarray(actions) * e.dose_unit
        return float(np.mean(p.D * doses**p.observation_gamma + weights * doses**p.learning_gamma))

    oracle = row["schedules"]["oracle"]["value"]
    baseline = row["schedules"]["uniform"]["value"]
    return {
        "balanced_front_actions": balanced,
        "privileged_reorder_actions": privileged.tolist(),
        "balanced_front_gain": value(balanced) - baseline,
        "balanced_front_regret": oracle - value(balanced),
        "privileged_reorder_gain": value(privileged) - baseline,
        "dose_multiset_gap": oracle - value(privileged),
        "uniform_regret": oracle - baseline,
        "front_regret": oracle - row["schedules"]["front"]["value"],
        "back_regret": oracle - row["schedules"]["back"]["value"],
    }


def summary(rows):
    fields = [
        "uniform_regret",
        "balanced_front_regret",
        "balanced_front_gain",
        "privileged_reorder_gain",
        "dose_multiset_gap",
        "front_regret",
        "back_regret",
    ]
    return (
        pd.DataFrame(rows)
        .groupby(["requested_horizon", "budget_multiplier", "grid"])[fields]
        .mean()
        .reset_index()
    )


def validate(path: Path):
    m = json.loads((path / "manifest.json").read_text())
    if m["files"] != file_inventory(path) or m["status"] != "complete_local_unpublished":
        raise ValueError("Decomposition inventory mismatch")
    source = ROOT / m["source_run"]
    if sha256(source / "manifest.json") != m["source_manifest_sha256"]:
        raise ValueError("Decomposition source changed")
    plan = json.loads((source / "episode_plan.json").read_text())
    original = json.loads((source / "results.json").read_text())
    rows = json.loads((path / "results.json").read_text())
    if len(rows) != len(plan):
        raise ValueError("Incomplete decomposition")
    for raw, old, row in zip(plan, original, rows):
        for key, expected in decompose(raw, old).items():
            if row[key] != expected:
                raise ValueError("Decomposition semantic replay mismatch")
    pd.testing.assert_frame_equal(
        pd.read_csv(path / "summary.csv"),
        summary(rows),
        check_dtype=False,
        check_like=True,
        rtol=1e-10,
        atol=1e-12,
    )
    return len(rows)


def run():
    require_supervisor()
    source = sorted((ROOT / "outputs/runs").glob("*_night_atlas_*/manifest.json"))[-1].parent
    m = json.loads((source / "manifest.json").read_text())
    if m["status"] != "complete_local_unpublished" or m["files"] != file_inventory(source):
        raise ValueError("Unverified source inventory")
    plan = json.loads((source / "episode_plan.json").read_text())
    original = json.loads((source / "results.json").read_text())
    rows = [
        {
            **{
                k: old[k]
                for k in (
                    "base_episode",
                    "patient_cluster_id",
                    "task_id",
                    "requested_horizon",
                    "actual_horizon",
                    "budget_multiplier",
                    "grid",
                )
            },
            **decompose(raw, old),
        }
        for raw, old in zip(plan, original)
    ]
    path = (
        ROOT
        / "outputs/runs"
        / f"{utc_now()[:19].replace('-', '').replace(':', '')}Z_night_decomposition_{uuid.uuid4().hex[:8]}"
    )
    path.mkdir(parents=True)
    write_json(path / "results.json", rows)
    summary(rows).to_csv(path / "summary.csv", index=False)
    write_json(
        path / "manifest.json",
        {
            "status": "complete_local_unpublished",
            "artifact_type": "exploratory_multiset_decomposition_v1",
            "environment": environment_provenance(),
            "source_run": source.relative_to(ROOT).as_posix(),
            "source_manifest_sha256": sha256(source / "manifest.json"),
            "amendment_sha256": sha256(ROOT / "reports/night_20260911/AMENDMENT_01.md"),
            "files": file_inventory(path),
        },
    )
    print(f"NIGHT DECOMPOSITION {path} rows={len(rows)}")


if __name__ == "__main__":
    run()
