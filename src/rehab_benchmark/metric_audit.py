"""Independent trajectory-to-metric audit; does not trust stored aggregate values."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ["episode_id", "seed", "policy_id", "representation"]


def close(actual, expected, name: str) -> None:
    if expected is None:
        if actual is not None and not pd.isna(actual):
            raise ValueError(f"Metric reconstruction mismatch: {name}")
    elif not isinstance(actual, (int, float, np.number)) or not math.isclose(
        float(actual), float(expected), rel_tol=1e-10, abs_tol=1e-12
    ):
        raise ValueError(f"Metric reconstruction mismatch: {name}")


def reconstruct(trajectories: pd.DataFrame, tolerance: float) -> pd.DataFrame:
    records = []
    for key, group in trajectories.groupby(KEYS, sort=True):
        g = group.sort_values("step")
        records.append(
            dict(
                zip(KEYS, key),
                patient_cluster_id=g.patient_cluster_id.iloc[0],
                task_id=int(g.task_id.iloc[0]),
                utility=math.fsum(g.outcome) / len(g),
                terminal_outcome=float(g.outcome.iloc[-1]),
                n_steps=len(g),
                invalid_actions=int((~g.valid_action).sum()),
                fallbacks=int(g.fallback_used.sum()),
                budget_used_units=int(g.budget_before.iloc[0] - g.budget_after.iloc[-1]),
                budget_remaining_units=int(g.budget_after.iloc[-1]),
            )
        )
    frame = pd.DataFrame(records)
    anchors = frame[frame.representation == "vector"].set_index(["episode_id", "seed", "policy_id"])
    for row in records:
        key = (row["episode_id"], row["seed"])
        oracle = float(anchors.loc[(*key, "privileged_oracle"), "utility"])
        reference = float(anchors.loc[(*key, "uniform_budget"), "utility"])
        denominator = oracle - reference
        row.update(
            oracle_utility=oracle,
            reference_utility=reference,
            oracle_regret=oracle - row["utility"],
            normalization_denominator=denominator,
            normalized_score=(row["utility"] - reference) / denominator
            if denominator > tolerance
            else None,
        )
        if row["oracle_regret"] < -1e-10:
            raise ValueError("Policy exceeds pathwise exact oracle")
    return pd.DataFrame(records)


def audit_metrics(run_dir: Path, config: dict) -> dict:
    reconstructed = reconstruct(
        pd.read_parquet(run_dir / "trajectories.parquet"), config["normalization_tolerance"]
    )
    stored = pd.read_parquet(run_dir / "episode_metrics.parquet").set_index(KEYS)
    for row in reconstructed.to_dict("records"):
        key = tuple(row[k] for k in KEYS)
        for name, value in row.items():
            if name in KEYS:
                continue
            if isinstance(value, str):
                if stored.loc[key, name] != value:
                    raise ValueError(f"Metric reconstruction mismatch: {name}")
            else:
                close(stored.loc[key, name], None if pd.isna(value) else value, name)
    cells = json.loads((run_dir / "metrics.json").read_text())["cells"]
    csv = pd.read_csv(run_dir / "summary.csv").set_index(["policy_id", "representation", "seed"])
    expected_keys = set(
        reconstructed[["policy_id", "representation", "seed"]].itertuples(index=False, name=None)
    )
    actual_keys = [(c["policy_id"], c["representation"], c["seed"]) for c in cells]
    if (
        set(actual_keys) != expected_keys
        or len(actual_keys) != len(expected_keys)
        or len(csv) != len(expected_keys)
    ):
        raise ValueError("Missing or duplicate metric aggregate cells")
    for cell in cells:
        key = (cell["policy_id"], cell["representation"], cell["seed"])
        group = reconstructed[
            (reconstructed.policy_id == key[0])
            & (reconstructed.representation == key[1])
            & (reconstructed.seed == key[2])
        ]
        defined = group.normalized_score.dropna()
        expected = {
            "n_episodes": len(group),
            "utility": group.utility.mean(),
            "oracle_regret": group.oracle_regret.mean(),
            "normalized_score": defined.mean() if len(defined) else None,
            "normalized_score_n_defined": len(defined),
            "invalid_action_rate": group.invalid_actions.sum() / group.n_steps.sum(),
            "fallback_rate": group.fallbacks.sum() / group.n_steps.sum(),
        }
        for name, value in expected.items():
            close(cell[name], value, name)
            close(csv.loc[key, name], value, f"summary.csv:{name}")
    # This statistical rendering is deterministic. Utility/episode reconstruction above
    # is independent of the production aggregation implementation.
    from .evaluation import paired_summary

    expected_paired = paired_summary(reconstructed, config["bootstrap_draws"])
    stored_paired = json.loads((run_dir / "paired_metrics.json").read_text())
    if len(expected_paired) != len(stored_paired):
        raise ValueError("Paired metric count mismatch")
    for actual, expected in zip(stored_paired, expected_paired):
        for name, value in expected.items():
            if name in {"mean", "ci95"}:
                if isinstance(value, list):
                    if not isinstance(actual[name], list) or len(actual[name]) != 2:
                        raise ValueError("Paired interval mismatch")
                    for a, e in zip(actual[name], value):
                        close(a, e, name)
                else:
                    close(actual[name], value, name)
            elif actual[name] != value:
                raise ValueError(f"Paired metadata mismatch: {name}")
    if config["mode"] == "feasibility":
        from .feasibility_analysis import analyze

        inputs = json.loads((run_dir / "input_provenance.json").read_text())
        expected = analyze(
            reconstructed, pd.read_parquet(run_dir / "trajectories.parquet"), config, inputs
        )
        actual = json.loads((run_dir / "feasibility_analysis.json").read_text())

        # Floating means can differ at machine epsilon between independent reductions.
        def compare(a, b):
            if isinstance(b, dict):
                if set(a) != set(b):
                    raise ValueError("Feasibility analysis fields mismatch")
                for k in b:
                    compare(a[k], b[k])
            elif isinstance(b, list):
                if len(a) != len(b):
                    raise ValueError("Feasibility analysis length mismatch")
                for x, y in zip(a, b):
                    compare(x, y)
            elif isinstance(b, (int, float)) and not isinstance(b, bool):
                close(a, b, "feasibility_analysis")
            elif a != b:
                raise ValueError("Feasibility analysis metadata mismatch")

        compare(actual, expected)
        expected_csv = pd.DataFrame(actual["contrasts"])
        expected_csv["ci95"] = expected_csv.ci95.map(
            lambda value: str(value) if value is not None else np.nan
        )
        try:
            pd.testing.assert_frame_equal(
                pd.read_csv(run_dir / "feasibility_contrasts.csv"),
                expected_csv,
                check_dtype=False,
                check_like=True,
                rtol=1e-10,
                atol=1e-12,
            )
        except AssertionError as error:
            raise ValueError("Feasibility contrast CSV reconstruction mismatch") from error
    return {
        "episode_rows_recomputed": len(reconstructed),
        "aggregate_cells_recomputed": len(cells),
        "status": "passed",
    }
