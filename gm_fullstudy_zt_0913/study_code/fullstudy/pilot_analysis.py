"""CPU analysis of a Tier-S live pilot run (protocol section 7). Reads saved artifacts only."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .common import derive_seed, file_inventory, read_jsonl, utc_now, write_json
from rehab_benchmark.environment import DoseEnvironment  # noqa: E402
from rehab_benchmark.planning import FinitePriorPlanner  # noqa: E402
from rehab_benchmark.pilot_offline import unpack  # noqa: E402
from rehab_benchmark.policies import (  # noqa: E402
    action_value,
    balanced_front_schedule,
    exact_oracle,
    learning_weights,
)
from rehab_benchmark.representations import render  # noqa: E402


def stratum(world):
    return world["episode"]["key"].rsplit("/", 1)[0]


def expected_utility(episode, units):
    """Action-dependent expected mean outcome; process/observation noise has zero mean."""
    weights = learning_weights(episode)
    return episode.parameters.b + math.fsum(
        action_value(episode, t, u, weights) for t, u in enumerate(units)
    ) / len(episode.gaps)


def independent_expected_utility(episode, units):
    """Triangular impulse convolution, independent of learning_weights/action_value."""
    p = episode.parameters
    times = np.cumsum(episode.gaps)
    doses = np.asarray(units, dtype=float) * episode.dose_unit
    fo = np.where(doses > 0, doses ** p.observation_gamma, 0.0)
    fl = np.where(doses > 0, doses ** p.learning_gamma, 0.0)
    retention = np.triu(np.exp(-np.maximum(times[None, :] - times[:, None], 0) / p.tau), k=1)
    return float(p.b + (np.sum(p.D * fo) + np.sum((p.kappa * fl)[:, None] * retention)) / len(units))


def stratified_bootstrap(values_by_world, strata_by_world, draws, label, base_seed):
    """Paired, stratified within the 12 design cells, equal cell weights."""
    cells = defaultdict(list)
    for w, v in values_by_world.items():
        if v is not None and not (isinstance(v, float) and math.isnan(v)):
            cells[strata_by_world[w]].append(v)
    cells = {k: np.asarray(v, dtype=float) for k, v in sorted(cells.items())}
    if not cells:
        return {"mean": None, "ci95": None, "n_worlds": 0}
    point = float(np.mean([v.mean() for v in cells.values()]))
    rng = np.random.default_rng(derive_seed(base_seed, label))
    samples = np.empty(draws)
    for i in range(draws):
        samples[i] = np.mean([v[rng.integers(len(v), size=len(v))].mean() for v in cells.values()])
    lo, hi = np.quantile(samples, [0.025, 0.975])
    return {
        "mean": point,
        "ci95": [float(lo), float(hi)],
        "n_worlds": int(sum(len(v) for v in cells.values())),
        "n_cells": len(cells),
        "draws": draws,
        "seed_label": label,
    }


def run_offline_policy(world, policy_id):
    episode, prior = unpack(world)
    env = DoseEnvironment(episode, world["seed"])
    units, outcomes = [], []
    planner = None
    if policy_id in {"prior_unknown_schedule", "posterior_unknown_schedule"}:
        planner = FinitePriorPlanner(policy_id, prior)
    while not env.terminated:
        record = env.observe()
        if policy_id == "uniform_budget":
            feasible = [u for u, ok in zip(record.action_units, record.action_mask) if ok]
            target = record.remaining_budget_units / (record.horizon - record.visit)
            dose = min(feasible, key=lambda u: (abs(u - target), u)) * record.dose_unit
        elif policy_id == "balanced_front":
            dose = (
                balanced_front_schedule(record.horizon, record.action_units, record.initial_budget_units)[record.visit]
                * record.dose_unit
            )
        elif policy_id == "privileged_oracle":
            dose = exact_oracle(episode)[0][record.visit] * record.dose_unit
        else:
            dose = planner.act(render(record, "vector"), "vector")["normalized_dose"]
        _, _, _, info = env.step(json.dumps({"normalized_dose": dose}))
        if not info["valid_action"]:
            raise ValueError(f"Offline comparator {policy_id} produced an invalid action")
        units.append(info["executed_units"])
        outcomes.append(info["outcome"])
    return units, outcomes


def analyze(run_dir: Path) -> dict:
    run_dir = Path(run_dir)
    cfg = json.loads((run_dir / "config.resolved.json").read_text())["pilot"]
    worlds = json.loads((run_dir / "worlds.privileged.json").read_text())["eval"]
    rows = read_jsonl(run_dir / "executions.jsonl")
    raw = read_jsonl(run_dir / "raw_events.jsonl")
    draws, bseed, tol = cfg["bootstrap_draws"], cfg["bootstrap_seed"], cfg["tie_tolerance"]
    strata = {i: stratum(w) for i, w in enumerate(worlds)}
    out = {"generated_utc": utc_now(), "run_dir": str(run_dir), "interpretation": (
        "Synthetic same-model interface pilot with Qwen3-8B; model-conditional simulated decision "
        "quality, not treatment efficacy, clinical-language understanding or population inference.")}

    # ---- stage accounting -------------------------------------------------------------
    stage_summary = {}
    for stage in ("dev", "p_primary", "p_repeat", "closed", "information_loss"):
        rs = [r for r in rows if r["stage"] == stage]
        by_arm = defaultdict(list)
        for r in rs:
            by_arm[r["arm"]].append(r)
        stage_summary[stage] = {
            arm: {
                "attempted": len(v),
                "valid": sum(r["execution"]["valid_action"] for r in v),
                "failure_rate": sum(not r["execution"]["valid_action"] for r in v) / len(v),
                "violations": dict(Counter(str(r["execution"]["violation_reason"]) for r in v)),
                "response_errors": dict(Counter(str(r["execution"]["response_error"]) for r in v)),
                "finish_reasons": dict(Counter(str(r["finish_reason"]) for r in v)),
                "input_tokens_mean": float(np.mean([r["input_tokens"] for r in v])),
                "input_tokens_max": int(max(r["input_tokens"] for r in v)),
                "output_tokens_mean": float(np.mean([r["output_tokens"] or 0 for r in v])),
            }
            for arm, v in sorted(by_arm.items())
        }
    out["stage_summary"] = stage_summary
    out["raw_reply_examples"] = {
        stage: sorted({(e["result"]["raw"] or "<null>")[:120] for e in raw if e["stage"] == stage})[:12]
        for stage in ("dev", "p_primary", "closed")
    }

    # ---- stage P: fixed-history probes ---------------------------------------------------
    probe = {(r["stage"], r["world_index"], r["step"], r["arm"]): r for r in rows if r["stage"] != "closed"}

    def fail(r):
        return float(not r["execution"]["valid_action"])

    def loss(r):
        return r["executed_conditional_loss"] * cfg["horizon"]  # horizon-scaled

    def requested_loss(r):
        if not r["execution"]["valid_action"]:
            return None
        return loss(r)

    def optimal(r):
        return float(r["execution"]["executed_units"] in r["scores"]["optimal_units"])

    def per_world(stage_a, arm_a, stage_b, arm_b, fn):
        values = {}
        for w in range(len(worlds)):
            diffs = []
            for step in cfg["probe_visits"]:
                a, b = probe[(stage_a, w, step, arm_a)], probe[(stage_b, w, step, arm_b)]
                va, vb = fn(a), fn(b)
                if va is not None and vb is not None:
                    diffs.append(va - vb)
            values[w] = float(np.mean(diffs)) if diffs else None
        return values

    p_results = {}
    for arm in cfg["p_primary_arms"]:
        rs = [r for r in rows if r["stage"] == "p_primary" and r["arm"] == arm]
        p_results[arm] = {
            "first_attempt_failure_rate": float(np.mean([fail(r) for r in rs])),
            "failures": int(sum(fail(r) for r in rs)),
            "n": len(rs),
            "mean_horizon_scaled_conditional_loss_fallback_inclusive": float(np.mean([loss(r) for r in rs])),
            "optimal_action_rate_tie_aware": float(np.mean([optimal(r) for r in rs])),
        }
    contrasts = {}
    for other in ("L0", "L-label", "L-order", "L-number"):
        base = "J0" if other == "L0" else "L0"
        name = f"{other}_minus_{base}"
        contrasts[name] = {
            "failure_rate": stratified_bootstrap(per_world("p_primary", other, "p_primary", base, fail), strata, draws, f"P/{name}/fail", bseed),
            "conditional_loss_fallback_inclusive": stratified_bootstrap(per_world("p_primary", other, "p_primary", base, loss), strata, draws, f"P/{name}/loss", bseed),
            "conditional_loss_valid_requests_only": stratified_bootstrap(per_world("p_primary", other, "p_primary", base, requested_loss), strata, draws, f"P/{name}/reqloss", bseed),
            "optimal_rate": stratified_bootstrap(per_world("p_primary", other, "p_primary", base, optimal), strata, draws, f"P/{name}/opt", bseed),
        }
        pairs = [(probe[("p_primary", w, s, other)], probe[("p_primary", w, s, base)]) for w in range(len(worlds)) for s in cfg["probe_visits"]]
        contrasts[name]["executed_action_disagreement_rate"] = float(np.mean([a["execution"]["executed_units"] != b["execution"]["executed_units"] for a, b in pairs]))
        valid_pairs = [(a, b) for a, b in pairs if a["execution"]["valid_action"] and b["execution"]["valid_action"]]
        contrasts[name]["mean_abs_normalized_dose_difference_valid_pairs"] = (
            float(np.mean([abs(a["execution"]["executed_action"] - b["execution"]["executed_action"]) for a, b in valid_pairs])) if valid_pairs else None
        )
        contrasts[name]["n_valid_pairs"] = len(valid_pairs)
    out["stage_P"] = {"arms": p_results, "contrasts": contrasts, "primary_endpoint": "L0_minus_J0.failure_rate"}

    repeat = {}
    for arm in cfg["p_repeat_arms"]:
        pairs = [(probe[("p_primary", w, s, arm)], probe[("p_repeat", w, s, arm)]) for w in range(len(worlds)) for s in cfg["probe_visits"]]
        raw_first = {(e["world_index"], e["step"], e["arm"]): e["result"]["raw"] for e in raw if e["stage"] == "p_primary"}
        raw_rep = {(e["world_index"], e["step"], e["arm"]): e["result"]["raw"] for e in raw if e["stage"] == "p_repeat"}
        keys = [(w, s, arm) for w in range(len(worlds)) for s in cfg["probe_visits"]]
        repeat[arm] = {
            "executed_action_agreement": float(np.mean([a["execution"]["executed_units"] == b["execution"]["executed_units"] for a, b in pairs])),
            "identical_raw_text": float(np.mean([raw_first[k] == raw_rep[k] for k in keys])),
            "failure_rate_first": float(np.mean([fail(a) for a, _ in pairs])),
            "failure_rate_repeat": float(np.mean([fail(b) for _, b in pairs])),
        }
    out["stage_P_repeat_instability"] = repeat

    # ---- stage C: closed loop -----------------------------------------------------------
    closed = defaultdict(list)
    for r in rows:
        if r["stage"] == "closed":
            closed[(r["world_index"], r["arm"])].append(r)
    per_world_c, policy_utils = {}, defaultdict(dict)
    for w, world in enumerate(worlds):
        episode, _ = unpack(world)
        oracle_units, _ = exact_oracle(episode)
        oracle_eu = expected_utility(episode, oracle_units)
        if not math.isclose(oracle_eu, independent_expected_utility(episode, oracle_units), abs_tol=1e-12):
            raise ValueError("Independent utility reconstruction disagrees")
        record = {"world_key": world["episode"]["key"], "cell": world["cell"], "oracle_expected_utility": oracle_eu}
        for arm in cfg["closed_loop_arms"]:
            steps = sorted(closed[(w, arm)], key=lambda r: r["step"])
            if [r["step"] for r in steps] != list(range(cfg["horizon"])):
                raise ValueError("Incomplete closed-loop trajectory")
            units = [r["execution"]["executed_units"] for r in steps]
            eu = expected_utility(episode, units)
            if not math.isclose(eu, independent_expected_utility(episode, units), abs_tol=1e-12):
                raise ValueError("Independent utility reconstruction disagrees")
            realized = math.fsum(r["execution"]["outcome"] for r in steps) / cfg["horizon"]
            record[arm] = {
                "units": units,
                "expected_utility": eu,
                "realized_utility": realized,
                "regret_to_oracle": oracle_eu - eu,
                "failures": sum(not r["execution"]["valid_action"] for r in steps),
                "unspent_units": steps[-1]["execution"]["budget_after"],
            }
            if oracle_eu - eu < -1e-10:
                raise ValueError("Policy above privileged oracle: validation failure")
            policy_utils[arm][w] = eu
        for pid in ("uniform_budget", "balanced_front", "prior_unknown_schedule", "posterior_unknown_schedule", "privileged_oracle"):
            units, outcomes = run_offline_policy(world, pid)
            record[pid] = {"units": units, "expected_utility": expected_utility(episode, units), "realized_utility": math.fsum(outcomes) / len(outcomes)}
            policy_utils[pid][w] = record[pid]["expected_utility"]
        record["headroom_oracle_minus_uniform"] = oracle_eu - record["uniform_budget"]["expected_utility"]
        record["headroom_oracle_minus_balanced_front"] = oracle_eu - record["balanced_front"]["expected_utility"]
        per_world_c[w] = record
    diff = {w: per_world_c[w]["L0"]["expected_utility"] - per_world_c[w]["J0"]["expected_utility"] for w in per_world_c}
    diff_realized = {w: per_world_c[w]["L0"]["realized_utility"] - per_world_c[w]["J0"]["realized_utility"] for w in per_world_c}
    head_bf = [per_world_c[w]["headroom_oracle_minus_balanced_front"] for w in per_world_c]
    head_u = [per_world_c[w]["headroom_oracle_minus_uniform"] for w in per_world_c]
    policy_summary = {}
    for pid, vals in policy_utils.items():
        regrets = {w: per_world_c[w]["oracle_expected_utility"] - v for w, v in vals.items()}
        policy_summary[pid] = {
            "mean_expected_utility": float(np.mean(list(vals.values()))),
            "mean_regret_to_oracle": stratified_bootstrap(regrets, strata, draws, f"C/regret/{pid}", bseed),
        }
    out["stage_C"] = {
        "primary_endpoint": "paired expected utility L0 - J0",
        "L0_minus_J0_expected_utility": stratified_bootstrap(diff, strata, draws, "C/L0-J0/eu", bseed),
        "L0_minus_J0_realized_utility": stratified_bootstrap(diff_realized, strata, draws, "C/L0-J0/realized", bseed),
        "direction_consistency": {"L0_better": sum(v > 1e-12 for v in diff.values()), "J0_better": sum(v < -1e-12 for v in diff.values()), "tie": sum(abs(v) <= 1e-12 for v in diff.values())},
        "policies": policy_summary,
        "headroom": {
            "oracle_minus_uniform": {"median": float(np.median(head_u)), "p90": float(np.quantile(head_u, 0.9)), "max": float(max(head_u))},
            "oracle_minus_balanced_front": {"median": float(np.median(head_bf)), "p90": float(np.quantile(head_bf, 0.9)), "max": float(max(head_bf))},
        },
        "failures": {arm: sum(per_world_c[w][arm]["failures"] for w in per_world_c) for arm in cfg["closed_loop_arms"]},
        "worlds": per_world_c,
    }

    # ---- information loss: difference-in-differences --------------------------------------
    info = {}
    for kind in ("round", "missing"):
        for metric, fn in (("failure_rate", fail), ("conditional_loss", loss)):
            values = {}
            for w in range(len(worlds)):
                d = []
                for s in cfg["probe_visits"]:
                    lval = fn(probe[("information_loss", w, s, f"L-{kind}")]) - fn(probe[("p_primary", w, s, "L0")])
                    jval = fn(probe[("information_loss", w, s, f"J-{kind}")]) - fn(probe[("p_primary", w, s, "J0")])
                    d.append(lval - jval)
                values[w] = float(np.mean(d))
            info[f"{kind}/{metric}"] = stratified_bootstrap(values, strata, draws, f"I/{kind}/{metric}", bseed)
        rs = [r for r in rows if r["stage"] == "information_loss" and r["arm"].endswith(kind)]
        info[f"{kind}/records_with_changed_fields"] = sum(1 for r in rs if r["changes"])
    out["information_loss_did"] = info

    # ---- protocol section 9 screening rules ------------------------------------------------
    tol_s = cfg["screening_tolerances"]
    primary = contrasts["L0_minus_J0"]["failure_rate"]
    util = out["stage_C"]["L0_minus_J0_expected_utility"]
    p_rates = [p_results["J0"]["first_attempt_failure_rate"], p_results["L0"]["first_attempt_failure_rate"]]
    rules = {
        "revise_rule_canonical_failure_above_5pct": any(r > 0.05 for r in p_rates),
        "format_effect_exceeds_tolerance": abs(primary["mean"]) * 100 > tol_s["failure_rate_pp"],
        "utility_effect_exceeds_tolerance": abs(util["mean"]) > tol_s["utility"],
        "utility_ci_within_tolerance": util["ci95"] is not None and -tol_s["utility"] <= util["ci95"][0] and util["ci95"][1] <= tol_s["utility"],
        "p90_headroom_oracle_minus_balanced_front_le_tolerance": out["stage_C"]["headroom"]["oracle_minus_balanced_front"]["p90"] <= tol_s["headroom_p90"],
    }
    if rules["utility_ci_within_tolerance"] and rules["p90_headroom_oracle_minus_balanced_front_le_tolerance"]:
        verdict = "evidence_weakening_a_larger_M1_utility_benchmark_in_this_setting"
    elif rules["format_effect_exceeds_tolerance"] or rules["utility_effect_exceeds_tolerance"]:
        verdict = "evidence_favoring_interface_study_if_direction_consistent_and_not_repeat_noise"
    else:
        verdict = "inconclusive"
    out["screening"] = {"rules": rules, "verdict": verdict, "tolerances": tol_s}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args(argv)
    result = analyze(args.run_dir)
    target = args.run_dir / "analysis"
    target.mkdir(exist_ok=True)
    write_json(target / "analysis.json", result)
    write_json(target / "inventory.json", file_inventory(args.run_dir, exclude=("manifest.json", "inventory.json")))
    print(json.dumps({k: result[k] for k in ("stage_P", "stage_P_repeat_instability", "screening")}, indent=1)[:6000])
    print(json.dumps({k: v for k, v in result["stage_C"].items() if k != "worlds"}, indent=1)[:4000])
    print(json.dumps(result["information_loss_did"], indent=1))


if __name__ == "__main__":
    main()
