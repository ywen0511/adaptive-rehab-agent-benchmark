"""Small synthetic multi-candidate robustness matrix with complete local replay."""

from __future__ import annotations

import itertools
import json
import math
import time
import uuid
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import environment_provenance, file_inventory, utc_now, write_json, write_jsonl
from .data import ROOT, json_hash, sha256
from .environment import DoseEnvironment, Episode, stream
from .model import Belief, Parameters, filter_step
from .night_atlas import schedules
from .night_resources import load_config, require_supervisor
from .planning import FinitePriorPlanner, PlanningPrior
from .policies import Baseline
from .representations import canonical_hash, render

CONFIG = load_config(
    "night_priors", "ed5b2be3be7ea34673d1762cd3819474fa26fbade36c77ebe3c7b5a509e5aff2"
)
FAMILY = load_config(
    "night_parameter_family", "9dffd17c8b875075c81789fed86fa49560d7a9dec3227ba7a4bbc5dc05fe8e07"
)


def profile(alpha, noise):
    return Parameters(
        FAMILY["b"],
        FAMILY["D_intercept"] + FAMILY["D_slope"] * alpha,
        FAMILY["kappa_intercept"] + FAMILY["kappa_slope"] * alpha,
        FAMILY["tau_intercept"] + FAMILY["tau_slope"] * alpha,
        FAMILY["sigma_base"] * noise,
        FAMILY["q_base"] * noise**2,
    )


def prepare():
    plan, contexts = [], {}
    conditions = itertools.product(
        CONFIG["prior_conditions"],
        CONFIG["weights"],
        CONFIG["noise_scales"],
        CONFIG["initializations"],
    )
    for condition, weight, noise, init in conditions:
        support = FAMILY["narrow_support" if condition == "narrow_support" else "full_support"]
        candidates = np.linspace(*support, FAMILY["candidate_count"])
        truth = FAMILY["truth_offset" if condition == "offset_truth" else "truth_in_support"]
        weights = (
            np.ones(len(candidates))
            if weight == "uniform"
            else np.exp(FAMILY["skew_log_slope"] * candidates)
        )
        weights = weights / weights.sum()
        label = f"{condition}_{weight}_n{noise}_{init}"
        for index, alpha in enumerate(truth):
            key = f"{label}_truth{index}"
            noise_key = f"night_truth{index}"
            gaps = (
                0.0,
                *map(
                    float,
                    stream(CONFIG["schedule_seed"], noise_key, "gaps").choice(
                        CONFIG["gap_values"], size=11, p=CONFIG["gap_probabilities"]
                    ),
                ),
            )
            e = Episode(
                key,
                f"synthetic_truth{index}",
                0,
                profile(alpha, noise),
                gaps,
                tuple(CONFIG["action_units"]),
                0.25,
                12,
                12,
                init,
                "synthetic_multi_prior_not_population",
                True,
                noise_key,
            )
            plan.append(asdict(e))
            contexts[key] = {
                "candidates": [asdict(profile(a, noise)) for a in candidates],
                "candidate_probabilities": weights.tolist(),
                "gap_values": CONFIG["gap_values"],
                "gap_probabilities": CONFIG["gap_probabilities"],
                "initialization": init,
                "condition": label,
                "prior_condition": condition,
                "weight_condition": weight,
                "noise_scale": noise,
                "truth_in_support": bool(any(np.isclose(alpha, candidates))),
                "access": "shared_synthetic_prior_no_truth_index",
            }
    return plan, contexts


def planner(policy, context, e):
    candidates = tuple(Parameters(**p) for p in context["candidates"])
    weights = tuple(context["candidate_probabilities"])
    if policy == "known_parameters_unknown_schedule":
        candidates, weights = (e.parameters,), (1.0,)
    prior = PlanningPrior(
        candidates,
        tuple(context["gap_values"]),
        tuple(context["gap_probabilities"]),
        context["initialization"],
        weights,
    )
    schedule = e.gaps if policy in {"prior_known_schedule", "posterior_known_schedule"} else None
    return FinitePriorPlanner(policy, prior, schedule)


