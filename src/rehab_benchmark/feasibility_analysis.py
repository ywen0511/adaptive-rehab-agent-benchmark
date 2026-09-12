"""Exploratory contrasts with explicit fixed-world versus patient sampling units."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .environment import stream

CONTRASTS = (
    ("allocation_headroom", "privileged_oracle", "uniform_budget"),
    ("feedback_unknown_schedule", "posterior_unknown_schedule", "prior_unknown_schedule"),
    ("feedback_known_schedule", "posterior_known_schedule", "prior_known_schedule"),
    ("schedule_information_prior", "prior_known_schedule", "prior_unknown_schedule"),
    ("schedule_information_posterior", "posterior_known_schedule", "posterior_unknown_schedule"),
    (
        "schedule_information_true_parameters",
        "privileged_oracle",
        "known_parameters_unknown_schedule",
    ),
    ("remaining_gap_after_inference", "privileged_oracle", "posterior_unknown_schedule"),
)


def analyze(frame, trajectories, config, inputs):
    metadata = pd.DataFrame(inputs["scenario_metadata"])
    data = frame[frame.representation == "vector"].merge(
        metadata, on="episode_id", validate="many_to_one"
    )
    contrasts = []
    for condition, group in data.groupby("condition", sort=True):
        pivot = group.pivot(
            index=["episode_id", "patient_cluster_id", "seed"],
            columns="policy_id",
            values="utility",
        )
        for name, high, low in CONTRASTS:
            if high not in pivot or low not in pivot:
                continue
            diff = (pivot[high] - pivot[low]).rename("difference").reset_index()
            rng = stream(20260911, condition + name, "feasibility_intervals")
            if config["study"]["kind"] == "synthetic_information":
                seed_means = diff.groupby("seed").difference.mean().to_numpy()
                samples = (
                    [
                        float(rng.choice(seed_means, size=len(seed_means)).mean())
                        for _ in range(config["bootstrap_draws"])
                    ]
                    if len(seed_means) > 1
                    else []
                )
                unit = "noise_seed_conditional_on_fixed_synthetic_profiles_and_schedules"
                n_units = len(seed_means)
            else:
                per_episode = (
                    diff.groupby(["patient_cluster_id", "episode_id"])
                    .difference.mean()
                    .reset_index()
                )
                clusters = [
                    g.difference.to_numpy() for _, g in per_episode.groupby("patient_cluster_id")
                ]
                samples = (
                    [
                        float(
                            np.concatenate(
                                [
                                    clusters[i]
                                    for i in rng.integers(len(clusters), size=len(clusters))
                                ]
                            ).mean()
                        )
                        for _ in range(config["bootstrap_draws"])
                    ]
                    if len(clusters) > 1
                    else []
                )
                unit, n_units = "patient_cluster_descriptive_nonrandom_atlas_subset", len(clusters)
            contrasts.append(
                {
                    "condition": condition,
                    "contrast": name,
                    "high_policy": high,
                    "low_policy": low,
                    "mean": float(diff.difference.mean()),
                    "median": float(diff.difference.median()),
                    "minimum": float(diff.difference.min()),
                    "maximum": float(diff.difference.max()),
                    "ci95": [float(v) for v in np.quantile(samples, [0.025, 0.975])]
                    if samples
                    else None,
                    "resampling_unit": unit,
                    "n_resampling_units": n_units,
                    "bootstrap_draws": len(samples),
                    "inference_status": "exploratory_not_confirmatory",
                    "fraction_above_0_01": float((diff.difference > 0.01).mean()),
                    "fraction_above_0_05": float((diff.difference > 0.05).mean()),
                }
            )
    summaries = []
    for (condition, policy), group in data.groupby(["condition", "policy_id"], sort=True):
        summaries.append(
            {
                "condition": condition,
                "policy_id": policy,
                "n_scenario_seed_cells": len(group),
                "utility": float(group.utility.mean()),
                "oracle_regret": float(group.oracle_regret.mean()),
                "normalized_score": float(group.normalized_score.mean())
                if group.normalized_score.notna().any()
                else None,
                "normalization_denominator_min": float(group.normalization_denominator.min()),
                "normalized_n_defined": int(group.normalized_score.notna().sum()),
                "budget_used_units": float(group.budget_used_units.mean()),
                "fallbacks": int(group.fallbacks.sum()),
            }
        )
    prediction = []
    for policy, group in trajectories[
        (trajectories.representation == "vector")
        & trajectories.policy_id.str.contains("prior|posterior|known_parameters", regex=True)
    ].groupby("policy_id"):
        diagnostics = [json.loads(v) for v in group.policy_diagnostics]
        errors = [float(d["predictive_mean"] - y) for d, y in zip(diagnostics, group.outcome)]
        prediction.append(
            {
                "policy_id": policy,
                "n": len(errors),
                "rmse": float(np.sqrt(np.mean(np.square(errors)))),
                "mean_posterior_entropy": float(
                    np.mean([d["posterior_entropy"] for d in diagnostics])
                ),
                "warning": "All finite-prior predictors update beliefs; fixed-prior ACTION ablation alone disables feedback for planning",
            }
        )
    return {
        "schema_version": "feasibility_analysis_v1",
        "contrasts": contrasts,
        "policy_summaries": summaries,
        "prediction_diagnostics": prediction,
        "selection_status": "exploratory_frozen_matrix_before_run",
        "clinical_effect_thresholds": False,
        "gpu_recommendation": "owner_review_required_no_automatic_launch",
    }
