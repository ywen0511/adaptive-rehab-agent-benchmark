"""Policy views, LLM prompt assembly, M1 tool, retrieval and strict action checking (Tier A)."""

from __future__ import annotations

import json
import math
import random

import numpy as np

from .common import STUDY, derive_seed, dumps, json_hash
from rehab_benchmark.environment import parse_action  # noqa: E402
from rehab_benchmark.language_variants import material  # noqa: E402
from rehab_benchmark.representations import render_language, render_vector  # noqa: E402

LLM_POLICIES = ("llm_direct", "llm_pure_icl", "llm_tool", "llm_retrieval")
CONDITIONS = ("primary", "stationary", "tb_reworded", "tb_rounded", "tb_distractor")
PROMPTS = {
    "core": (STUDY / "configs/prompts/fullstudy_core_v1.txt").read_text(),
    "m1": (STUDY / "configs/prompts/fullstudy_m1_v1.txt").read_text(),
}
DISTRACTORS = (
    "The session room was repainted last month.",
    "Parking near the clinic entrance was limited that day.",
    "The visit was scheduled in the afternoon slot.",
    "A new appointment reminder system was introduced this quarter.",
    "Staff noted the waiting area was busier than usual.",
    "The exercise mat was replaced with a newer model.",
    "The building's elevator was under routine maintenance.",
    "A follow-up questionnaire was mailed separately.",
)


# ----------------------------------------------------------------------------- views
def observation_content(record, representation, condition, episode_key, seed):
    """Agent-visible observation text. Track-B conditions change presentation, never budgets/masks."""
    render_seed = derive_seed("gm_fullstudy_v1", "render", condition, episode_key, seed, record.visit) % 2**31
    if condition in ("primary", "stationary"):
        if representation == "vector":
            return dumps(render_vector(record))
        return render_language(record)["text"]
    if condition == "tb_reworded":
        if representation != "language":
            raise ValueError("tb_reworded is a language-only stress condition")
        return material(record, "alternate_labels", render_seed)["language"]["text"]
    if condition == "tb_rounded":
        item = material(record, "rounded_outcomes_1dp", render_seed)
        return dumps(item["vector"]) if representation == "vector" else item["language"]["text"]
    if condition == "tb_distractor":
        if representation != "language":
            raise ValueError("tb_distractor is a language-only stress condition")
        lines = render_language(record)["text"].splitlines()
        rng = random.Random(render_seed)
        chosen = rng.sample(DISTRACTORS, 3)
        positions = sorted(rng.sample(range(1, len(lines)), 3), reverse=True)
        for pos, sentence in zip(positions, chosen):
            lines.insert(pos, sentence)
        return "\n".join(lines)
    raise ValueError(f"Unknown condition {condition}")


# ----------------------------------------------------------------------------- prompts
def prior_block(context, initialization):
    payload = {
        "candidates": context["candidates"],
        "candidate_prior_weights": context["candidate_probabilities"],
        "future_gap_values_days": context["gap_values"],
        "future_gap_probabilities": context["gap_probabilities"],
        "initialization": initialization,
    }
    return "Candidate prior (JSON):\n" + dumps(payload)


def system_prompt(policy_id, context, initialization):
    if policy_id in ("llm_direct", "llm_retrieval"):
        return PROMPTS["core"]
    if policy_id in ("llm_pure_icl", "llm_tool"):
        return PROMPTS["core"] + PROMPTS["m1"] + prior_block(context, initialization)
    raise ValueError(policy_id)


def tool_block(tool):
    return (
        "\n\nM1 planning tool output (computed only from the observation above and the shared "
        "prior; it ignores the value of information and is not guaranteed optimal):\n" + dumps(tool)
    )


def retrieval_block(cases):
    lines = ["\n\nTraining cases retrieved from OTHER simulated training episodes (not this episode):"]
    for i, c in enumerate(cases, 1):
        lines.append(f"Case {i}: " + dumps({k: c[k] for k in ("task_code", "planned_visits", "dose_unit",
                                                          "initial_budget_units", "dose_schedule",
                                                          "observed_outcomes", "mean_outcome")}))
    return "\n".join(lines)