def common_predictions(record, context, dose):
    """Same history/action for both weightings; BOTH update candidate latent beliefs."""
    logs, predictions = [], []
    for raw, w in zip(context["candidates"], context["candidate_probabilities"]):
        p = Parameters(**raw)
        b = Belief(0.0, p.q * p.tau / 2 if context["initialization"] == "stationary_ou" else 0.0)
        log = math.log(w)
        for (_, gap, action, outcome), present in zip(record.history, record.padding_mask):
            if present:
                b, mean, variance = filter_step(p, b, gap, action, outcome)
                log -= 0.5 * (math.log(2 * math.pi * variance) + (outcome - mean) ** 2 / variance)
        logs.append(log)
        predictions.append(filter_step(p, b, record.gap_days, dose, None)[1])
    weights = np.exp(np.array(logs) - max(logs))
    weights /= weights.sum()
    return {
        "fixed_weight_mean": float(np.dot(context["candidate_probabilities"], predictions)),
        "posterior_weight_mean": float(np.dot(weights, predictions)),
        "posterior": weights.tolist(),
    }


def simulate(e, context, seed, policy):
    env = DoseEnvironment(e, seed)
    oracle = (
        tuple(schedules(e)["schedules"]["oracle"]["actions"])
        if policy == "privileged_oracle"
        else None
    )
    agent = (
        Baseline(policy, stream(seed, e.key, "policy"), 0.6, oracle)
        if policy in {"uniform_budget", "privileged_oracle"}
        else planner(policy, context, e)
    )
    rows = []
    for step in range(len(e.gaps)):
        record = env.observe()
        view = render(record, "vector")
        error = None
        try:
            response = agent.act(view, "vector")
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
            raw = json.dumps({"policy_error": error})
        else:
            try:
                raw = (
                    response if isinstance(response, str) else json.dumps(response, allow_nan=False)
                )
            except (TypeError, ValueError):
                raw = repr(response)  # retain malformed output, do not replace with an exception
        _, reward, done, info = env.step(raw)
        row = {
            "episode_id": e.key,
            "seed": seed,
            "policy_id": policy,
            "step": step,
            "observation": view,
            "canonical_sha256": canonical_hash(record),
            "raw_response": raw,
            "policy_exception": error,
            "diagnostics": getattr(agent, "diagnostics", {}),
            "reward": reward,
            "terminated": done,
            **info,
        }
        if policy == "uniform_budget":
            row["common_prediction"] = common_predictions(record, context, info["executed_action"])
        rows.append(row)
    return rows


def metrics(rows, contexts):
    cells = {}
    for row in rows:
        cells.setdefault((row["episode_id"], row["seed"], row["policy_id"]), []).append(row)
    episodes = []
    for (key, seed, policy), values in cells.items():
        if [v["step"] for v in values] != list(range(12)) or not values[-1]["terminated"]:
            raise ValueError("Missing or out-of-order trajectory steps")
        episodes.append(
            {
                "episode_id": key,
                "seed": seed,
                "policy": policy,
                "condition": contexts[key]["condition"],
                "utility": math.fsum(v["outcome"] for v in values) / 12,
                "fallbacks": sum(v["fallback_used"] for v in values),
                "invalid": sum(not v["valid_action"] for v in values),
                "exceptions": sum(v["policy_exception"] is not None for v in values),
                "transitions": len(values),
            }
        )
    frame = pd.DataFrame(episodes)
    table = frame.pivot(
        index=["episode_id", "seed", "condition"], columns="policy", values="utility"
    ).reset_index()
    table.columns.name = None
    table["headroom"] = table.privileged_oracle - table.uniform_budget
    table["feedback_unknown"] = table.posterior_unknown_schedule - table.prior_unknown_schedule
    table["feedback_known"] = table.posterior_known_schedule - table.prior_known_schedule
    table["schedule_gain_posterior"] = (
        table.posterior_known_schedule - table.posterior_unknown_schedule
    )
    table["remaining_gap"] = table.privileged_oracle - table.posterior_unknown_schedule
    table["schedule_gap_known_parameters"] = (
        table.privileged_oracle - table.known_parameters_unknown_schedule
    )
    contrasts = [
        "headroom",
        "feedback_unknown",
        "feedback_known",
        "schedule_gain_posterior",
        "remaining_gap",
        "schedule_gap_known_parameters",
    ]
    summary = table.groupby("condition")[contrasts].mean().reset_index()
    prediction = []
    for condition in sorted({c["condition"] for c in contexts.values()}):
        values = [
            r
            for r in rows
            if r["policy_id"] == "uniform_budget"
            and contexts[r["episode_id"]]["condition"] == condition
        ]
        prediction.append(
            {
                "condition": condition,
                "steps": len(values),
                **{
                    f"{name}_rmse": math.sqrt(
                        math.fsum(
                            (r["common_prediction"][name] - r["outcome"]) ** 2 for r in values
                        )
                        / len(values)
                    )
                    for name in ("fixed_weight_mean", "posterior_weight_mean")
                },
            }
        )
    return frame, table, summary, pd.DataFrame(prediction)


