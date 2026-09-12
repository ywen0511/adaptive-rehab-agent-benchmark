"""Explicitly bounded exploratory matrices; no model fitting or hidden remote work."""

from __future__ import annotations

import itertools
import json
import resource
import sys
from dataclasses import asdict, replace

from .data import ROOT, atlas_episodes, json_hash
from .environment import Episode, stream
from .model import Parameters
from .planning import FinitePriorPlanner, PlanningPrior


def validate_study(config: dict) -> dict:
    study = config["study"]
    if study["kind"] not in {"synthetic_information", "atlas_headroom"}:
        raise ValueError("Unknown feasibility study")
    if config["history_length"] < study["horizon"]:
        raise ValueError("Feasibility inference requires complete cold-start history")
    if len(config["policies"]) > 12:
        raise ValueError("Too many CPU policies")
    count = len(study["conditions"]) * (
        len(study["parameter_profiles"])
        if study["kind"] == "synthetic_information"
        else study["base_episodes"]
    )
    if config["episodes"] != count:
        raise ValueError("Declared scenario count does not match matrix")
    transitions = count * len(config["seeds"]) * len(config["policies"]) * 2 * study["horizon"]
    if transitions > 200_000 or study["memory_limit_mib"] > 1536 or study["memory_limit_mib"] < 128:
        raise ValueError("Feasibility resource cap exceeded")
    # Conservative live data estimate includes two text views, table duplication and
    # parser/history temporaries; actual peak RSS is monitored as a separate guard.
    estimate_mib = 400 + transitions * (2500 + config["history_length"] * 450) / 1024**2
    if estimate_mib > study["memory_limit_mib"]:
        raise ValueError("Estimated artifact memory exceeds configured bound")
    labels = [c["label"] for c in study["conditions"]]
    if len(set(labels)) != len(labels):
        raise ValueError("Duplicate sensitivity labels")
    return {
        "scenarios": count,
        "transitions": transitions,
        "estimated_peak_mib": estimate_mib,
        "max_wall_seconds": config["max_runtime_seconds"],
        "memory_limit_mib": study["memory_limit_mib"],
    }


def check_memory(config: dict) -> float:
    # macOS reports bytes, Linux KiB. maxrss is a high-water mark, not free RAM.
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    mib = rss / (1024**2 if sys.platform == "darwin" else 1024)
    if mib > config["study"]["memory_limit_mib"]:
        raise MemoryError("Feasibility process RSS bound exceeded")
    return mib


def consumed_feasibility_seconds() -> float:
    elapsed = 0.0
    for path in (ROOT / "outputs/runs").glob("*/manifest.json"):
        manifest = json.loads(path.read_text())
        if (
            any("preflight" in item for item in manifest.get("inputs", []))
            or manifest.get("artifact_type") == "analytic_headroom_not_rollout"
        ):
            elapsed += manifest.get("elapsed_seconds", 600)
    return elapsed


