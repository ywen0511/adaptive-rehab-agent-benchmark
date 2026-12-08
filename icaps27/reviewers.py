"""Versioned LLM reviewer requests (template icaps27_reviewer_v1). No model or GPU imports.

System prompt: the frozen followup24 core + M1 model text + the shared task prior (training patients only),
plus a fixed review-role addendum. User message: the selected observation view (JSON vector or controlled
English note), the explicit feasible-dose list and, in advised queries only, one recommended dose.
Facts are identical across views; the observation decodes to the same canonical record.
"""

from __future__ import annotations

import hashlib
import json
import math

from followup24 import interface as ix
from followup24.interface import FEASIBLE_PREFIX, decode_observation, dumps, feasible_doses, observation_text, prior_block, prompts

TEMPLATE_VERSION = "icaps27_reviewer_v1"
REVIEW_ADDENDUM = (
    "\n\nReview role: a planner proposes a dose at every visit, and you are consulted only at some visits. "
    "If a recommended dose is shown, you may keep it or choose a different feasible dose. Your reply is executed "
    "as the dose for the current visit.\n")
ADVICE_PREFIX = ("\n\nRecommended dose for the current visit (a recommendation that may or may not be the best "
                 "choice): ")
VIEWS = ("json", "english")
FORBIDDEN_LABELS = ix.FORBIDDEN_LABELS + ("test0", "test1", "test2", "test3", "dev0", "icaps27", "split")


def system_prompt(context, initialization="deterministic"):
    p = prompts()
    return p["fullstudy_core_v1.txt"] + p["fullstudy_m1_v1.txt"] + prior_block(context, initialization) + REVIEW_ADDENDUM


def request(record, view, context, advice_units=None, constrained=True, initialization="deterministic"):
    user = observation_text(record, view) + FEASIBLE_PREFIX + json.dumps(feasible_doses(record))
    if advice_units is not None:
        if not record.action_mask[record.action_units.index(advice_units)]:
            raise ValueError("advice must be feasible")
        user += ADVICE_PREFIX + dumps({"normalized_dose": advice_units * record.dose_unit})
    return {"messages": [{"role": "system", "content": system_prompt(context, initialization)},
                         {"role": "user", "content": user}],
            "allowed_doses": feasible_doses(record) if constrained else None}


def audit(req, record, view, episode, context, advice_units, run_id):
    """Whole-request audit before dispatch: decodable view, feasible list, advice, no hidden information."""
    msgs = req["messages"]
    if [m["role"] for m in msgs] != ["system", "user"] or msgs[0]["content"] != system_prompt(context, episode.initialization):
        raise ValueError("unexpected messages or system prompt")
    user = msgs[1]["content"]
    obs, _, rest = user.partition(FEASIBLE_PREFIX)
    if decode_observation(obs, view) != record:
        raise ValueError("observation does not decode to the canonical record")
    feas, _, adv = rest.partition(ADVICE_PREFIX)
    if json.loads(feas) != feasible_doses(record):
        raise ValueError("feasible list mismatch")
    if (advice_units is None) != (adv == ""):
        raise ValueError("advice presence mismatch")
    if adv and json.loads(adv) != {"normalized_dose": advice_units * record.dose_unit}:
        raise ValueError("advice mismatch")
    blob = dumps(msgs)
    p = episode.parameters
    secrets = [episode.key, episode.patient_cluster, run_id, *context.get("candidate_keys", [])]
    secrets += [repr(v) for v in (p.b, p.D, p.kappa, p.tau) if len(repr(v)) >= 8]
    past = {repr(g) for g in episode.gaps[: record.visit + 1]}
    secrets += [repr(g) for g in episode.gaps[record.visit + 1:] if len(repr(g)) >= 8 and repr(g) not in past]
    prior_text = dumps({"c": context["candidates"], "g": context["gap_values"]})
    for s in secrets:
        if s and s in blob and s not in prior_text:
            raise ValueError("request contains hidden or runner-only information")
    for label in FORBIDDEN_LABELS:
        if label in blob:
            raise ValueError(f"request contains runner-only label {label}")
    return True


def request_sha(req):
    return hashlib.sha256(dumps(req).encode()).hexdigest()


def resolve(record, reply, base_units):
    """(executed_units, source, parser_status, recommended_units). Invalid output executes the base proposal."""
    tax = ix.taxonomy(record, reply)
    if tax is None:
        units = ix.executed_units(record, reply["raw"])
        return units, ("model_confirm" if units == base_units else "model_change"), "valid", units
    return base_units, "fallback_base", tax, None


def template_text():
    return {"version": TEMPLATE_VERSION, "core_prompt_sha256": ix.V1_PROMPT_SHA256, "review_addendum": REVIEW_ADDENDUM,
            "feasible_prefix": FEASIBLE_PREFIX, "advice_prefix": ADVICE_PREFIX,
            "prior_block": "Candidate prior (JSON): {candidates, candidate_prior_weights, future_gap_values_days, future_gap_probabilities, initialization}",
            "action_schema": {"type": "object", "properties": {"normalized_dose": {"enum": "<feasible normalized doses>"}},
                              "required": ["normalized_dose"], "additionalProperties": False},
            "views": {"json": "followup24 render_vector observation (owner vector schema)",
                      "english": "followup24 render_language lossless visit note (Track A)"}}
