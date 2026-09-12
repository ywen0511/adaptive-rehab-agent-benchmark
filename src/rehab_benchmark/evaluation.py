"""Bounded, offline CPU development runner. Full research evaluation is deliberately gated."""

from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .artifacts import (
    environment_provenance,
    file_inventory,
    utc_now,
    validate_run,
    write_json,
    write_jsonl,
)
from .data import ROOT, atlas_episodes, episode_plan, json_hash, synthetic_episodes
from .environment import DoseEnvironment, Episode, stream
from .model import Parameters
from .planning import PLANNERS
from .policies import POLICIES, Baseline, exact_oracle
from .representations import canonical_hash, render


def validate_config(config: dict) -> None:
    common = {
        "experiment_id",
        "mode",
        "device",
        "allow_network",
        "publish",
        "max_runtime_seconds",
        "episodes",
        "seeds",
        "representations",
        "policies",
        "history_length",
        "initialization",
        "invalid_action_mode",
        "heuristic_threshold",
        "normalization_tolerance",
        "bootstrap_draws",
    }
    mode = config.get("mode")
    specific = (
        "synthetic"
        if mode == "synthetic"
        else "atlas"
        if mode == "atlas_diagnostic"
        else "study"
        if mode == "feasibility"
        else None
    )
    if specific is None:
        raise ValueError(
            "Only synthetic and descriptive atlas diagnostics are implemented; full study is blocked"
        )
    if set(config) != common | {specific}:
        raise ValueError("Missing or unknown CPU configuration fields")
    if (
        config["device"] != "cpu"
        or config["allow_network"] is not False
        or config["publish"] is not False
    ):
        raise ValueError("Only CPU, no-network, no-publication configurations are authorized")
    for key, limit in (
        ("episodes", 128 if mode == "feasibility" else 12),
        ("max_runtime_seconds", 600 if mode == "feasibility" else 300),
        ("history_length", 32),
        ("bootstrap_draws", 256),
    ):
        if type(config[key]) is not int or not 1 <= config[key] <= limit:
            raise ValueError(f"{key} exceeds CPU development limits")
    seeds = config["seeds"]
    if (
        not isinstance(seeds, list)
        or not 1 <= len(seeds) <= (8 if mode == "feasibility" else 3)
        or len(set(seeds)) != len(seeds)
        or any(type(s) is not int or s < 0 for s in seeds)
    ):
        raise ValueError("Invalid or excessive seeds")
    if config["representations"] != ["vector", "language_track_a"]:
        raise ValueError("Both paired representations are required in canonical order")
    policies = config["policies"]
    if (
        not isinstance(policies, list)
        or len(set(policies)) != len(policies)
        or not {"uniform_budget", "privileged_oracle"}.issubset(policies)
        or set(policies) - (set(POLICIES) | (set(PLANNERS) if mode == "feasibility" else set()))
    ):
        raise ValueError(
            "Only implemented CPU baselines are allowed; uniform/oracle anchors required"
        )
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", config["experiment_id"]):
        raise ValueError("Unsafe experiment ID")
    tolerance = config["normalization_tolerance"]
    if not isinstance(tolerance, (int, float)) or not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("Positive finite normalization tolerance required")
    horizon = (
        len(config["synthetic"]["gaps_days"])
        if mode == "synthetic"
        else config["study"]["horizon"]
        if mode == "feasibility"
        else config["atlas"]["horizon"]
    )
    if type(horizon) is not int or not 1 <= horizon <= 16:
        raise ValueError("Development horizon must be 1..16")
    if mode == "feasibility":
        from .feasibility import validate_study

        validate_study(config)


def paired_summary(frame: pd.DataFrame, draws: int) -> list[dict]:
    """Average noise seeds within episode, then resample whole patient clusters."""
    result = []
    for policy_id, group in frame.groupby("policy_id", sort=True):
        pivot = group.pivot(
            index=["episode_id", "patient_cluster_id", "seed"],
            columns="representation",
            values="utility",
        )
        differences = (pivot.language_track_a - pivot.vector).rename("difference").reset_index()
        per_episode = (
            differences.groupby(["patient_cluster_id", "episode_id"])
            .difference.mean()
            .reset_index()
        )
        clusters = [g.difference.to_numpy() for _, g in per_episode.groupby("patient_cluster_id")]
        n = len(clusters)
        rng = stream(20260911, policy_id, "bootstrap")
        samples = (
            [
                float(np.concatenate([clusters[i] for i in rng.integers(n, size=n)]).mean())
                for _ in range(draws)
            ]
            if n >= 2
            else []
        )
        result.append(
            {
                "policy_id": policy_id,
                "contrast": "language_minus_vector_utility",
                "mean": float(per_episode.difference.mean()),
                "n_clusters": n,
                "n_episodes": len(per_episode),
                "bootstrap_draws": len(samples),
                "ci95": [float(v) for v in np.quantile(samples, [0.025, 0.975])]
                if samples
                else None,
                "inference_status": "engineering_check_not_scientific_evidence",
            }
        )
    return result


