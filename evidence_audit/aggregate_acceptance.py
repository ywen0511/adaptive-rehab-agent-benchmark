"""Offline aggregate reconciliation, never inference or source-evidence regeneration.

Inputs first pass raw-history/trajectory acceptance. Historical estimators are
reproduced independently of harness_attr.score; that is not a statistical endorsement.
Simulator, interface parser, default rules and finite-prior planner are shared contracts.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

import numpy as np

from evidence_audit import fixed_history_validator as fixed
from evidence_audit import harness_closed_validator as closed
from evidence_audit.closed_loop_validator import oracle_tables, read_journal
from evidence_audit.public_panel import read_json
from followup24 import interface as ix
from followup24.audit_evidence import load_atlas
from followup24.permissions import assert_no_truth, ordinary_context, planning_prior, typed_seed
from harness_attr.study import DEFAULTS, FIXED_CONDITIONS, default_units, safe
from rehab_benchmark.environment import DoseEnvironment
from rehab_benchmark.planning import FinitePriorPlanner
from rehab_benchmark.representations import canonical_hash, render_vector

require = closed.require
CELL = ("model_id", "condition", "agent", "view")
POLICIES = (*DEFAULTS, "m1_mpc_corrected_prior", "privileged_oracle")


def groups(rows, fields):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row[k] for k in fields)].append(row)
    return sorted(result.items())


def tau(a, b):
    """Historical tau-a-like convention: ties contribute zero, not tau-b correction."""
    pairs = list(itertools.combinations(sorted(a.keys() & b.keys()), 2))
    if not pairs:
        return None
    signs = [np.sign((a[x] - a[y]) * (b[x] - b[y])) for x, y in pairs]
    return float(sum(signs) / len(pairs))


def bootstrap(rows, label):
    # Same historical cluster-resampling estimand/seed, separate implementation.
    # A patient sampled twice contributes ALL its episodes twice; not mean of means.
    by_patient = groups(rows, ("patient_cluster",))
    values = np.array([r["measured_regret"] for r in rows], dtype=float)
    sums = np.array([sum(r["measured_regret"] for r in g) for _, g in by_patient])
    sizes = np.array([len(g) for _, g in by_patient], dtype=float)
    rng = np.random.default_rng(typed_seed("bootstrap", label))
    indices = rng.integers(0, len(by_patient), size=(2000, len(by_patient)))
    resampled = sums[indices].sum(axis=1) / sizes[indices].sum(axis=1)
    lo, hi = np.quantile(resampled, [0.025, 0.975])
    return float(values.mean()), float(lo), float(hi), len(by_patient), len(rows)


def closed_tables(rows):
    summary, measured, attributable = [], {}, {}
    for key, g in groups(rows, CELL):
        model, condition, agent, view = key
        avg, lo, hi, patients, count = bootstrap(g, "/".join(key))
        means = [r["mean_loss_per_model_step"] for r in g if r["model_steps"]]
        attr = fixed.mean(means)
        summary.append(
            dict(
                zip(CELL, key),
                episodes=count,
                patients=patients,
                measured_regret=avg,
                ci95_lo=lo,
                ci95_hi=hi,
                valid_rate=fixed.mean([r["valid_rate"] for r in g]),
                regret_from_model_steps=fixed.mean([r["regret_from_model_steps"] for r in g]),
                regret_from_default_steps=fixed.mean([r["regret_from_default_steps"] for r in g]),
                mean_loss_per_model_step=attr,
                tool_copy_rate=fixed.mean([r["tool_copy_steps"] / r["steps"] for r in g]),
                input_tokens=sum(r["input_tokens"] for r in g),
                output_tokens=sum(r["output_tokens"] for r in g),
                mean_reasoning_chars=fixed.mean([r["mean_reasoning_chars"] for r in g]),
            )
        )
        cell = condition, agent, view
        measured.setdefault(cell, {})[model] = avg
        attributable.setdefault(cell, {})
        if attr is not None:
            attributable[cell][model] = attr
    stability, flips, coverage = [], [], []
    for a, b in itertools.combinations(sorted(measured), 2):
        if a[1:] != b[1:]:
            continue
        stability.append(
            dict(
                agent=a[1],
                view=a[2],
                condition_a=a[0],
                condition_b=b[0],
                kendall_tau_measured_regret=tau(measured[a], measured[b]),
                kendall_tau_model_attributable=tau(attributable[a], attributable[b]),
                models=len(measured[a].keys() & measured[b].keys()),
            )
        )
        coverage.append(
            dict(
                agent=a[1],
                view=a[2],
                condition_a=a[0],
                condition_b=b[0],
                measured_models=sorted(measured[a].keys() & measured[b].keys()),
                conditional_models=sorted(attributable[a].keys() & attributable[b].keys()),
            )
        )
    for cell, scores in sorted(measured.items()):
        attr = attributable[cell]
        for a, b in itertools.combinations(sorted(attr), 2):
            if (scores[a] - scores[b]) * (attr[a] - attr[b]) < 0:
                flips.append(
                    dict(
                        condition=cell[0],
                        agent=cell[1],
                        view=cell[2],
                        model_a=a,
                        model_b=b,
                        measured_a=scores[a],
                        measured_b=scores[b],
                        model_quality_a=attr[a],
                        model_quality_b=attr[b],
                    )
                )
        stability.append(
            dict(
                agent=cell[1],
                view=cell[2],
                condition_a=cell[0],
                condition_b="model_quality",
                kendall_tau_measured_regret=tau(scores, attr),
                kendall_tau_model_attributable=None,
                models=len(attr),
            )
        )
    return summary, stability, flips or [{"note": "none"}], coverage


def parser_tables(run, atlas):
    """Requires fixed.reconstruct to succeed first; same saved responses, no repair."""
    episodes, _ = load_atlas(atlas)
    records = read_json(run / "records.restricted.json")
    models = read_json(run / "release.json")["planned_models"]
    acc = defaultdict(list)
    oracles = {rec["key"]: oracle_tables(episodes[rec["key"]]) for rec in records}
    for model in models:
        calls = read_journal(run / "journals" / f"fixed_{safe(model)}.sqlite")
        for item in records:
            e = episodes[item["key"]]
            rec = ix.record_from_json(item["record"])
            A, V = oracles[e.key]

            def loss(units):
                t, b = rec.visit, rec.remaining_budget_units
                return float(
                    (V[t, b] - A[t, e.action_units.index(units)] - V[t + 1, b - units])
                    / rec.horizon
                )

            fallback = loss(default_units("uniform", rec, e, 0))
            for condition, agent, view in itertools.product(FIXED_CONDITIONS, ix.AGENTS, ix.VIEWS):
                rid = f"f/{condition}/{item['index']:02d}/{agent}/{view}/first"
                reply = fixed.reply_of(calls[rid])
                for parser in ("strict", "fence_tolerant"):
                    candidate = dict(reply)
                    if parser == "fence_tolerant":
                        raw = (candidate["raw"] or "").strip()
                        if raw.startswith("```"):
                            raw = raw.partition("\n")[2]
                            if "```" in raw:
                                raw = raw.rsplit("```", 1)[0]
                        candidate["raw"] = raw.strip()
                    valid = ix.taxonomy(rec, candidate) is None
                    value = loss(ix.executed_units(rec, candidate["raw"])) if valid else fallback
                    acc[(model, condition, agent, view, parser)].append((valid, value))
    rows, shifts = [], []
    for key, g in sorted(acc.items()):
        rows.append(
            dict(
                zip((*CELL, "parser"), key),
                records=len(g),
                valid_rate=sum(v for v, _ in g) / len(g),
                measured_regret=fixed.mean([x for _, x in g]),
                model_attributable_regret=fixed.mean([x for v, x in g if v]),
                harness_floor_regret=fixed.mean([x for v, x in g if not v]),
            )
        )
    for key, g in groups(rows, CELL):
        d = {r["parser"]: r for r in g}
        a, b = d["strict"], d["fence_tolerant"]
        shifts.append(
            dict(
                zip(CELL, key),
                valid_rate_strict=a["valid_rate"],
                valid_rate_tolerant=b["valid_rate"],
                measured_strict=a["measured_regret"],
                measured_tolerant=b["measured_regret"],
                valid_rate_delta=b["valid_rate"] - a["valid_rate"],
                measured_delta=b["measured_regret"] - a["measured_regret"],
            )
        )
    return rows, shifts


def fixed_tables(summary):
    invariance, inversions = [], []
    fields = ("model_id", "condition", "protocol", "agent", "view")
    for key, g in groups(summary, fields):
        require(
            {r["default"] for r in g} == set(DEFAULTS) and len(g) == len(DEFAULTS),
            "incomplete defaults",
        )
        mas = [
            r["model_attributable_regret"] for r in g if r["model_attributable_regret"] is not None
        ]
        meas = [r["measured_regret"] for r in g]
        invariance.append(
            dict(
                zip(fields, key),
                defaults=len(g),
                model_attributable_spread=max(mas) - min(mas) if mas else None,
                measured_spread=max(meas) - min(meas),
                measured_ratio=max(meas) / min(meas) if min(meas) > 0 else None,
                has_attributable_score=int(bool(mas)),
            )
        )
    fields = ("condition", "protocol", "agent", "view")
    for key, g in groups(summary, fields):
        floors = [r["harness_floor_regret"] for r in g]
        models = {
            r["model_id"]: r
            for r in g
            if r["default"] == "uniform" and r["model_attributable_regret"] is not None
        }
        for a, b in itertools.combinations(sorted(models), 2):
            va, vb = models[a]["valid_rate"], models[b]["valid_rate"]
            ma, mb = models[a]["model_attributable_regret"], models[b]["model_attributable_regret"]
            if abs(va - vb) < 1e-12:
                continue
            critical = (vb * mb - va * ma) / (vb - va)
            inversions.append(
                dict(
                    zip(fields, key),
                    model_a=a,
                    model_b=b,
                    valid_rate_a=va,
                    valid_rate_b=vb,
                    model_attributable_a=ma,
                    model_attributable_b=mb,
                    critical_default_loss=critical,
                    observed_default_loss_min=min(floors),
                    observed_default_loss_max=max(floors),
                    inversion_reachable=int(min(floors) <= critical <= max(floors)),
                )
            )
    return invariance, inversions or [{"note": "none"}]


def default_rollouts(run, atlas):
    """Reproduce actions; independently score their DP gaps and telescoping total."""
    episodes, frame = load_atlas(atlas)
    require(not frame["key"].duplicated().any(), "duplicate atlas metadata")
    meta = {r["key"]: r for r in frame.to_dict("records")}
    items = read_json(run / "episodes.restricted.json")
    require(items and len({i["index"] for i in items}) == len(items), "invalid episode scope")
    require(len({i["key"] for i in items}) == len(items), "duplicate episode key")
    priors = read_json(run / "priors.restricted.json")
    excluded = {meta[i["key"]]["patient_cluster"] for i in items}
    rows, traces = [], []
    for item in items:
        e = episodes[item["key"]]
        require(type(item["env_seed"]) is int, "integer environment seed required")
        require(
            item["patient_cluster"] == meta[e.key]["patient_cluster"] == e.patient_cluster
            and item["split"] == meta[e.key]["eval_split"],
            "episode labels differ from atlas",
        )
        ctx = ordinary_context(meta[e.key], priors)
        assert_no_truth(ctx, e, meta)
        require(
            all(meta[k]["patient_cluster"] not in excluded for k in ctx["candidate_keys"]),
            "prior includes evaluation-panel patient",
        )
        A, V = oracle_tables(e)
        for policy in POLICIES:
            env = DoseEnvironment(e, item["env_seed"], "strict")
            planner = (
                FinitePriorPlanner(
                    "posterior_unknown_schedule", planning_prior(ctx, e.initialization)
                )
                if policy == "m1_mpc_corrected_prior"
                else None
            )
            value = regret = 0.0
            for t in range(len(e.gaps)):
                rec = env.observe()
                b = rec.remaining_budget_units
                if planner:
                    units = int(
                        round(
                            planner.act(render_vector(rec), "vector")["normalized_dose"]
                            / rec.dose_unit
                        )
                    )
                elif policy == "privileged_oracle":
                    choices = [
                        (A[t, j] + V[t + 1, b - u], u)
                        for j, u in enumerate(e.action_units)
                        if u <= b
                    ]
                    units = max(choices, key=lambda pair: pair[0])[1]
                else:
                    units = default_units(policy, rec, e, item["env_seed"])
                require(units in rec.action_units and units <= b, "infeasible baseline action")
                immediate = float(A[t, e.action_units.index(units)])
                gap = float((V[t, b] - immediate - V[t + 1, b - units]) / len(e.gaps))
                value += immediate
                regret += gap
                _, _, _, info = env.step({"normalized_dose": units * rec.dose_unit})
                require(info["valid_action"], "baseline unexpectedly fell back")
                traces.append(
                    dict(
                        episode_index=item["index"],
                        policy=policy,
                        step=t,
                        record_sha256=canonical_hash(rec),
                        executed_units=units,
                        budget_before=b,
                        budget_after=info["budget_after"],
                        outcome=info["outcome"],
                        conditional_regret=gap,
                    )
                )
            total = float((V[0, e.budget_units] - value) / len(e.gaps))
            require(abs(total - regret) <= 1e-9, "baseline regret telescoping failed")
            rows.append(dict(episode_index=item["index"], policy=policy, regret=total))
    summary = [
        dict(
            policy=p,
            mean_regret=fixed.mean([r["regret"] for r in rows if r["policy"] == p]),
            episodes=len(items),
        )
        for p in sorted(POLICIES)
    ]
    return summary, traces


def compare_json(saved, expected, location="analysis_summary"):
    if isinstance(expected, dict):
        require(
            isinstance(saved, dict) and saved.keys() == expected.keys(),
            f"JSON scope mismatch: {location}",
        )
        for key in expected:
            compare_json(saved[key], expected[key], location + "/" + key)
    elif isinstance(expected, list):
        require(
            isinstance(saved, list) and len(saved) == len(expected),
            f"JSON list mismatch: {location}",
        )
        for a, b in zip(saved, expected):
            compare_json(a, b, location)
    elif type(expected) in (int, float):
        require(
            type(saved) in (int, float)
            and abs(audit_number(saved) - expected) <= (0 if type(expected) is int else 1e-9),
            f"JSON metric mismatch: {location}",
        )
    else:
        require(saved == expected, f"JSON value mismatch: {location}")


def audit_number(value):
    return fixed.finite(value)


def analysis_summary(raw, fr, cr, fsum, flips, invariant, inversion, shifts):
    inversions = [r for r in inversion if "note" not in r]
    recovery = [r for r in fixed.ranking_recovery(fsum) if "note" not in r]
    reachable = sum(r["inversion_reachable"] for r in inversions)
    models = sorted(raw["fixed"]["models"])
    integrity = {}
    for model in models:
        integrity[model] = dict(
            fixed=dict(
                uncertain_dispatches=[], attempts=raw["fixed"]["models"][model]["journal_rows"]
            ),
            closed={
                c: dict(
                    uncertain_dispatches=[],
                    steps=sum(
                        r["steps"] for r in cr if r["model_id"] == model and r["condition"] == c
                    ),
                    journal_rows=sum(
                        r["steps"] for r in cr if r["model_id"] == model and r["condition"] == c
                    ),
                )
                for c in raw["closed"]["conditions"]
            },
        )

    def maximum(rows, field):
        return max((r[field] for r in rows if r[field] is not None), default=None)

    return dict(
        models=models,
        fixed_rows=len(fr),
        closed_rows=len(cr),
        integrity=integrity,
        rank_flips=sum("note" not in r for r in flips),
        pairs_analysed=len(inversions),
        pairs_invertible_by_default_choice=reachable,
        ranking_recovery_raw_min=min(
            (r["kendall_tau_raw_measured"] for r in recovery), default=None
        ),
        ranking_recovery_attributable=recovery[0]["kendall_tau_model_attributable"]
        if recovery
        else None,
        max_attributable_spread_fixed=maximum(invariant, "model_attributable_spread"),
        max_measured_ratio_fixed=maximum(invariant, "measured_ratio"),
        max_valid_rate_shift_from_parser=maximum(shifts, "valid_rate_delta"),
        pairs_invertible_share=reachable / len(inversions) if inversions else None,
        mixture_identity_max_abs_error=maximum(fsum, "mixture_identity_abs_error"),
    )


def validate(run, atlas, report, scope="all"):
    run, atlas, report = Path(run), Path(atlas), Path(report)
    require(scope in ("all", "closed", "fixed", "defaults"), "unknown scope")
    checks, raw, diagnostics, traces = {}, {}, {}, []

    def check(name, rows, keys):
        path = report / (name + ".csv")
        checks[name] = dict(
            rows=fixed.compare_csv(path, rows, keys if "note" not in rows[0] else ("note",)),
            sha256=fixed.digest(path),
        )

    if scope in ("all", "closed", "defaults"):
        # Default-only panel selection is accepted against the same closed replay.
        raw["closed"], cr = closed.reconstruct(run, atlas)
        if scope != "defaults":
            csum, stability, flips, coverage = closed_tables(cr)
            check("closed_loop_summary", csum, CELL)
            check("rank_stability", stability, ("agent", "view", "condition_a", "condition_b"))
            check("rank_flips", flips, ("condition", "agent", "view", "model_a", "model_b"))
            diagnostics["rank_coverage"] = coverage
    if scope in ("all", "fixed"):
        raw["fixed"], fr = fixed.reconstruct(
            run, atlas, report / "fixed_history_summary.csv", report / "ranking_recovery.csv"
        )
        fsum = fixed.summarize(fr)
        parser, shifts = parser_tables(run, atlas)
        invariant, inversion = fixed_tables(fsum)
        check("parser_sensitivity", parser, (*CELL, "parser"))
        check("parser_shift", shifts, CELL)
        check(
            "attributable_invariance",
            invariant,
            ("model_id", "condition", "protocol", "agent", "view"),
        )
        check(
            "rank_inversion",
            inversion,
            ("condition", "protocol", "agent", "view", "model_a", "model_b"),
        )
        diagnostics["rank_inversion_interpretation"] = "arithmetic_only_not_observed_reachability"
    if scope in ("all", "defaults"):
        floor, traces = default_rollouts(run, atlas)
        check("harness_floor", floor, ("policy",))
    if scope == "all":
        path = report / "analysis_summary.json"
        compare_json(
            read_json(path),
            analysis_summary(raw, fr, cr, fsum, flips, invariant, inversion, shifts),
        )
        checks["analysis_summary"] = dict(
            sha256=fixed.digest(path), interpretation="legacy_arithmetic_only"
        )
    source_hashes = {}
    for root, label in ((run, "run"), (atlas, "atlas")):
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix in {".json", ".jsonl", ".sqlite", ".csv", ".parquet"}:
                source_hashes[f"{label}/{path.relative_to(root).as_posix()}"] = fixed.digest(path)
    receipt = dict(
        schema="aggregate_acceptance_v1",
        verdict="pass",
        scope=scope,
        raw_acceptance=raw,
        checked_tables=checks,
        diagnostics=diagnostics,
        input_sha256=source_hashes,
        not_checked=[
            "corrected selection/rank-agreement and observed-flip bootstrap outputs",
            "paper tables/figures/numerical macros",
            "original atlas authenticity",
            "original selection provenance",
            "bootstrap coverage validity",
        ],
        limitations=[
            "Reconciliation is not clinical validity, causal attribution or whole-paper acceptance.",
            "Conditional-valid means compare selected decisions; enum is a different system, not ground truth.",
            "Historical patient bootstrap pools sampled patient episodes; its uncertainty is not across runs.",
            "Historical rank statistic counts ties as zero over all common-model pairs, not tau-b.",
            "Parser harness_floor_regret is conditional on invalid replies, unlike fixed-summary unconditional floor.",
            "Critical-loss table is only hypothetical common-scalar arithmetic, especially invalid for general repaired/default-specific conclusions.",
            "Simulator, parsers, default rules and approximate finite-prior planner are shared; scoring DP is independent.",
            "Only supplied scopes passed; omitted scopes remain not_requested. No source files were regenerated.",
        ],
    )
    if scope != "all":
        receipt["not_checked"].append("analysis_summary.json (requires all scopes)")
    return receipt, traces


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("run-dir", "atlas-run", "report-dir", "out-dir"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--scope", choices=("all", "closed", "fixed", "defaults"), default="all")
    a = ap.parse_args(argv)
    require(
        all(
            not a.out_dir.resolve().is_relative_to(p.resolve())
            for p in (a.run_dir, a.atlas_run, a.report_dir)
        ),
        "output must be outside source evidence",
    )
    a.out_dir.mkdir(parents=True, exist_ok=False)
    try:
        receipt, traces = validate(a.run_dir, a.atlas_run, a.report_dir, a.scope)
        if traces:
            trace_path = a.out_dir / "baseline_trace.restricted.jsonl"
            with trace_path.open("x") as f:
                for row in traces:
                    f.write(json.dumps(row, allow_nan=False) + "\n")
            receipt["restricted_trace_sha256"] = fixed.digest(trace_path)
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        RuntimeError,
        sqlite3.Error,
        IndexError,
    ) as exc:
        receipt = dict(verdict="fail", error_type=type(exc).__name__, error=str(exc), scope=a.scope)
    with (a.out_dir / "acceptance.json").open("x") as f:
        f.write(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print(receipt["verdict"])
    return 0 if receipt["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
