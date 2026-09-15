"""Stage C/D action-interface components (plan sections 6-7). No model or GPU imports.

Agents: `direct` and `m1_tool`. Views: `json` (owner vector observation) and `english` (owner Track-A
controlled note). Every first turn carries the same explicit feasible normalized-dose list derived only from
visible action_units, action_mask and dose_unit (a v2 normalization control; not the v1 interface).
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

from followup24.permissions import hash_unit, planning_prior, typed_seed
from rehab_benchmark.environment import DoseEnvironment, Record, parse_action
from rehab_benchmark.planning import FinitePriorPlanner, allocation, expected_values
from rehab_benchmark.policies import Baseline
from rehab_benchmark.representations import decode, render_language, render_vector

STUDY_SEED = 2026091301
SPLITS = ("known_patient_task", "new_patient", "new_task", "new_patient_new_task")
PROBE_VISITS = (0, 3, 7, 15)
AGENTS = ("direct", "m1_tool")
VIEWS = ("json", "english")
PROTOCOLS = ("p1_no_repair", "p2_generic_repair", "p3_feasible_list_repair", "p4_constrained")
PROMPT_DIR = Path(__file__).resolve().parent / "prompts"
V1_PROMPT_SHA256 = {"fullstudy_core_v1.txt": "96b8d532487d3372b6ff4dcd18aa3f4f567443affb3d0f4b5066e04c6fa285cf",
                    "fullstudy_m1_v1.txt": "a34bdb1c75d218c1e2f602649fb99ccb388a77d168b158e86c7d6120308c0f95"}
FEASIBLE_PREFIX = ("\n\nFeasible normalized doses for the current visit (derived from action_units, action_mask and "
                   "dose_unit above; choose exactly one): ")
TOOL_PREFIX = ("\n\nM1 planning tool output (computed only from the observation above and the shared prior; it "
               "ignores the value of information and is not guaranteed optimal):\n")


def dumps(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def prompts():
    out = {}
    for name, digest in V1_PROMPT_SHA256.items():
        text = (PROMPT_DIR / name).read_text()
        if sha256_text(text) != digest:
            raise ValueError(f"frozen v1 prompt changed: {name}")
        out[name] = text
    return out


# ------------------------------------------------------------------ selection and histories

def select(meta_rows, horizons, per_split, label, exclude_patients=frozenset()):
    """Result-blind: horizon-16 test-split episodes, round-robin over tasks in hash order, one per patient."""
    used, chosen = set(exclude_patients), []
    for split in SPLITS:
        rows = [m for m in meta_rows if m["eval_split"] == split and horizons[m["key"]] == 16]
        tasks = sorted({int(m["task_code"]) for m in rows}, key=lambda t: hash_unit(label, "task", split, t))
        queues = {t: sorted((m for m in rows if int(m["task_code"]) == t),
                            key=lambda m: hash_unit(label, "episode", m["key"])) for t in tasks}
        taken = 0
        while taken < per_split and any(queues.values()):
            for t in tasks:
                while queues[t] and queues[t][0]["patient_cluster"] in used:
                    queues[t].pop(0)
                if queues[t] and taken < per_split:
                    m = queues[t].pop(0)
                    used.add(m["patient_cluster"])
                    chosen.append({"key": m["key"], "split": split, "task_code": int(m["task_code"]),
                                   "patient_cluster": m["patient_cluster"]})
                    taken += 1
    return chosen


def env_seed(stage, key):
    return typed_seed(STUDY_SEED, stage, "env", key)


def uniform_records(episode, seed, visits=PROBE_VISITS):
    """Uniform-policy history; returns the pre-action records at the requested visits."""
    env = DoseEnvironment(episode, seed, "strict")
    import numpy as np

    policy = Baseline("uniform_budget", np.random.default_rng(0), 0.0)
    out = {}
    while not env.terminated:
        record = env.observe()
        if record.visit in visits:
            out[record.visit] = record
        env.step(policy.act(render_vector(record), "vector"))
    return [out[v] for v in visits]


def record_to_json(record: Record):
    return {k: (list(map(list, v)) if k == "history" else list(v) if isinstance(v, tuple) else v)
            for k, v in record.__dict__.items()}


def record_from_json(d):
    d = dict(d)
    d["history"] = tuple(tuple(r) for r in d["history"])
    for k in ("action_units", "action_mask", "padding_mask"):
        d[k] = tuple(d[k])
    return Record(**d)


# ------------------------------------------------------------------ requests

def feasible_doses(record):
    return [u * record.dose_unit for u, ok in zip(record.action_units, record.action_mask) if ok]


def uniform_dose(record):
    feasible = [u for u, ok in zip(record.action_units, record.action_mask) if ok]
    target = record.remaining_budget_units / (record.horizon - record.visit)
    return min(feasible, key=lambda u: (abs(u - target), u)) * record.dose_unit


def observation_text(record, view):
    if view == "json":
        return dumps(render_vector(record))
    if view == "english":
        return render_language(record)["text"]
    raise ValueError(view)


def decode_observation(text, view):
    if view == "json":
        return decode(json.loads(text), "vector")
    return decode({"schema_version": "language_observation_v1", "track": "A_information_parity",
                   "template_version": "lossless_visit_note_v1", "text": text}, "language_track_a")


def prior_block(context, initialization):
    payload = {"candidates": context["candidates"], "candidate_prior_weights": context["candidate_probabilities"],
               "future_gap_values_days": context["gap_values"], "future_gap_probabilities": context["gap_probabilities"],
               "initialization": initialization}
    return "Candidate prior (JSON):\n" + dumps(payload)


def system_prompt(agent, context, initialization="deterministic"):
    p = prompts()
    if agent == "direct":
        return p["fullstudy_core_v1.txt"]
    if agent == "m1_tool":
        return p["fullstudy_core_v1.txt"] + p["fullstudy_m1_v1.txt"] + prior_block(context, initialization)
    raise ValueError(agent)


def tool_output(record, context, initialization="deterministic"):
    """Identical for both views at the same record (computed from the canonical record, not a view)."""
    prior = planning_prior(context, initialization)
    planner = FinitePriorPlanner("posterior_unknown_schedule", prior)
    action = planner.act(render_vector(record), "vector")
    diag = planner.diagnostics
    import numpy as np

    values = expected_values(prior, np.asarray(diag["planning_probabilities"]), record.horizon - record.visit,
                             record.action_units, record.dose_unit)
    schedule, _ = allocation(values, record.action_units, record.remaining_budget_units)
    top = sorted(enumerate(diag["posterior"]), key=lambda kv: -kv[1])[:5]
    return {"posterior_top5_candidate_index_weight": [[int(i), round(float(w), 6)] for i, w in top],
            "posterior_entropy": round(float(diag["posterior_entropy"]), 6),
            "predicted_outcome_now_for_recommended_dose": round(float(diag["predictive_mean"]), 6),
            "recommended_normalized_dose_now": action["normalized_dose"],
            "recommended_remaining_schedule_units": [int(u) for u in schedule]}


def first_request(agent, view, record, context, tool=None, constrained=False, initialization="deterministic"):
    user = observation_text(record, view) + FEASIBLE_PREFIX + json.dumps(feasible_doses(record))
    if agent == "m1_tool":
        if tool is None:
            raise ValueError("tool agent requires tool output")
        user += TOOL_PREFIX + dumps(tool)
    elif tool is not None:
        raise ValueError("direct agent must not receive tool output")
    return {"messages": [{"role": "system", "content": system_prompt(agent, context, initialization)},
                         {"role": "user", "content": user}],
            "allowed_doses": feasible_doses(record) if constrained else None}


def repair_request(first, raw, reason, record, mode):
    if mode == "feasible_list":
        text = (f"Your previous reply could not be executed ({reason}). Reply with only "
                '{"normalized_dose": <number>} where the number is exactly one of the currently '
                f"feasible normalized doses: {json.dumps(feasible_doses(record))}.")
    elif mode == "generic":
        text = (f"Your previous reply could not be executed ({reason}). Reply with only "
                '{"normalized_dose": <number>} choosing a feasible dose for the current visit.')
    else:
        raise ValueError(mode)
    return {"messages": first["messages"] + [{"role": "assistant", "content": raw if raw is not None else ""},
                                             {"role": "user", "content": text}],
            "allowed_doses": None}


FORBIDDEN_LABELS = ("known_patient_task", "new_patient", "new_task", "atlas_", "patient_cluster", "episode_key",
                    "validation", "oracle")


def audit_request(request, record, view, agent, episode, context, tool=None, extra_forbidden=()):
    """Whole-request audit before dispatch: only the selected view, the feasible list, shared prior/tool."""
    msgs = request["messages"]
    if [m["role"] for m in msgs[:2]] != ["system", "user"]:
        raise ValueError("unexpected message roles")
    user = msgs[1]["content"]
    obs, _, rest = user.partition(FEASIBLE_PREFIX)
    if decode_observation(obs, view) != record:
        raise ValueError("observation does not decode to the canonical record")
    feasible_text, _, tool_text = rest.partition(TOOL_PREFIX)
    if json.loads(feasible_text) != feasible_doses(record):
        raise ValueError("feasible list mismatch")
    _audit_tool_system_secrets(msgs, tool_text, record, agent, episode, context, tool, extra_forbidden)
    return True


def first_request_without_list(agent, view, record, context, tool=None, initialization="deterministic"):
    """Exploratory arm: the v1 first turn (observation [+ identical tool block]) without the feasible list."""
    user = observation_text(record, view)
    if agent == "m1_tool":
        if tool is None:
            raise ValueError("tool agent requires tool output")
        user += TOOL_PREFIX + dumps(tool)
    elif tool is not None:
        raise ValueError("direct agent must not receive tool output")
    return {"messages": [{"role": "system", "content": system_prompt(agent, context, initialization)},
                         {"role": "user", "content": user}], "allowed_doses": None}


def audit_request_without_list(request, record, view, agent, episode, context, tool=None, extra_forbidden=()):
    msgs = request["messages"]
    if [m["role"] for m in msgs[:2]] != ["system", "user"] or request.get("allowed_doses") is not None:
        raise ValueError("unexpected message roles or constrained decoding in no-list arm")
    user = msgs[1]["content"]
    if FEASIBLE_PREFIX in user:
        raise ValueError("no-list arm must not contain the feasible list")
    obs, _, tool_text = user.partition(TOOL_PREFIX)
    if decode_observation(obs, view) != record:
        raise ValueError("observation does not decode to the canonical record")
    _audit_tool_system_secrets(msgs, tool_text, record, agent, episode, context, tool, extra_forbidden)
    return True


def _audit_tool_system_secrets(msgs, tool_text, record, agent, episode, context, tool, extra_forbidden):
    if agent == "m1_tool":
        if json.loads(tool_text) != tool:
            raise ValueError("tool output mismatch")
    elif tool_text:
        raise ValueError("direct request contains tool output")
    if msgs[0]["content"] != system_prompt(agent, context, episode.initialization):
        raise ValueError("system prompt mismatch")
    blob = dumps(msgs)
    p = episode.parameters
    secrets = [episode.key, episode.patient_cluster, *extra_forbidden, *context.get("candidate_keys", [])]
    secrets += [repr(v) for v in (p.b, p.D, p.kappa, p.tau) if len(repr(v)) >= 8]
    past = {repr(g) for g in episode.gaps[: record.visit + 1]}
    secrets += [repr(g) for g in episode.gaps[record.visit + 1:] if len(repr(g)) >= 8 and repr(g) not in past]
    for sec in secrets:
        if sec and sec in blob and not (agent == "m1_tool" and _in_prior(sec, context)):
            raise ValueError("request contains hidden or runner-only information")
    for label in FORBIDDEN_LABELS:
        if label in blob:
            raise ValueError(f"request contains runner-only label {label}")


def _in_prior(token, context):
    # A shared prior candidate may coincide numerically with nothing secret; the truth guard in
    # permissions.assert_no_truth already forbids current-episode/same-patient candidates.
    return token in dumps({"c": context["candidates"], "g": context["gap_values"]})


# ------------------------------------------------------------------ validation and taxonomy

def classify(record, raw):
    """Independent replica of the owner environment validation for a record (None = valid)."""
    if raw is None:
        return "empty"
    requested, reason = parse_action(raw)
    if reason is not None:
        return reason
    doses = [u * record.dose_unit for u in record.action_units]
    index = doses.index(requested) if requested in doses else None
    if index is None:
        m = [i for i, d in enumerate(doses) if abs(d - requested) <= 2 * max(math.ulp(d), math.ulp(requested))]
        index = m[0] if len(m) == 1 else None
    if index is None:
        return "off_grid"
    if not record.action_mask[index]:
        return "budget_or_future_minimum"
    return None


def executed_units(record, raw):
    requested, _ = parse_action(raw)
    doses = [u * record.dose_unit for u in record.action_units]
    for i, d in enumerate(doses):
        if d == requested or abs(d - requested) <= 2 * max(math.ulp(d), math.ulp(requested)):
            return record.action_units[i]
    raise ValueError("not on grid")


FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.S)


def taxonomy(record, reply):
    """Error label supported by the actual request and numeric output; None when valid."""
    if reply.get("error"):
        return "service_error:" + str(reply["error"])
    raw = reply.get("raw")
    if raw is None or not raw.strip():
        return "empty"
    reason = classify(record, raw)
    if reason is None:
        return None
    if reply.get("finish_reason") == "length":
        return "truncated:" + reason
    if reason == "invalid_json":
        fenced = FENCE.match(raw)
        if fenced and classify(record, fenced.group(1)) is None:
            return "format:code_fence_wrapped_valid_action"
        return "format:invalid_json"
    if reason in ("missing_action", "unexpected_fields", "invalid_dose", "invalid_confidence", "invalid_rationale"):
        return "format:" + reason
    requested, _ = parse_action(raw)
    if reason == "off_grid":
        if any(abs(requested - u) < 1e-12 for u in record.action_units):
            return "conversion:units_instead_of_normalized_dose"
        if any(abs(requested / 100 - u * record.dose_unit) < 1e-12 for u in record.action_units):
            return "conversion:percent_scale"
        return "off_grid:other_value"
    return "budget:grid_dose_infeasible_now"