def run(config: dict, output_root: Path | None = None) -> Path:
    validate_config(config)  # refuse unsafe work BEFORE making output directories
    started, clock = utc_now(), time.monotonic()
    contexts = {}
    if config["mode"] == "feasibility":
        from .feasibility import prepare_study

        episodes, inputs, contexts = prepare_study(config)
    else:
        episodes, inputs = (
            synthetic_episodes(config) if config["mode"] == "synthetic" else atlas_episodes(config)
        )
    provenance = environment_provenance()
    run_id = f"{started[:19].replace('-', '').replace(':', '')}Z_{config['experiment_id']}_{uuid.uuid4().hex[:8]}"
    root = output_root or ROOT / "outputs/runs"
    run_dir = root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    (run_dir / "checkpoints").mkdir()
    resolved = {"execution": config, "input_preparation": inputs}
    (run_dir / "config.resolved.yaml").write_text(yaml.safe_dump(resolved, sort_keys=True))
    plan = episode_plan(episodes)
    write_json(
        run_dir / "episode_plan.json", {"access": "privileged_runner_only", "episodes": plan}
    )
    write_json(run_dir / "input_provenance.json", inputs)
    if contexts:
        write_json(run_dir / "policy_contexts.json", contexts)
    errors, trajectories, episode_rows, language = [], [], [], []
    manifest = {
        "schema_version": "run_manifest_v1",
        "run_id": run_id,
        "status": "running",
        "started_utc": started,
        "completed_utc": None,
        "git": provenance["git"],
        "environment": provenance,
        "inputs": [inputs],
        "seeds": config["seeds"],
        "files": [],
        "config_sha256": json_hash(resolved),
        "episode_plan_sha256": json_hash(plan),
        "research_status": "cpu_engineering_diagnostic_only",
        "api_calls": 0,
        "remote_publication": "not_attempted",
        "schema_validation": "pending",
    }
    write_json(run_dir / "manifest.json", manifest)
    try:
        for e in episodes:
            schedule, _ = exact_oracle(e)
            for seed in config["seeds"]:
                for policy_id in config["policies"]:
                    for representation in config["representations"]:
                        env = DoseEnvironment(e, seed, config["invalid_action_mode"])
                        baseline = (
                            Baseline(
                                policy_id,
                                stream(seed, e.key, f"policy:{policy_id}"),
                                config["heuristic_threshold"],
                                schedule if policy_id == "privileged_oracle" else None,
                            )
                            if policy_id in POLICIES
                            else None
                        )
                        if baseline is None:
                            from .feasibility import make_planner

                            baseline = make_planner(policy_id, contexts[e.key], e)
                        rows = []
                        while not env.terminated:
                            if time.monotonic() - clock > config["max_runtime_seconds"]:
                                raise TimeoutError("CPU diagnostic time limit reached")
                            if config["mode"] == "feasibility":
                                from .feasibility import check_memory

                                check_memory(config)
                            record = env.observe()
                            view = render(record, representation)
                            try:
                                action = baseline.act(view, representation)
                            except Exception as error:  # noqa: BLE001 - policy failures are measured outcomes
                                # Preserve the denominator and execute logged fallback for policy failures.
                                action = {"policy_error": type(error).__name__}
                                errors.append(
                                    {
                                        "episode_id": e.key,
                                        "seed": seed,
                                        "policy_id": policy_id,
                                        "representation": representation,
                                        "step": record.visit,
                                        "category": type(error).__name__,
                                    }
                                )
                            if isinstance(action, str):
                                raw = action
                            else:
                                try:
                                    raw = json.dumps(action, sort_keys=True, allow_nan=False)
                                except (TypeError, ValueError):
                                    # Preserve invalid policy output rather than dropping a cell.
                                    raw = repr(action)
                            _, reward, _, info = env.step(raw)
                            row = {
                                "run_id": run_id,
                                "episode_id": e.key,
                                "patient_cluster_id": e.patient_cluster,
                                "task_id": e.task_code,
                                "seed": seed,
                                "policy_id": policy_id,
                                "representation": representation,
                                "information_condition": "privileged_schedule_parameters"
                                if policy_id == "privileged_oracle"
                                else "privileged_parameters_only"
                                if policy_id == "known_parameters_unknown_schedule"
                                else "privileged_schedule_only"
                                if policy_id in {"prior_known_schedule", "posterior_known_schedule"}
                                else "observable_history_and_fixed_prior"
                                if policy_id in PLANNERS
                                else "observable_history_only",
                                "step": record.visit,
                                "gap_days": record.gap_days,
                                "observation_before_action": json.dumps(view, sort_keys=True),
                                "canonical_record_sha256": canonical_hash(record),
                                "raw_response": raw,
                                "reward": reward,
                                "policy_diagnostics": json.dumps(
                                    getattr(baseline, "diagnostics", {}), sort_keys=True
                                ),
                                **info,
                            }
                            rows.append(row)
                            if representation == "language_track_a":
                                language.append(
                                    {
                                        "episode_id": e.key,
                                        "seed": seed,
                                        "policy_id": policy_id,
                                        "step": record.visit,
                                        **view,
                                        "canonical_record_sha256": canonical_hash(record),
                                    }
                                )
                        trajectories.extend(rows)
                        episode_rows.append(
                            {
                                "run_id": run_id,
                                "episode_id": e.key,
                                "patient_cluster_id": e.patient_cluster,
                                "task_id": e.task_code,
                                "seed": seed,
                                "policy_id": policy_id,
                                "representation": representation,
                                "utility": float(np.mean([r["outcome"] for r in rows])),
                                "terminal_outcome": rows[-1]["outcome"],
                                "n_steps": len(rows),
                                "invalid_actions": sum(not r["valid_action"] for r in rows),
                                "fallbacks": sum(r["fallback_used"] for r in rows),
                                "budget_used_units": e.budget_units - rows[-1]["budget_after"],
                                "budget_remaining_units": rows[-1]["budget_after"],
                            }
                        )
        frame = pd.DataFrame(episode_rows)
        anchors = frame[frame.representation == "vector"].pivot(
            index=["episode_id", "seed"], columns="policy_id", values="utility"
        )
        for row in episode_rows:
            anchor = anchors.loc[(row["episode_id"], row["seed"])]
            denominator = float(anchor.privileged_oracle - anchor.uniform_budget)
            row["oracle_utility"] = float(anchor.privileged_oracle)
            row["reference_utility"] = float(anchor.uniform_budget)
            row["oracle_regret"] = row["oracle_utility"] - row["utility"]
            row["normalization_denominator"] = denominator
            row["normalized_score"] = (
                (row["utility"] - row["reference_utility"]) / denominator
                if denominator > config["normalization_tolerance"]
                else None
            )
        frame = pd.DataFrame(episode_rows)
        cells = []
        for (policy, representation, seed), group in frame.groupby(
            ["policy_id", "representation", "seed"]
        ):
            defined = group.normalized_score.dropna()
            cells.append(
                {
                    "policy_id": policy,
                    "representation": representation,
                    "seed": int(seed),
                    "n_episodes": len(group),
                    "utility": float(group.utility.mean()),
                    "oracle_regret": float(group.oracle_regret.mean()),
                    "normalized_score": float(defined.mean()) if len(defined) else None,
                    "normalized_score_n_defined": len(defined),
                    "invalid_action_rate": float(group.invalid_actions.sum() / group.n_steps.sum()),
                    "fallback_rate": float(group.fallbacks.sum() / group.n_steps.sum()),
                }
            )
        metrics = {
            "schema_version": "benchmark_metrics_v1",
            "run_id": run_id,
            "primary_metric": "oracle_regret",
            "cells": cells,
        }
        write_json(run_dir / "metrics.json", metrics)
        write_json(
            run_dir / "paired_metrics.json", paired_summary(frame, config["bootstrap_draws"])
        )
        frame.to_parquet(run_dir / "episode_metrics.parquet", index=False)
        pd.DataFrame(trajectories).to_parquet(run_dir / "trajectories.parquet", index=False)
        pd.DataFrame(cells).to_csv(run_dir / "summary.csv", index=False)
        (run_dir / "summary.md").write_text(
            f"# {run_id}\n\nCPU engineering diagnostic only; not a scientific benchmark conclusion.\n\n"
            f"Mode: {config['mode']}. Episodes: {len(episodes)}. Seeds: {config['seeds']}.\n\n"
            "Vector and language run the SAME deterministic decoding policies. Zero gap tests plumbing, "
            "not LLM capability. Oracle has true parameters/full schedule, never future noise.\n\n"
            "No GPU, LLM API calls, training or remote publication. Checkpoints are empty by design.\n"
        )
        write_jsonl(run_dir / "language_records.jsonl.gz", language, compressed=True)
        write_jsonl(run_dir / "llm_calls.jsonl.gz", [], compressed=True)
        write_jsonl(run_dir / "errors.jsonl", errors)
        (run_dir / "stdout.log").write_text(
            f"CPU_DIAGNOSTIC_FINISHED cells={len(cells)} policy_errors={len(errors)}\n"
        )
        if config["mode"] == "feasibility":
            from .feasibility import check_memory
            from .feasibility_analysis import analyze

            analysis = analyze(frame, pd.DataFrame(trajectories), config, inputs)
            write_json(run_dir / "feasibility_analysis.json", analysis)
            pd.DataFrame(analysis["contrasts"]).to_csv(
                run_dir / "feasibility_contrasts.csv", index=False
            )
            manifest["peak_rss_mib"] = check_memory(config)
            manifest["research_status"] = "exploratory_cpu_feasibility_not_confirmatory"
        manifest.update(
            status="complete_local_unpublished",
            completed_utc=utc_now(),
            elapsed_seconds=time.monotonic() - clock,
            policy_errors=len(errors),
            files=file_inventory(run_dir),
        )
        write_json(run_dir / "manifest.json", manifest)
        validate_run(run_dir)
        if time.monotonic() - clock > config["max_runtime_seconds"]:
            raise TimeoutError("CPU run exceeded wall limit during artifact verification")
        if config["mode"] == "feasibility":
            manifest["peak_rss_mib"] = check_memory(config)
        manifest["elapsed_seconds"] = time.monotonic() - clock
        manifest["schema_validation"] = "passed"
        write_json(run_dir / "manifest.json", manifest)
    except Exception as error:
        manifest.update(
            status="failed",
            completed_utc=utc_now(),
            elapsed_seconds=time.monotonic() - clock,
            failure_type=type(error).__name__,
            files=file_inventory(run_dir),
        )
        write_json(run_dir / "manifest.json", manifest)
        raise
    return run_dir