def messages_for(policy_id, observation, context, initialization, tool=None, cases=None):
    user = observation
    if policy_id == "llm_tool":
        user += tool_block(tool)
    elif policy_id == "llm_retrieval":
        user += retrieval_block(cases)
    return [
        {"role": "system", "content": system_prompt(policy_id, context, initialization)},
        {"role": "user", "content": user},
    ]


def feasible_doses(record):
    return [u * record.dose_unit for u, ok in zip(record.action_units, record.action_mask) if ok]


def repair_messages(messages, raw, reason, record, mode="feasible_list"):
    """mode=feasible_list (primary protocol) lists the currently feasible doses; mode=generic only
    restates the output contract (repair ablation)."""
    if mode == "feasible_list":
        text = (f"Your previous reply could not be executed ({reason}). Reply with only "
                '{"normalized_dose": <number>} where the number is exactly one of the currently '
                f"feasible normalized doses: {json.dumps(feasible_doses(record))}.")
    elif mode == "generic":
        text = (f"Your previous reply could not be executed ({reason}). Reply with only "
                '{"normalized_dose": <number>} choosing a feasible dose for the current visit.')
    else:
        raise ValueError(mode)
    return messages + [
        {"role": "assistant", "content": raw if raw is not None else ""},
        {"role": "user", "content": text},
    ]


# ----------------------------------------------------------------------------- actions
def check_action(record, raw):
    """Exact replica of DoseEnvironment.step validation, applied to the agent's reply."""
    requested, reason = parse_action(raw) if raw is not None else (None, "invalid_json")
    doses = [u * record.dose_unit for u in record.action_units]
    index = doses.index(requested) if requested in doses else None
    if reason is None and index is None:
        matches = [i for i, d in enumerate(doses)
                   if abs(d - requested) <= 2 * max(math.ulp(d), math.ulp(requested))]
        if len(matches) == 1:
            index = matches[0]
    if reason is None and index is None:
        reason = "off_grid"
    if reason is None and not record.action_mask[index]:
        reason = "budget_or_future_minimum"
    return requested, index, reason


def uniform_dose(record):
    feasible = [u for u, ok in zip(record.action_units, record.action_mask) if ok]
    target = record.remaining_budget_units / (record.horizon - record.visit)
    return min(feasible, key=lambda u: (abs(u - target), u)) * record.dose_unit


# ----------------------------------------------------------------------------- M1 tool
def tool_output(record, planning_prior):
    from rehab_benchmark.planning import FinitePriorPlanner, allocation, expected_values

    planner = FinitePriorPlanner("posterior_unknown_schedule", planning_prior)
    action = planner.act(render_vector(record), "vector")
    diag = planner.diagnostics
    probs = np.asarray(diag["planning_probabilities"])
    values = expected_values(planning_prior, probs, record.horizon - record.visit, record.action_units, record.dose_unit)
    schedule, _ = allocation(values, record.action_units, record.remaining_budget_units)
    top = sorted(enumerate(diag["posterior"]), key=lambda kv: -kv[1])[:5]
    return {
        "posterior_top5_candidate_index_weight": [[int(i), round(float(w), 6)] for i, w in top],
        "posterior_entropy": round(float(diag["posterior_entropy"]), 6),
        "predicted_outcome_now_for_recommended_dose": round(float(diag["predictive_mean"]), 6),
        "recommended_normalized_dose_now": action["normalized_dose"],
        "recommended_remaining_schedule_units": [int(u) for u in schedule],
    }


def mpc_action(record, planning_prior):
    from rehab_benchmark.planning import FinitePriorPlanner

    planner = FinitePriorPlanner("posterior_unknown_schedule", planning_prior)
    return planner.act(render_vector(record), "vector"), planner.diagnostics