def validate(path: Path):
    m = json.loads((path / "manifest.json").read_text())
    config = json.loads((path / "config.json").read_text())
    if config != CONFIG or json_hash(config) != m["config_sha256"]:
        raise ValueError("Prior resolved configuration mismatch")
    family_file = path / "parameter_family.json"
    if family_file.exists() and json.loads(family_file.read_text()) != FAMILY:
        raise ValueError("Synthetic parameter-family export mismatch")
    if m["status"] != "complete_local_unpublished" or m["files"] != file_inventory(path):
        raise ValueError("Prior artifact inventory/status mismatch")
    plan = json.loads((path / "episode_plan.json").read_text())
    contexts = json.loads((path / "contexts.json").read_text())
    rows = [json.loads(line) for line in (path / "trajectories.jsonl").read_text().splitlines()]
    if json_hash(plan) != m["plan_sha256"] or json_hash(contexts) != m["contexts_sha256"]:
        raise ValueError("Prior plan/context mismatch")
    expected_plan, expected_contexts = prepare()
    if json_hash(plan) != json_hash(expected_plan) or contexts != expected_contexts:
        raise ValueError("Prior provenance differs from frozen generator/config")
    reconstructed = []
    for raw in plan:
        e = Episode(**{**raw, "parameters": Parameters(**raw["parameters"])})
        for seed, policy in itertools.product(CONFIG["seeds"], CONFIG["policies"]):
            reconstructed.extend(simulate(e, contexts[e.key], seed, policy))
    if json_hash(rows) != json_hash(reconstructed):
        raise ValueError("Prior observation/action/posterior/environment replay mismatch")
    for name, table in zip(
        ("episode_metrics", "contrasts", "summary", "prediction"), metrics(rows, contexts)
    ):
        pd.testing.assert_frame_equal(
            pd.read_csv(path / f"{name}.csv"),
            table,
            check_dtype=False,
            check_like=True,
            rtol=1e-10,
            atol=1e-12,
        )
    return len(rows)


def run():
    require_supervisor()
    start = time.monotonic()
    path = (
        ROOT
        / "outputs/runs"
        / f"{utc_now()[:19].replace('-', '').replace(':', '')}Z_night_priors_{uuid.uuid4().hex[:8]}"
    )
    path.mkdir(parents=True)
    plan, contexts = prepare()
    write_json(path / "config.json", CONFIG)
    write_json(path / "episode_plan.json", plan)
    write_json(path / "contexts.json", contexts)
    write_json(path / "parameter_family.json", FAMILY)
    m = {
        "status": "running",
        "artifact_type": "night_prior_rollout_v1",
        "environment": environment_provenance(),
        "config_sha256": json_hash(CONFIG),
        "plan_sha256": json_hash(plan),
        "contexts_sha256": json_hash(contexts),
        "prospective_plan_sha256": sha256(ROOT / "reports/night_20260911/PLAN.md"),
        "files": [],
    }
    write_json(path / "manifest.json", m)
    rows = []
    try:
        for raw in plan:
            e = Episode(**{**raw, "parameters": Parameters(**raw["parameters"])})
            for seed, policy in itertools.product(CONFIG["seeds"], CONFIG["policies"]):
                rows.extend(simulate(e, contexts[e.key], seed, policy))
        if len(rows) != CONFIG["transitions"]:
            raise ValueError("Unexpected number of transitions")
        write_jsonl(path / "trajectories.jsonl", rows)
        write_jsonl(
            path / "errors.jsonl",
            [r for r in rows if r["policy_exception"] or not r["valid_action"]],
        )
        for name, table in zip(
            ("episode_metrics", "contrasts", "summary", "prediction"), metrics(rows, contexts)
        ):
            table.to_csv(path / f"{name}.csv", index=False)
        m.update(
            status="complete_local_unpublished",
            elapsed_seconds=time.monotonic() - start,
            files=file_inventory(path),
        )
        write_json(path / "manifest.json", m)
        print(
            f"NIGHT PRIORS {path} transitions={len(rows)} elapsed={time.monotonic() - start:.3f}",
            flush=True,
        )
    except Exception as exc:
        write_jsonl(path / "partial_trajectories.jsonl", rows)
        m.update(status="failed", failure=repr(exc), files=file_inventory(path))
        write_json(path / "manifest.json", m)
        raise
    return path


if __name__ == "__main__":
    run()
