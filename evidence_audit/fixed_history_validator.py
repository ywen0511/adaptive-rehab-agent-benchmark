"""Offline fixed-history acceptance. Never generates responses or edits source evidence.

Reconstructs uniform histories, permitted requests and conditional repairs; uses the
separate convolution/DP implementation for regret. The versioned interface, defaults
and simulator are shared with production, not independently reimplemented physics.
Historical aggregate formulas are reproduced for reconciliation, not endorsed as
unbiased causal attribution or a new statistical estimand.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from evidence_audit.closed_loop_validator import oracle_tables, read_journal
from evidence_audit.harness_closed_validator import require
from evidence_audit.public_panel import _unique, read_json
from evidence_audit.strict_metrics import finite
from followup24 import interface as ix
from followup24.audit_evidence import load_atlas
from followup24.permissions import assert_no_truth, ordinary_context
from harness_attr.study import (
    DEFAULTS,
    FIXED_CONDITIONS,
    REPAIR_MODES,
    audit_first,
    build_first,
    committed,
    default_units,
    safe,
)
from rehab_benchmark.representations import canonical_hash

PROTOCOLS = ("no_repair", "generic_repair", "feasible_list_repair")
ROW_KEY = ("model_id", "condition", "protocol", "default", "record", "agent", "view")
SUMMARY_KEY = tuple(k for k in ROW_KEY if k != "record")


def digest(path):
    hasher = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def decode(body):
    return json.loads(body, object_pairs_hook=_unique)


def reply_of(call):
    require(call["state"] == "response_saved", "uncertain or unfinished dispatch")
    reply = decode(call["reply"])
    require(isinstance(reply, dict), "reply must be an object")
    for field in ("raw", "error", "finish_reason"):
        require(
            field in reply and (reply[field] is None or isinstance(reply[field], str)),
            f"invalid or missing reply field: {field}",
        )
    require(not reply.get("stop"), "backend stop/unknown usage requires review")
    for field in ("input_tokens", "output_tokens"):
        require(type(reply[field]) is int and reply[field] >= 0, "unknown/invalid token count")
    require(
        type(call["reserve"]) is int
        and call["reserve"] > 0
        and reply["input_tokens"] + reply["output_tokens"] <= call["reserve"],
        "usage exceeds saved reservation",
    )
    return committed(reply)


def compare_csv(path, expected, keys):
    """Complete typed joins. NA is allowed only for structurally undefined expectations."""
    with Path(path).open(newline="") as f:
        reader = csv.DictReader(f)
        require(
            reader.fieldnames is not None and len(set(reader.fieldnames)) == len(reader.fieldnames),
            "missing/duplicate CSV columns",
        )
        saved = list(reader)

    def key(row):
        return tuple(str(row[k]) for k in keys)

    indexed = {key(r): r for r in saved}
    require(
        expected and len(indexed) == len(saved) and set(indexed) == {key(r) for r in expected},
        "metric identity scope mismatch (missing, extra or duplicate rows)",
    )
    for row in expected:
        exported = indexed[key(row)]
        for field, value in row.items():
            require(field in exported, f"missing metric column: {field}")
            got = exported[field]
            if value is None:
                require(
                    got is not None and got.lower() in ("", "nan", "na"),
                    f"structurally undefined metric must remain NA: {field}",
                )
            elif field == "first_taxonomy_counts":
                require(decode(got) == decode(value), "taxonomy counts mismatch")
            elif isinstance(value, str):
                require(got == value, f"metric label mismatch: {field}")
            else:
                require(
                    abs(finite(got) - value) <= (0 if type(value) is int else 1e-9),
                    f"metric mismatch: {field}",
                )
    return len(expected)


def mean(values):
    return sum(values) / len(values) if values else None


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in SUMMARY_KEY)].append(row)
    result = []
    for key, group in sorted(groups.items()):
        n = len(group)
        valid = [r for r in group if r["first_valid"]]
        invalid = [r for r in group if not r["first_valid"]]
        v = len(valid) / n
        mas = mean([r["model_conditional_regret"] for r in valid])
        measured = mean([r["executed_conditional_regret"] for r in group])
        floor_bad = mean([r["default_conditional_regret"] for r in invalid])
        protocol = group[0]["protocol"]
        # Reconcile the historical export's NA convention; separately check the
        # additive identity even at v=0/1, without evaluating 0 * undefined.
        identity = (
            v * mas + (1 - v) * floor_bad if protocol == "no_repair" and valid and invalid else None
        )
        if protocol == "no_repair":
            total = sum(r["model_conditional_regret"] for r in valid)
            total += sum(r["default_conditional_regret"] for r in invalid)
            require(abs(total / n - measured) <= 1e-9, "mixture identity mismatch")
        result.append(
            dict(
                zip(SUMMARY_KEY, key),
                records=n,
                valid_rate=v,
                measured_regret=measured,
                model_attributable_regret=mas,
                harness_floor_regret=mean([r["default_conditional_regret"] for r in group]),
                mixture_identity_check=identity,
                mixture_identity_abs_error=abs(identity - measured)
                if identity is not None
                else None,
                repair_success_rate=sum(r["repair_valid"] for r in group) / max(1, len(invalid))
                if protocol != "no_repair"
                else None,
                executed_share_model=sum(r["executed_source"] == "model" for r in group) / n,
                executed_share_repair=sum(r["executed_source"] == "repair" for r in group) / n,
                executed_share_default=sum(r["executed_source"] == "default" for r in group) / n,
                first_equals_tool_rate=sum(r["first_equals_tool"] for r in group) / n,
                mean_reasoning_chars=mean([r["reasoning_chars"] for r in group]),
                tokens=sum(r["tokens"] for r in group),
                first_taxonomy_counts=json.dumps(
                    dict(Counter(r["first_taxonomy"] for r in group)), sort_keys=True
                ),
            )
        )
    return result


def ranking_recovery(summary):
    """Reproduce the historical tau-a-like statistic, with zero-valid models excluded explicitly.

    Enum decoding is a changed system, NOT verified counterfactual model quality.
    Exact floating-point ties follow historical code; no new tie threshold is chosen.
    """

    def cell(condition, default, field):
        return {
            r["model_id"]: r[field]
            for r in summary
            if r["condition"] == condition
            and r["protocol"] == "no_repair"
            and r["default"] == default
            and r["agent"] == "direct"
            and r["view"] == "json"
            and r[field] is not None
        }

    target = cell("list_enum", "uniform", "measured_regret")
    out = []
    for default in DEFAULTS:
        raw = cell("nolist_free", default, "measured_regret")
        attr = cell("nolist_free", default, "model_attributable_regret")
        names = sorted(set(target) & set(raw) & set(attr))
        if len(names) < 3:
            continue

        def tau(scores):
            products = [
                (target[a] - target[b]) * (scores[a] - scores[b])
                for a, b in itertools.combinations(names, 2)
            ]
            return sum((p > 0) - (p < 0) for p in products) / len(products)

        out.append(
            dict(
                default=default,
                models=len(names),
                kendall_tau_raw_measured=tau(raw),
                kendall_tau_model_attributable=tau(attr),
            )
        )
    return out or [{"note": "none"}]


def observed_default_reversals(summary):
    """Exploratory descriptive reversals, using actual losses, not common-floor assumptions.

    Exact signs reproduce ordering; the separate 1e-9 screen discloses numerical
    near-ties and is not a statistical/clinical effect threshold. Never treats
    pairs, defaults, protocols or views as independent patients.
    """
    groups = defaultdict(dict)
    for r in summary:
        k = (r["condition"], r["protocol"], r["agent"], r["view"])
        groups[k][(r["model_id"], r["default"])] = r["measured_regret"]
    results = []
    for key, cell in sorted(groups.items()):
        names = sorted({m for m, _ in cell})
        require(
            set(cell) == set(itertools.product(names, DEFAULTS)), "incomplete default contrast grid"
        )
        comparisons = reversals = beyond_roundoff = 0
        for a, b in itertools.combinations(names, 2):
            for d1, d2 in itertools.combinations(DEFAULTS, 2):
                delta1 = cell[(a, d1)] - cell[(b, d1)]
                delta2 = cell[(a, d2)] - cell[(b, d2)]
                comparisons += 1
                reverse = delta1 * delta2 < 0
                reversals += reverse
                beyond_roundoff += reverse and min(abs(delta1), abs(delta2)) > 1e-9
        results.append(
            dict(
                zip(("condition", "protocol", "agent", "view"), key),
                models=len(names),
                pair_default_comparisons=comparisons,
                exact_sign_reversals=reversals,
                reversals_exceeding_1e_9=beyond_roundoff,
            )
        )
    return results


def reconstruct(run, atlas, summary_path=None, ranking_path=None):
    """Return a receipt and reconstructed restricted rows, only after full validation."""
    run, atlas = Path(run), Path(atlas)
    release = read_json(run / "release.json")
    models = release.get("planned_models")
    require(
        isinstance(models, list)
        and models
        and all(isinstance(m, str) and m for m in models)
        and len(set(models)) == len(models),
        "unique frozen planned_models required",
    )
    require(
        len({safe(m) for m in models}) == len(models)
        and all(Path(safe(m)).name == safe(m) for m in models),
        "unsafe/colliding model names",
    )
    plan_path = run / "fixed_history_plan.restricted.json"
    plan = read_json(plan_path)
    require(
        digest(plan_path) == release["stages"]["fixed_history"]["request_plan_sha256"],
        "frozen fixed-history plan hash mismatch",
    )
    require(
        plan["stage"] == "fixed_history" and plan["conditions"] == list(FIXED_CONDITIONS),
        "fixed-history condition scope mismatch",
    )
    records = read_json(run / "records.restricted.json")
    require(
        isinstance(records, list)
        and records
        and [r["index"] for r in records] == list(range(len(records))),
        "record indices must be complete and ordered",
    )
    require(
        len({(r["key"], r["visit"]) for r in records}) == len(records), "duplicate probe identity"
    )
    require(
        all(type(r["index"]) is int and type(r["env_seed"]) is int for r in records),
        "integer record identities and seeds required",
    )
    expected_journals = {f"fixed_{safe(m)}.sqlite" for m in models}
    require(
        {p.name for p in (run / "journals").glob("fixed_*.sqlite")} == expected_journals,
        "fixed journal model scope mismatch",
    )
    expected_first = {
        f"f/{c}/{r['index']:02d}/{a}/{v}/first"
        for r in records
        for c in FIXED_CONDITIONS
        for a in ix.AGENTS
        for v in ix.VIEWS
    }
    expected_ids = expected_first | {
        i.rsplit("/", 1)[0] + "/repair_" + mode for i in expected_first for mode in REPAIR_MODES
    }
    require(
        set(plan["requests"]) == expected_first
        and len(plan["ids"]) == len(expected_ids)
        and set(plan["ids"]) == expected_ids,
        "fixed plan denominator mismatch",
    )
    episodes, frame = load_atlas(atlas)
    require(not frame["key"].duplicated().any(), "duplicate atlas metadata")
    meta = {r["key"]: r for r in frame.to_dict("records")}
    priors = read_json(run / "priors.restricted.json")
    prepared, tables = {}, {}
    for item in records:
        e = episodes[item["key"]]
        require(
            type(item["visit"]) is int and 0 <= item["visit"] < len(e.gaps), "invalid probe visit"
        )
        require(
            item["env_seed"] == ix.env_seed("stage_c", e.key),
            "fixed-history seed differs from versioned design",
        )
        require(
            item["patient_cluster"] == meta[e.key]["patient_cluster"]
            and item["split"] == meta[e.key]["eval_split"]
            and item["task_code"] == e.task_code,
            "probe metadata mismatch",
        )
        rec = ix.uniform_records(e, item["env_seed"], visits=(item["visit"],))[0]
        require(
            canonical_hash(rec) == canonical_hash(ix.record_from_json(item["record"])),
            "fixed history does not exactly replay; do not relax state hashes",
        )
        ctx = ordinary_context(meta[e.key], priors)
        assert_no_truth(ctx, e, meta)
        excluded = {r["patient_cluster"] for r in records}
        require(
            all(meta[k]["patient_cluster"] not in excluded for k in ctx["candidate_keys"]),
            "prior contains another evaluated fixed-history patient",
        )
        require(item["prior_label"] == ctx["label"], "prior label mismatch")
        tool = ix.tool_output(rec, ctx, e.initialization)
        require(tool == item["tool"], "tool recommendation mismatch")
        prepared[item["index"]] = (e, rec, ctx, tool)
        if e.key not in tables:
            tables[e.key] = oracle_tables(e)
    rows, model_counts, inputs = [], {}, {}
    for name in (
        "release.json",
        "fixed_history_plan.restricted.json",
        "records.restricted.json",
        "priors.restricted.json",
    ):
        inputs[name] = digest(run / name)
    for model in models:
        path = run / "journals" / f"fixed_{safe(model)}.sqlite"
        calls = read_journal(path)
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as con:
            metadata = list(con.execute("SELECT body FROM metadata"))
        require(len(metadata) == 1, "journal metadata incomplete")
        md = decode(metadata[0][0])
        require(
            md["plan_sha256"] == digest(plan_path) and md["plan_ids"] == plan["ids"],
            "journal frozen plan mismatch",
        )
        ident = md["identity"]
        require(
            ident["stage"] == "fixed_history"
            and ident["model_id"] == model
            and ident["revision"] == release["models"][model]["revision"]
            and ident["manifest_sha256"] == release["models"][model]["manifest_sha256"],
            "journal model identity mismatch",
        )
        require(
            expected_first <= set(calls) <= expected_ids,
            "missing or unexpected fixed first attempts",
        )
        expected_actual = set(expected_first)
        valid_count = repair_count = repair_success = 0
        for item in records:
            e, rec, ctx, tool = prepared[item["index"]]
            A, V = tables[e.key]

            def loss(units):
                require(
                    units in [u for u, ok in zip(rec.action_units, rec.action_mask) if ok],
                    "infeasible scored action",
                )
                t, b = rec.visit, rec.remaining_budget_units
                value = finite(
                    (V[t, b] - A[t, e.action_units.index(units)] - V[t + 1, b - units])
                    / rec.horizon
                )
                require(value >= -1e-9, "negative oracle loss exceeds numerical tolerance")
                return value

            defaults = {d: default_units(d, rec, e, 0) for d in DEFAULTS}
            for condition, agent, view in itertools.product(FIXED_CONDITIONS, ix.AGENTS, ix.VIEWS):
                rid = f"f/{condition}/{item['index']:02d}/{agent}/{view}/first"
                req = build_first(
                    condition,
                    agent,
                    view,
                    rec,
                    ctx,
                    tool if agent == "m1_tool" else None,
                    e.initialization,
                )
                audit_first(
                    condition, req, rec, view, agent, e, ctx, tool if agent == "m1_tool" else None
                )
                require(
                    plan["requests"][rid] == req and decode(calls[rid]["request"]) == req,
                    "first request differs from permitted reconstruction",
                )
                first = reply_of(calls[rid])
                tax = ix.taxonomy(rec, first)
                valid = tax is None
                units = ix.executed_units(rec, first["raw"]) if valid else None
                valid_count += valid
                repairs = {}
                # Production does not repair enum-constrained failures. Their
                # repair-protocol counterfactuals retain fallback, never invent calls.
                if not valid and "enum" not in condition:
                    reason = first["error"] or ix.classify(rec, first["raw"])
                    for mode in REPAIR_MODES:
                        repair_id = rid.rsplit("/", 1)[0] + "/repair_" + mode
                        expected_actual.add(repair_id)
                        require(repair_id in calls, "required conditional repair absent")
                        want = ix.repair_request(req, first["raw"], reason, rec, mode)
                        require(
                            decode(calls[repair_id]["request"]) == want,
                            "conditional repair request mismatch",
                        )
                        rep = reply_of(calls[repair_id])
                        ok = ix.taxonomy(rec, rep) is None
                        repairs[mode] = (
                            ok,
                            ix.executed_units(rec, rep["raw"]) if ok else None,
                            rep["input_tokens"] + rep["output_tokens"],
                        )
                        repair_count += 1
                        repair_success += ok
                for protocol, default in itertools.product(PROTOCOLS, DEFAULTS):
                    rep = repairs.get(
                        {"generic_repair": "generic", "feasible_list_repair": "feasible_list"}.get(
                            protocol
                        )
                    )
                    repaired = bool(rep and rep[0])
                    source = "model" if valid else "repair" if repaired else "default"
                    ex = units if valid else rep[1] if repaired else defaults[default]
                    tool_units = int(round(tool["recommended_normalized_dose_now"] / rec.dose_unit))
                    rows.append(
                        dict(
                            model_id=model,
                            condition=condition,
                            protocol=protocol,
                            default=default,
                            record=item["index"],
                            patient_cluster=item["patient_cluster"],
                            split=item["split"],
                            visit=item["visit"],
                            agent=agent,
                            view=view,
                            first_valid=int(valid),
                            first_taxonomy=tax or "valid",
                            model_conditional_regret=loss(units) if valid else None,
                            default_conditional_regret=loss(defaults[default]),
                            repair_valid=int(repaired),
                            repair_conditional_regret=loss(rep[1]) if repaired else None,
                            executed_source=source,
                            executed_conditional_regret=loss(ex),
                            first_equals_tool=int(valid and units == tool_units),
                            reasoning_chars=first["reasoning_chars"],
                            tokens=first["input_tokens"]
                            + first["output_tokens"]
                            + (rep[2] if rep else 0),
                        )
                    )
        require(set(calls) == expected_actual, "unexpected/unneeded conditional repair or dispatch")
        model_counts[model] = dict(
            first_attempts=len(expected_first),
            first_valid=valid_count,
            conditional_repairs=repair_count,
            repairs_valid=repair_success,
            journal_rows=len(calls),
            unscheduled_or_uncertain=0,
        )
        inputs[path.relative_to(run).as_posix()] = digest(path)
    metric_path = run / "fixed_records.restricted.csv"
    count = compare_csv(metric_path, rows, ROW_KEY)
    inputs[metric_path.name] = digest(metric_path)
    summary = summarize(rows)
    checks = {"fixed_history_summary": "not_requested", "ranking_recovery": "not_requested"}
    if summary_path is not None:
        checks["fixed_history_summary"] = dict(
            rows=compare_csv(summary_path, summary, SUMMARY_KEY), sha256=digest(summary_path)
        )
    if ranking_path is not None:
        rankings = ranking_recovery(summary)
        checks["ranking_recovery"] = dict(
            rows=compare_csv(
                ranking_path, rankings, ("default",) if "default" in rankings[0] else ("note",)
            ),
            sha256=digest(ranking_path),
        )
    receipt = dict(
        verdict="pass",
        schema="fixed_history_acceptance_v1",
        models=model_counts,
        fixed_records=len(records),
        exported_metric_rows=count,
        summary_groups=len(summary),
        input_sha256=inputs,
        aggregate_checks=checks,
        exploratory_observed_default_reversals=observed_default_reversals(summary),
        limitations=[
            "Exact replay is environment-bound until producer-environment acceptance is delivered.",
            "Byte hashes do not authenticate the original selection or atlas without a trusted prior anchor.",
            "Historical ranking recovery is descriptive; enum decoding changes the evaluated system.",
            "Does not validate rank_inversion, closed-loop rank tables, parser sensitivity or the full paper.",
            "Shared simulator/interface/defaults; independent scoring DP, not fully independent implementation.",
        ],
    )
    return receipt, rows


def validate(run, atlas, summary_path=None, ranking_path=None):
    return reconstruct(run, atlas, summary_path, ranking_path)[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--atlas-run", required=True, type=Path)
    ap.add_argument("--summary", type=Path)
    ap.add_argument("--ranking-recovery", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    # Reserve an independent output before reading evidence. Never overwrite.
    require(
        not a.out.resolve().is_relative_to(a.run_dir.resolve())
        and not a.out.resolve().is_relative_to(a.atlas_run.resolve()),
        "output must be outside source evidence",
    )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x") as f:
        try:
            result = validate(a.run_dir, a.atlas_run, a.summary, a.ranking_recovery)
        except (
            ValueError,
            KeyError,
            TypeError,
            OSError,
            RuntimeError,
            sqlite3.Error,
            IndexError,
        ) as exc:
            result = dict(verdict="fail", error_type=type(exc).__name__, error=str(exc))
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["verdict"])
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