# ----------------------------------------------------------------------------- retrieval
class Retriever:
    """Training-only corpus of simulated trajectories; nearest cases by observable features."""

    def __init__(self, corpus_rows):
        self.rows = corpus_rows
        n = len(corpus_rows)
        self.task = np.array([r["task_code"] for r in corpus_rows])
        self.horizon = np.array([r["planned_visits"] for r in corpus_rows], dtype=float)
        self.budget_rate = np.array([r["initial_budget_units"] / (r["planned_visits"] * r["max_units"]) for r in corpus_rows])
        self.out_mean = np.zeros((n, 32))  # up to the 32-visit horizon condition
        self.dose_mean = np.zeros((n, 32))
        for i, r in enumerate(corpus_rows):
            o = np.asarray(r["observed_outcomes"], dtype=float)
            d = np.asarray(r["dose_schedule"], dtype=float)
            co, cd = np.cumsum(o) / np.arange(1, len(o) + 1), np.cumsum(d) / np.arange(1, len(d) + 1)
            self.out_mean[i, : len(o)], self.out_mean[i, len(o):] = co, co[-1]
            self.dose_mean[i, : len(d)], self.dose_mean[i, len(d):] = cd, cd[-1]
        self.source = np.array([r["source_key"] for r in corpus_rows])
        self.case_id = np.array([r["case_id"] for r in corpus_rows])
        self.by_task = {t: np.flatnonzero(self.task == t) for t in np.unique(self.task)}

    def query(self, record, task_known, k=4):
        rows = [row for row, p in zip(record.history, record.padding_mask) if p]
        cand = self.by_task.get(record.task_code) if task_known else None
        if cand is None or len(cand) == 0:
            cand = np.arange(len(self.rows))
        br = record.initial_budget_units / (record.horizon * max(record.action_units))
        dist = ((self.horizon[cand] - record.horizon) / 16.0) ** 2 + ((self.budget_rate[cand] - br) * 2) ** 2
        if rows:
            t = len(rows)
            q_out = float(np.mean([r[3] for r in rows]))
            q_dose = float(np.mean([r[2] for r in rows]))
            c_out = self.out_mean[cand, min(t, 32) - 1]
            c_dose = self.dose_mean[cand, min(t, 32) - 1]
            dist = dist + ((c_out - q_out) / 0.2) ** 2 + ((c_dose - q_dose) / 0.2) ** 2
        order = np.lexsort((self.case_id[cand], dist))
        chosen, seen = [], set()
        for j in order:
            i = cand[j]
            if self.source[i] in seen:
                continue
            seen.add(self.source[i])
            chosen.append(self.rows[i])
            if len(chosen) == k:
                break
        return chosen


def build_corpus(episodes, meta, seeds=(10000,)):
    """Behavior-policy rollouts on training-pool episodes only (training seeds)."""
    from rehab_benchmark.environment import DoseEnvironment, stream
    from rehab_benchmark.policies import Baseline

    rows = []
    policies = ("uniform_budget", "balanced_front", "front_loaded", "back_loaded", "random_feasible")
    for e, m in zip(episodes, meta):
        if m["pool"] != "train":
            continue
        for seed in seeds:
            for pid in policies:
                env = DoseEnvironment(e, seed)
                policy = Baseline(pid, stream(seed, e.key, f"corpus:{pid}"), 0.8)
                doses, outcomes = [], []
                while not env.terminated:
                    record = env.observe()
                    action = policy.act(render_vector(record), "vector")
                    _, _, _, info = env.step(json.dumps(action))
                    doses.append(info["executed_action"])
                    outcomes.append(info["outcome"])
                rows.append({
                    "case_id": json_hash([e.key, seed, pid])[:16],
                    "source_key": e.key,
                    "task_code": e.task_code,
                    "planned_visits": len(e.gaps),
                    "dose_unit": e.dose_unit,
                    "initial_budget_units": e.budget_units,
                    "max_units": max(e.action_units),
                    "behavior_policy": pid,
                    "dose_schedule": doses,
                    "observed_outcomes": outcomes,
                    "mean_outcome": float(np.mean(outcomes)),
                })
    return rows
