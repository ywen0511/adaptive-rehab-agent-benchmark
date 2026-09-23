"""Offline main-study acceptance, separate from two-model followup Stage D.

Reuses the versioned parser/default/request contract, independently computes oracle
action gaps, and compares complete exported episode metrics. No generation occurs.
Real nine-model validation remains blocked until its original private inputs arrive.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from evidence_audit.closed_loop_validator import oracle_tables, read_journal, read_steps
from evidence_audit.public_panel import read_json
from evidence_audit.strict_metrics import finite
from followup24 import interface as ix
from followup24.audit_evidence import load_atlas
from followup24.permissions import assert_no_truth, ordinary_context
from harness_attr.study import (
    CLOSED_CONDITIONS,
    audit_first,
    build_first,
    committed,
    default_units,
    safe,
)
from rehab_benchmark.environment import DoseEnvironment
from rehab_benchmark.representations import canonical_hash


def require(condition, message):
    if not condition:
        raise ValueError(message)


def replay_condition(run, model, condition, items, episodes, meta, priors):
    rows = read_steps(run / "steps" / f"{condition}_{safe(model)}.jsonl")
    journal = read_journal(run / "journals" / f"closed_{condition}_{safe(model)}.sqlite")
    expected = {
        f"c/{condition}/{it['index']:02d}/{agent}/{view}/{t:02d}"
        for it in items
        for agent in ix.AGENTS
        for view in ix.VIEWS
        for t in range(len(episodes[it["key"]].gaps))
    }
    require(
        len(rows) == len(expected) and {r["id"] for r in rows} == expected,
        "incomplete or duplicate main-study step identities",
    )
    require(
        set(journal) == expected and all(r["state"] == "response_saved" for r in journal.values()),
        "incomplete, extra or uncertain main-study journal entries",
    )
    by_id, output = {r["id"]: r for r in rows}, []
    for it in items:
        e = episodes[it["key"]]
        context = ordinary_context(meta[e.key], priors)
        assert_no_truth(context, e, meta)
        A, V = oracle_tables(e)
        T = len(e.gaps)
        for agent in ix.AGENTS:
            for view in ix.VIEWS:
                env = DoseEnvironment(e, it["env_seed"], "strict")
                total = model_loss = fallback_loss = 0.0
                model_steps = tool_copies = input_tokens = output_tokens = reasoning = 0
                for t in range(T):
                    rid = f"c/{condition}/{it['index']:02d}/{agent}/{view}/{t:02d}"
                    row, call = by_id[rid], journal[rid]
                    rec = env.observe()
                    require(
                        all(
                            row[k] == v
                            for k, v in dict(
                                condition=condition,
                                episode_index=it["index"],
                                agent=agent,
                                view=view,
                                step=t,
                                record_sha256=canonical_hash(rec),
                            ).items()
                        ),
                        "state or component identity mismatch",
                    )
                    tool = (
                        ix.tool_output(rec, context, e.initialization)
                        if agent == "m1_tool"
                        else None
                    )
                    req = build_first(condition, agent, view, rec, context, tool, e.initialization)
                    audit_first(condition, req, rec, view, agent, e, context, tool)
                    require(
                        json.loads(call["request"]) == req,
                        "saved request differs from reconstructed permitted request",
                    )
                    reply = committed(json.loads(call["reply"]))
                    for field in (
                        "raw",
                        "error",
                        "reasoning_chars",
                        "input_tokens",
                        "output_tokens",
                    ):
                        require(row[field] == reply[field], f"journal mismatch: {field}")
                    for field in (
                        "executed_units",
                        "budget_before",
                        "budget_after",
                        "input_tokens",
                        "output_tokens",
                    ):
                        require(
                            type(row[field]) is int and row[field] >= 0, f"invalid integer: {field}"
                        )
                    tax = ix.taxonomy(rec, reply)
                    default = default_units(condition.rsplit("_", 1)[1], rec, e, it["env_seed"])
                    units = ix.executed_units(rec, reply["raw"]) if tax is None else default
                    source = "model" if tax is None else "default_" + condition.rsplit("_", 1)[1]
                    recommendation = tool["recommended_normalized_dose_now"] if tool else None
                    require(
                        row["taxonomy"] == (tax or "valid")
                        and row["executed_source"] == source
                        and row["executed_units"] == units
                        and row["default_units"] == default
                        and row["tool_recommended_dose"] == recommendation,
                        "action/default/tool mismatch",
                    )
                    b = rec.remaining_budget_units
                    gap = float(
                        (V[t, b] - A[t, e.action_units.index(units)] - V[t + 1, b - units]) / T
                    )
                    total += gap
                    if tax is None:
                        model_loss += gap
                        model_steps += 1
                    else:
                        fallback_loss += gap
                    _, _, _, info = env.step({"normalized_dose": units * rec.dose_unit})
                    require(
                        info["valid_action"]
                        and row["budget_before"] == b
                        and row["budget_after"] == info["budget_after"]
                        and abs(finite(row["outcome"]) - info["outcome"]) <= 1e-9,
                        "outcome or budget mismatch",
                    )
                    tool_copies += (
                        recommendation is not None
                        and abs(units * rec.dose_unit - recommendation) < 1e-9
                    )
                    input_tokens += reply["input_tokens"]
                    output_tokens += reply["output_tokens"]
                    reasoning += reply["reasoning_chars"]
                output.append(
                    dict(
                        model_id=model,
                        condition=condition,
                        episode_index=it["index"],
                        agent=agent,
                        view=view,
                        patient_cluster=it["patient_cluster"],
                        split=it["split"],
                        measured_regret=total,
                        regret_from_model_steps=model_loss,
                        regret_from_default_steps=fallback_loss,
                        model_steps=model_steps,
                        steps=T,
                        valid_rate=model_steps / T,
                        mean_loss_per_model_step=model_loss / model_steps if model_steps else None,
                        tool_copy_steps=tool_copies,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        mean_reasoning_chars=reasoning / T,
                    )
                )
    return output


def reconstruct(run, atlas):
    """Return a receipt and restricted reconstructed rows after complete replay."""
    run = Path(run)
    release = read_json(run / "release.json")
    models = release.get("planned_models")
    require(
        isinstance(models, list) and bool(models) and len(set(models)) == len(models),
        "unique frozen planned_models required; do not infer coverage from present files",
    )
    plan_path = run / "closed_loop_plan.restricted.json"
    plan = read_json(plan_path)
    require(
        hashlib.sha256(plan_path.read_bytes()).hexdigest()
        == release["stages"]["closed_loop"]["request_plan_sha256"],
        "frozen request plan hash mismatch",
    )
    require(plan["conditions"] == list(CLOSED_CONDITIONS), "main-study condition scope differs")
    items = read_json(run / "episodes.restricted.json")
    require(
        bool(items) and len({it["index"] for it in items}) == len(items), "invalid episode panel"
    )
    episodes, frame = load_atlas(atlas)
    require(not frame["key"].duplicated().any(), "duplicate atlas metadata")
    meta = {m["key"]: m for m in frame.to_dict("records")}
    priors = read_json(run / "priors.restricted.json")
    ids = [
        f"c/{c}/{it['index']:02d}/{agent}/{view}/{t:02d}"
        for c in CLOSED_CONDITIONS
        for it in items
        for agent in ix.AGENTS
        for view in ix.VIEWS
        for t in range(len(episodes[it["key"]].gaps))
    ]
    require(
        len(set(plan["ids"])) == len(plan["ids"]) and set(ids) == set(plan["ids"]),
        "plan identity scope mismatch",
    )
    results = [
        r
        for model in models
        for c in CLOSED_CONDITIONS
        for r in replay_condition(run, model, c, items, episodes, meta, priors)
    ]

    def key(r):
        return r["model_id"], r["condition"], int(r["episode_index"]), r["agent"], r["view"]

    with (run / "closed_episodes.restricted.csv").open(newline="") as f:
        saved = list(csv.DictReader(f))
    indexed = {key(r): r for r in saved}
    require(
        len(indexed) == len(saved) and set(indexed) == {key(r) for r in results},
        "metric identity scope mismatch",
    )
    counts = {"model_steps", "steps", "tool_copy_steps", "input_tokens", "output_tokens"}
    for row in results:
        exported = indexed[key(row)]
        for field, value in row.items():
            if field in {"model_id", "condition", "agent", "view", "episode_index"}:
                continue
            if field in {"patient_cluster", "split"}:
                require(exported[field] == value, f"metric label mismatch: {field}")
            elif value is None:
                # Only the structurally undefined zero-valid-step mean may be NA.
                require(
                    row["model_steps"] == 0 and exported[field].lower() in {"", "nan", "na"},
                    "zero-coverage mean must be explicitly undefined",
                )
            else:
                got = finite(exported[field])
                require(
                    abs(got - value) <= (0 if field in counts else 1e-9),
                    f"metric mismatch: {field}",
                )
    receipt = dict(
        verdict="pass",
        models=models,
        conditions=list(CLOSED_CONDITIONS),
        episode_metric_rows=len(results),
        scope="main-study raw requests, actions, trajectories and episode metrics",
        limitation="Not a new model run, fixed-history audit, aggregate table/rank verification or original atlas authentication.",
    )
    return receipt, results


def validate(run, atlas):
    return reconstruct(run, atlas)[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--atlas-run", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    try:
        result = validate(a.run_dir, a.atlas_run)
    except (ValueError, KeyError, OSError, TypeError, RuntimeError) as exc:
        result = dict(verdict="fail", error=str(exc))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + "\n")
    print(result["verdict"])
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