def prepare_study(config: dict):
    estimate = validate_study(config)
    study = config["study"]
    contexts, episodes, metadata = {}, [], []
    if study["kind"] == "atlas_headroom":
        base_config = {**config, "episodes": study["base_episodes"], "atlas": study["atlas"]}
        base, inputs = atlas_episodes(base_config)
        for condition, e in itertools.product(study["conditions"], base):
            budget = round(e.budget_units * condition["budget_multiplier"])
            budget = min(
                max(budget, len(e.gaps) * min(e.action_units)), len(e.gaps) * max(e.action_units)
            )
            episodes.append(
                replace(
                    e, key=f"{e.key}_{condition['label']}", noise_key=e.key, budget_units=budget
                )
            )
            metadata.append(
                {
                    "episode_id": episodes[-1].key,
                    "condition": condition["label"],
                    "base_scenario": e.key,
                }
            )
        inputs = {**inputs, "conditions": study["conditions"], "preflight": estimate}
    else:
        original = [Parameters(**p) for p in study["parameter_profiles"]]
        center = {
            name: sum(asdict(p)[name] for p in original) / len(original)
            for name in asdict(original[0])
        }
        for index, condition in enumerate(study["conditions"]):
            candidates = []
            for p in original:
                values = {
                    name: center[name] + condition["heterogeneity"] * (value - center[name])
                    for name, value in asdict(p).items()
                }
                values["sigma"] *= condition["noise_scale"]
                values["q"] *= condition["noise_scale"] ** 2
                candidates.append(Parameters(**values))
            for profile_index, p in enumerate(candidates):
                noise_key = f"synthetic_profile_{profile_index}"
                gap_rng = stream(study["schedule_seed"], noise_key, "gaps")
                gaps = (
                    0.0,
                    *map(
                        float,
                        gap_rng.choice(
                            condition["gap_values"],
                            size=study["horizon"] - 1,
                            p=condition["gap_probabilities"],
                        ),
                    ),
                )
                e = Episode(
                    key=f"world_{index:03d}_profile_{profile_index}",
                    patient_cluster=f"synthetic_profile_{profile_index}",
                    task_code=0,
                    parameters=p,
                    gaps=gaps,
                    action_units=tuple(study["action_units"]),
                    dose_unit=study["dose_unit"],
                    budget_units=condition["budget_units"],
                    history_length=config["history_length"],
                    initialization=condition["initialization"],
                    provenance="synthetic_finite_prior_feasibility_not_patient_population",
                    zero_is_research_action=study["zero_research_action"],
                    noise_key=noise_key,
                )
                prior = candidates
                if condition["prior_misspecified"]:
                    # Fixed midpoint has no hidden true-profile lookup. This is an
                    # intentionally misspecified singleton prior, not a refit.
                    prior = [
                        Parameters(
                            **{
                                name: sum(asdict(v)[name] for v in candidates) / len(candidates)
                                for name in asdict(p)
                            }
                        )
                    ]
                contexts[e.key] = {
                    "candidates": [asdict(v) for v in prior],
                    "gap_values": condition["gap_values"],
                    "gap_probabilities": condition["gap_probabilities"],
                    "initialization": condition["initialization"],
                    "condition": condition,
                    "access": "shared_prior_no_true_candidate_index",
                }
                episodes.append(e)
                metadata.append(
                    {
                        "episode_id": e.key,
                        "condition": condition["label"],
                        "base_scenario": noise_key,
                    }
                )
        inputs = {
            "kind": "synthetic_information_feasibility",
            "clinical_data_used": False,
            "study_sha256": json_hash(study),
            "preflight": estimate,
            "selection_status": "exploratory_fixed_matrix_not_confirmatory",
            "conditions": study["conditions"],
        }
    # Cumulative completed/failed experiment wall time, not a reset allowance per batch.
    elapsed = consumed_feasibility_seconds()
    if elapsed + config["max_runtime_seconds"] > 1800:
        raise ValueError("Cumulative feasibility wall-time allowance exhausted")
    inputs["prior_feasibility_elapsed_seconds"] = elapsed
    inputs["scenario_metadata"] = metadata
    return episodes, inputs, contexts


def make_planner(policy_id: str, context: dict, episode: Episode):
    # Trusted factory is the only privilege boundary. No ordinary policy gets Episode.
    candidates = tuple(Parameters(**p) for p in context["candidates"])
    if policy_id == "known_parameters_unknown_schedule":
        candidates = (episode.parameters,)
    prior = PlanningPrior(
        candidates,
        tuple(context["gap_values"]),
        tuple(context["gap_probabilities"]),
        context["initialization"],
    )
    known_schedule = (
        episode.gaps if policy_id in {"prior_known_schedule", "posterior_known_schedule"} else None
    )
    return FinitePriorPlanner(policy_id, prior, known_schedule)