def replay(run_dir: Path) -> int:
    manifest = validate_run(run_dir)
    if manifest["status"] != "complete_local_unpublished":
        raise ValueError("Cannot replay an incomplete run")
    plan = json.loads((run_dir / "episode_plan.json").read_text())["episodes"]
    if json_hash(plan) != manifest["episode_plan_sha256"]:
        raise ValueError("Episode plan hash mismatch")
    episodes = {}
    for row in plan:
        row["parameters"] = Parameters(**row["parameters"])
        row["gaps"], row["action_units"] = tuple(row["gaps"]), tuple(row["action_units"])
        episodes[row["key"]] = Episode(**row)
    trajectories = pd.read_parquet(run_dir / "trajectories.parquet")
    contexts = (
        json.loads((run_dir / "policy_contexts.json").read_text())
        if (run_dir / "policy_contexts.json").exists()
        else {}
    )
    count = 0
    for (key, seed, policy_id, representation), group in trajectories.groupby(
        ["episode_id", "seed", "policy_id", "representation"]
    ):
        env = DoseEnvironment(episodes[key], int(seed))
        planner = None
        if policy_id in PLANNERS:
            from .feasibility import make_planner

            planner = make_planner(policy_id, contexts[key], episodes[key])
        for row in group.sort_values("step").itertuples():
            record = env.observe()
            if canonical_hash(record) != row.canonical_record_sha256:
                raise ValueError("Replay canonical observation mismatch")
            if render(record, representation) != json.loads(row.observation_before_action):
                raise ValueError("Replay policy view mismatch")
            if planner is not None and row.valid_action:
                action = planner.act(json.loads(row.observation_before_action), representation)
                if action != json.loads(row.raw_response):
                    raise ValueError("Replay planning action mismatch")
                if planner.diagnostics != json.loads(row.policy_diagnostics):
                    raise ValueError("Replay posterior/prediction mismatch")
            _, reward, _, info = env.step(row.raw_response)
            if (
                abs(info["outcome"] - row.outcome) > 1e-12
                or abs(reward - row.reward) > 1e-12
                or info["executed_action"] != row.executed_action
                or info["budget_after"] != row.budget_after
                or info["fallback_used"] != row.fallback_used
            ):
                raise ValueError("Replay action/outcome/budget mismatch")
            count += 1
    return count
