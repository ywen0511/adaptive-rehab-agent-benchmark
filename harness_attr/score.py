"""Scoring for the harness-attribution study.

Definitions (all in simulated reps/s, reported x10^-3; lower is better).

For a decision at state s the privileged remaining-horizon DP gives the conditional regret L(s, a) of any feasible
action a, with L(s, a*) = 0. A harness that substitutes a default action when the model output is invalid executes

    a_exec = a_model  if the model output was valid, else a_default .

Measured score (what a benchmark reports)      R_meas = mean_s L(s, a_exec)
Model-attributable score (per model decision)  MAS    = mean_{s: valid} L(s, a_model)
Harness floor (default policy alone)           FLOOR  = mean_s L(s, a_default)
Valid-action rate                              v      = P(valid)

With fixed histories these satisfy the exact identity R_meas = v * MAS + (1 - v) * FLOOR_valid-complement, which we
verify numerically. Closed-loop trajectories additionally diverge, so we report the per-step decomposition along
the executed trajectory plus separate default-only rollouts.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
from pathlib import Path

import numpy as np

from followup24 import interface as ix
from followup24.audit_evidence import Oracle, load_atlas, write_json
from followup24.permissions import ordinary_context, planning_prior, typed_seed
from followup24.stage_c import patient_bootstrap, read_journal, write_csv
from harness_attr.study import (CLOSED_CONDITIONS, DEFAULTS, FIXED_CONDITIONS, REPAIR_MODES, committed,
                                default_units, safe)
from rehab_benchmark.environment import DoseEnvironment, stream
from rehab_benchmark.planning import FinitePriorPlanner
from rehab_benchmark.policies import Baseline, exact_oracle
from rehab_benchmark.representations import render_vector

PROTOCOLS = ("no_repair", "generic_repair", "feasible_list_repair")


def models_of(run_dir):
    return sorted(json.loads((run_dir / "release.json").read_text())["models"])


def loss_fn(orc, record):
    t, b, T = record.visit, record.remaining_budget_units, record.horizon

    def loss(units):
        j = record.action_units.index(units)
        return float((orc.V[t, b] - orc.a[t, j] - orc.V[t + 1, b - units]) / T)

    return loss


# ------------------------------------------------------------------ fixed histories

def fixed_rows(run_dir: Path, atlas_run: Path, model_id: str):
    plan = json.loads((run_dir / "fixed_history_plan.restricted.json").read_text())
    records = json.loads((run_dir / "records.restricted.json").read_text())
    jpath = run_dir / "journals" / f"fixed_{safe(model_id)}.sqlite"
    if not jpath.exists():
        return [], {"missing_journal": True}
    rows, _ = read_journal(jpath)
    episodes, _ = load_atlas(atlas_run)
    oracles, out = {}, []
    uncertain = [i for i, r in rows.items() if r["state"] != "response_saved"]
    for rid, r in rows.items():
        if rid in plan["requests"] and r["request"] != plan["requests"][rid]:
            raise ValueError(f"journal request differs from the frozen plan: {rid}")
    for rec in records:
        e = episodes[rec["key"]]
        record = ix.record_from_json(rec["record"])
        orc = oracles.setdefault(rec["key"], Oracle(e))
        loss = loss_fn(orc, record)
        tool_units = int(round(rec["tool"]["recommended_normalized_dose_now"] / record.dose_unit))
        defaults = {k: default_units(k, record, e, 0) for k in DEFAULTS}
        for condition in FIXED_CONDITIONS:
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    base = f"f/{condition}/{rec['index']:02d}/{agent}/{view}"
                    row = rows.get(f"{base}/first")
                    if row is None or row["state"] != "response_saved":
                        continue
                    first = committed(row["reply"])
                    tax = ix.taxonomy(record, first)
                    valid = tax is None
                    units = ix.executed_units(record, first["raw"]) if valid else None
                    reps = {}
                    for mode in REPAIR_MODES:
                        rr = rows.get(f"{base}/repair_{mode}")
                        if rr and rr["state"] == "response_saved":
                            rep = committed(rr["reply"])
                            rtax = ix.taxonomy(record, rep)
                            reps[mode] = {"valid": rtax is None, "taxonomy": rtax or "valid",
                                          "units": ix.executed_units(record, rep["raw"]) if rtax is None else None,
                                          "tokens": rep["input_tokens"] + rep["output_tokens"]}
                    for protocol in PROTOCOLS:
                        mode = {"generic_repair": "generic", "feasible_list_repair": "feasible_list"}.get(protocol)
                        rep = reps.get(mode) if (mode and not valid) else None
                        for dk in DEFAULTS:
                            if valid:
                                src, ex = "model", units
                            elif rep and rep["valid"]:
                                src, ex = "repair", rep["units"]
                            else:
                                src, ex = "default", defaults[dk]
                            out.append({
                                "model_id": model_id, "condition": condition, "protocol": protocol, "default": dk,
                                "record": rec["index"], "patient_cluster": rec["patient_cluster"], "split": rec["split"],
                                "visit": rec["visit"], "agent": agent, "view": view,
                                "first_valid": int(valid), "first_taxonomy": tax or "valid",
                                "model_conditional_regret": loss(units) if valid else math.nan,
                                "default_conditional_regret": loss(defaults[dk]),
                                "repair_valid": int(bool(rep and rep["valid"])),
                                "repair_conditional_regret": loss(rep["units"]) if (rep and rep["valid"]) else math.nan,
                                "executed_source": src, "executed_conditional_regret": loss(ex),
                                "first_equals_tool": int(bool(valid and units == tool_units)),
                                "reasoning_chars": first.get("reasoning_chars", 0),
                                "tokens": first["input_tokens"] + first["output_tokens"] + (rep["tokens"] if rep else 0)})
    return out, {"uncertain_dispatches": uncertain, "attempts": len(rows)}


def unfence(raw):
    """Strip a markdown code fence around a reply. Parser leniency is a harness choice, so we measure it."""
    text = (raw or "").strip()
    if not text.startswith("```"):
        return text
    text = text.split("\n", 1)[1] if "\n" in text else ""
    if "```" in text:
        text = text.rsplit("```", 1)[0]
    return text.strip()


def parser_rows(run_dir: Path, atlas_run: Path, model_id: str):
    """Re-read the SAME stored replies under a strict and a fence-tolerant parser.

    Nothing is re-generated: only the harness's parsing rule changes, which isolates its contribution to the
    measured score exactly as the default-policy swap isolates the default's.
    """
    jpath = run_dir / "journals" / f"fixed_{safe(model_id)}.sqlite"
    if not jpath.exists():
        return []
    plan = json.loads((run_dir / "fixed_history_plan.restricted.json").read_text())
    records = json.loads((run_dir / "records.restricted.json").read_text())
    rows, _ = read_journal(jpath)
    episodes, _ = load_atlas(atlas_run)
    oracles, acc = {}, {}
    for rec in records:
        e = episodes[rec["key"]]
        record = ix.record_from_json(rec["record"])
        orc = oracles.setdefault(rec["key"], Oracle(e))
        loss = loss_fn(orc, record)
        default_loss = loss(default_units("uniform", record, e, 0))
        for condition in FIXED_CONDITIONS:
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    row = rows.get(f"f/{condition}/{rec['index']:02d}/{agent}/{view}/first")
                    if row is None or row["state"] != "response_saved":
                        continue
                    first = committed(row["reply"])
                    for parser in ("strict", "fence_tolerant"):
                        c = first if parser == "strict" else {**first, "raw": unfence(first["raw"])}
                        valid = ix.taxonomy(record, c) is None
                        executed = loss(ix.executed_units(record, c["raw"])) if valid else default_loss
                        k = (condition, agent, view, parser)
                        a = acc.setdefault(k, {"n": 0, "valid": 0, "measured": [], "model": [], "default": []})
                        a["n"] += 1
                        a["valid"] += int(valid)
                        a["measured"].append(executed)
                        (a["model"] if valid else a["default"]).append(executed)
    out = []
    for (condition, agent, view, parser), a in sorted(acc.items()):
        out.append({"model_id": model_id, "condition": condition, "agent": agent, "view": view, "parser": parser,
                    "records": a["n"], "valid_rate": a["valid"] / a["n"] if a["n"] else math.nan,
                    "measured_regret": float(np.mean(a["measured"])) if a["measured"] else math.nan,
                    "model_attributable_regret": float(np.mean(a["model"])) if a["model"] else math.nan,
                    "harness_floor_regret": float(np.mean(a["default"])) if a["default"] else math.nan})
    return out


def fixed_summary(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["model_id"], r["condition"], r["protocol"], r["default"], r["agent"], r["view"]), []).append(r)
    out = []
    for key, g in sorted(groups.items()):
        model, condition, protocol, dk, agent, view = key
        n = len(g)
        v = sum(r["first_valid"] for r in g) / n
        model_losses = [r["model_conditional_regret"] for r in g if r["first_valid"]]
        meas = float(np.mean([r["executed_conditional_regret"] for r in g]))
        floor = float(np.mean([r["default_conditional_regret"] for r in g]))
        floor_invalid = [r["default_conditional_regret"] for r in g if not r["first_valid"]]
        mas = float(np.mean(model_losses)) if model_losses else math.nan
        identity = (v * mas + (1 - v) * float(np.mean(floor_invalid))) \
            if (protocol == "no_repair" and model_losses and floor_invalid) else math.nan
        tax = {}
        for r in g:
            tax[r["first_taxonomy"]] = tax.get(r["first_taxonomy"], 0) + 1
        out.append({"model_id": model, "condition": condition, "protocol": protocol, "default": dk, "agent": agent,
                    "view": view, "records": n, "valid_rate": v, "measured_regret": meas,
                    "model_attributable_regret": mas, "harness_floor_regret": floor,
                    "mixture_identity_check": identity, "mixture_identity_abs_error":
                        abs(identity - meas) if not math.isnan(identity) else math.nan,
                    "repair_success_rate": (sum(r["repair_valid"] for r in g) / max(1, sum(1 - r["first_valid"] for r in g)))
                        if protocol != "no_repair" else math.nan,
                    "executed_share_model": sum(r["executed_source"] == "model" for r in g) / n,
                    "executed_share_repair": sum(r["executed_source"] == "repair" for r in g) / n,
                    "executed_share_default": sum(r["executed_source"] == "default" for r in g) / n,
                    "first_equals_tool_rate": sum(r["first_equals_tool"] for r in g) / n,
                    "mean_reasoning_chars": float(np.mean([r["reasoning_chars"] for r in g])),
                    "tokens": sum(r["tokens"] for r in g), "first_taxonomy_counts": json.dumps(tax, sort_keys=True)})
    return out


# ------------------------------------------------------------------ closed loop

def closed_rows(run_dir: Path, atlas_run: Path, model_id: str):
    items = json.loads((run_dir / "episodes.restricted.json").read_text())
    by_index = {it["index"]: it for it in items}
    episodes, _ = load_atlas(atlas_run)
    out, integrity = [], {}
    for condition in CLOSED_CONDITIONS:
        path = run_dir / "steps" / f"{condition}_{safe(model_id)}.jsonl"
        if not path.exists():
            continue
        steps = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
        jpath = run_dir / "journals" / f"closed_{condition}_{safe(model_id)}.sqlite"
        jrows, _ = read_journal(jpath)
        uncertain = [i for i, r in jrows.items() if r["state"] != "response_saved"]
        by = {}
        for s in steps:
            by.setdefault((s["episode_index"], s["agent"], s["view"]), []).append(s)
        for (ei, agent, view), rows in sorted(by.items()):
            rows.sort(key=lambda r: r["step"])
            it = by_index[ei]
            e = episodes[it["key"]]
            orc = Oracle(e)
            T = len(e.gaps)
            if len(rows) != T:
                continue
            total = model_loss = default_loss = 0.0
            model_steps = 0
            env = DoseEnvironment(e, it["env_seed"], "strict")
            for r in rows:
                record = env.observe()
                j = record.action_units.index(r["executed_units"])
                b = record.remaining_budget_units
                step_loss = float((orc.V[record.visit, b] - orc.a[record.visit, j] - orc.V[record.visit + 1, b - r["executed_units"]]) / T)
                total += step_loss
                if r["executed_source"] == "model":
                    model_loss += step_loss
                    model_steps += 1
                else:
                    default_loss += step_loss
                env.step({"normalized_dose": r["executed_units"] * record.dose_unit})
            out.append({"model_id": model_id, "condition": condition, "episode_index": ei,
                        "patient_cluster": it["patient_cluster"], "split": it["split"], "agent": agent, "view": view,
                        "measured_regret": total, "regret_from_model_steps": model_loss,
                        "regret_from_default_steps": default_loss, "model_steps": model_steps, "steps": T,
                        "valid_rate": model_steps / T,
                        "mean_loss_per_model_step": (model_loss / model_steps) if model_steps else math.nan,
                        "tool_copy_steps": sum(1 for r in rows if r["tool_recommended_dose"] is not None and
                                               abs(r["executed_units"] * e.dose_unit - r["tool_recommended_dose"]) < 1e-9),
                        "input_tokens": sum(r["input_tokens"] for r in rows),
                        "output_tokens": sum(r["output_tokens"] for r in rows),
                        "mean_reasoning_chars": float(np.mean([r.get("reasoning_chars", 0) for r in rows]))})
        integrity[condition] = {"uncertain_dispatches": uncertain, "steps": len(steps), "journal_rows": len(jrows)}
    return out, integrity


def default_only_rollouts(run_dir: Path, atlas_run: Path):
    """Harness floor: the default policy alone, plus reference policies, on the same episodes and seeds."""
    items = json.loads((run_dir / "episodes.restricted.json").read_text())
    episodes, meta = load_atlas(atlas_run)
    by_key = {m["key"]: m for m in meta.to_dict("records")}
    priors = json.loads((run_dir / "priors.restricted.json").read_text())
    out = []
    for it in items:
        e = episodes[it["key"]]
        orc = Oracle(e)
        T = len(e.gaps)
        for policy in list(DEFAULTS) + ["m1_mpc_corrected_prior", "privileged_oracle"]:
            env = DoseEnvironment(e, it["env_seed"], "strict")
            planner = None
            if policy == "m1_mpc_corrected_prior":
                planner = FinitePriorPlanner("posterior_unknown_schedule",
                                             planning_prior(ordinary_context(by_key[it["key"]], priors), e.initialization))
            elif policy == "privileged_oracle":
                planner = Baseline(policy, stream(it["env_seed"], e.key, "x"), 0.0, exact_oracle(e)[0])
            value = 0.0
            while not env.terminated:
                record = env.observe()
                if planner is not None:
                    units = int(round(planner.act(render_vector(record), "vector")["normalized_dose"] / record.dose_unit))
                else:
                    units = default_units(policy, record, e, it["env_seed"])
                value += orc.a[record.visit, record.action_units.index(units)]
                env.step({"normalized_dose": units * record.dose_unit})
            out.append({"episode_index": it["index"], "patient_cluster": it["patient_cluster"], "split": it["split"],
                        "policy": policy, "regret": (orc.value - value) / T})
    return out


def groupby_key(rows, key):
    """Group dict rows by a key function, preserving a deterministic order."""
    out = {}
    for r in rows:
        out.setdefault(key(r), []).append(r)
    return sorted(out.items())


def kendall_tau(a, b):
    keys = sorted(set(a) & set(b))
    n = len(keys)
    if n < 2:
        return math.nan
    con = dis = 0
    for i in range(n):
        for j in range(i + 1, n):
            s = (a[keys[i]] - a[keys[j]]) * (b[keys[i]] - b[keys[j]])
            con += s > 0
            dis += s < 0
    return (con - dis) / (n * (n - 1) / 2)


def analyse(run_dir: Path, atlas_run: Path, report: Path):
    run_dir, report = Path(run_dir).resolve(), Path(report)
    report.mkdir(parents=True, exist_ok=True)
    models = models_of(run_dir)
    fixed_all, closed_all, integrity = [], [], {}
    for m in models:
        fr, fi = fixed_rows(run_dir, atlas_run, m)
        cr, ci = closed_rows(run_dir, atlas_run, m)
        fixed_all += fr
        closed_all += cr
        integrity[m] = {"fixed": fi, "closed": ci}
    parser_all = []
    for m in models:
        parser_all += parser_rows(run_dir, atlas_run, m)
    write_csv(report / "parser_sensitivity.csv", parser_all or [{"note": "none"}])
    fsum = fixed_summary(fixed_all)
    write_csv(run_dir / "fixed_records.restricted.csv", fixed_all)
    write_csv(report / "fixed_history_summary.csv", fsum)
    write_csv(run_dir / "closed_episodes.restricted.csv", closed_all)
    floor = default_only_rollouts(run_dir, atlas_run)
    write_csv(report / "harness_floor.csv", [
        {"policy": p, "mean_regret": float(np.mean([r["regret"] for r in floor if r["policy"] == p])),
         "episodes": sum(r["policy"] == p for r in floor)} for p in sorted({r["policy"] for r in floor})])

    # closed-loop per model/condition summary with patient bootstrap
    csum, ranks, attributable = [], {}, {}
    groups = {}
    for r in closed_all:
        groups.setdefault((r["model_id"], r["condition"], r["agent"], r["view"]), []).append(r)
    for (model, condition, agent, view), g in sorted(groups.items()):
        clusters = [r["patient_cluster"] for r in g]
        mean, lo, hi, npat, n = patient_bootstrap([r["measured_regret"] for r in g], clusters,
                                                  f"{model}/{condition}/{agent}/{view}")
        mas = [r["mean_loss_per_model_step"] for r in g if r["model_steps"]]
        csum.append({"model_id": model, "condition": condition, "agent": agent, "view": view, "episodes": n,
                     "patients": npat, "measured_regret": mean, "ci95_lo": lo, "ci95_hi": hi,
                     "valid_rate": float(np.mean([r["valid_rate"] for r in g])),
                     "regret_from_model_steps": float(np.mean([r["regret_from_model_steps"] for r in g])),
                     "regret_from_default_steps": float(np.mean([r["regret_from_default_steps"] for r in g])),
                     "mean_loss_per_model_step": float(np.mean(mas)) if mas else math.nan,
                     "tool_copy_rate": float(np.mean([r["tool_copy_steps"] / r["steps"] for r in g])),
                     "input_tokens": sum(r["input_tokens"] for r in g), "output_tokens": sum(r["output_tokens"] for r in g),
                     "mean_reasoning_chars": float(np.mean([r["mean_reasoning_chars"] for r in g]))})
        ranks.setdefault((condition, agent, view), {})[model] = mean
        if mas:
            attributable.setdefault((condition, agent, view), {})[model] = float(np.mean(mas))
    write_csv(report / "closed_loop_summary.csv", csum)

    # rank stability across conditions and defaults; non-monotonicity between measured score and model quality
    tau_rows = []
    keys = sorted(ranks)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if a[1:] != b[1:]:
                continue
            # The protocol's claim: the measured ranking moves with the harness default, the model-attributable
            # ranking should not. Reporting both makes that testable rather than asserted.
            tau_rows.append({"agent": a[1], "view": a[2], "condition_a": a[0], "condition_b": b[0],
                             "kendall_tau_measured_regret": kendall_tau(ranks[a], ranks[b]),
                             "kendall_tau_model_attributable": kendall_tau(attributable.get(a, {}),
                                                                          attributable.get(b, {})),
                             "models": len(set(ranks[a]) & set(ranks[b]))})
    quality = {}
    for r in csum:
        quality.setdefault((r["condition"], r["agent"], r["view"]), {})[r["model_id"]] = r["mean_loss_per_model_step"]
    flips = []
    for key, meas in ranks.items():
        q = quality.get(key, {})
        common = sorted(set(meas) & {k for k, v in q.items() if not math.isnan(v)})
        for i in range(len(common)):
            for j in range(i + 1, len(common)):
                a, b = common[i], common[j]
                if (meas[a] - meas[b]) * (q[a] - q[b]) < 0:
                    flips.append({"condition": key[0], "agent": key[1], "view": key[2], "model_a": a, "model_b": b,
                                  "measured_a": meas[a], "measured_b": meas[b], "model_quality_a": q[a],
                                  "model_quality_b": q[b]})
        tau_rows.append({"agent": key[1], "view": key[2], "condition_a": key[0], "condition_b": "model_quality",
                         "kendall_tau_measured_regret": kendall_tau(meas, {k: v for k, v in q.items() if not math.isnan(v)}),
                         "models": len(common)})
    # Proposition 3: the measured ordering of two models is an affine function of the default's loss, so it is
    # unidentified without fixing the default. For each pair we solve for the critical default loss at which the
    # measured ordering inverts, and check whether the defaults a harness could plausibly choose straddle it.
    inversions = []
    for key, g in groupby_key(fsum, lambda r: (r["condition"], r["protocol"], r["agent"], r["view"])):
        floors = [r["harness_floor_regret"] for r in g
                  if not math.isnan(r.get("harness_floor_regret", math.nan))]
        if not floors:
            continue
        lo, hi = min(floors), max(floors)
        per_model = {}
        for r in g:
            if r["default"] == "uniform" and not math.isnan(r["valid_rate"]):
                per_model[r["model_id"]] = (r["valid_rate"], r["model_attributable_regret"])
        names = sorted(m for m, (v, mas) in per_model.items() if not math.isnan(mas))
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                va, ma = per_model[a]
                vb, mb = per_model[b]
                if abs(vb - va) < 1e-12:
                    continue  # equal valid rates: the default shifts both measured scores equally, order is fixed
                ell = (vb * mb - va * ma) / (vb - va)
                inversions.append({"condition": key[0], "protocol": key[1], "agent": key[2], "view": key[3],
                                   "model_a": a, "model_b": b, "valid_rate_a": va, "valid_rate_b": vb,
                                   "model_attributable_a": ma, "model_attributable_b": mb,
                                   "critical_default_loss": ell, "observed_default_loss_min": lo,
                                   "observed_default_loss_max": hi,
                                   "inversion_reachable": int(lo <= ell <= hi)})
    write_csv(report / "rank_inversion.csv", inversions or [{"note": "none"}])
    write_csv(report / "rank_stability.csv", tau_rows)
    write_csv(report / "rank_flips.csv", flips or [{"note": "none"}])
    # Does the protocol's headline quantity actually do what it claims? On fixed histories the states and the
    # model's replies are held constant, so the model-attributable score must be invariant to the default while
    # the measured score moves. That is testable rather than assertable, and we test it.
    invariance, by_cell = [], {}
    for r in fsum:
        key = (r["model_id"], r["condition"], r["protocol"], r["agent"], r["view"])
        by_cell.setdefault(key, {})[r["default"]] = r
    for key, got in sorted(by_cell.items()):
        mas = [g["model_attributable_regret"] for g in got.values()
               if not math.isnan(g["model_attributable_regret"])]
        meas = [g["measured_regret"] for g in got.values() if not math.isnan(g["measured_regret"])]
        if len(got) < 2 or not meas:
            continue
        invariance.append({
            "model_id": key[0], "condition": key[1], "protocol": key[2], "agent": key[3], "view": key[4],
            "defaults": len(got),
            "model_attributable_spread": (max(mas) - min(mas)) if mas else math.nan,
            "measured_spread": max(meas) - min(meas),
            "measured_ratio": (max(meas) / min(meas)) if min(meas) > 0 else math.nan,
            "has_attributable_score": int(bool(mas))})
    write_csv(report / "attributable_invariance.csv", invariance or [{"note": "none"}])

    # Estimator comparison. A benchmark user wants the ranking that would hold if the harness never substituted.
    # The enum-constrained interface produces exactly that ranking, because it drives the valid rate to one. We
    # therefore ask which number computed from the SUBSTITUTING interface recovers it: the raw measured score,
    # which is what benchmarks report today, or the model-attributable score, which is what we propose.
    def _cell(cond, default, field):
        out = {}
        for r in fsum:
            if (r["condition"] == cond and r["protocol"] == "no_repair" and r["default"] == default
                    and r["agent"] == "direct" and r["view"] == "json"
                    and not math.isnan(r[field])):
                out[r["model_id"]] = r[field]
        return out

    target = _cell("list_enum", "uniform", "measured_regret")
    recovery = []
    for dk in DEFAULTS:
        raw, attr = _cell("nolist_free", dk, "measured_regret"), _cell("nolist_free", dk,
                                                                      "model_attributable_regret")
        common = sorted(set(target) & set(raw) & set(attr))
        if len(common) < 3:
            continue
        recovery.append({
            "default": dk, "models": len(common),
            "kendall_tau_raw_measured": kendall_tau({k: target[k] for k in common},
                                                    {k: raw[k] for k in common}),
            "kendall_tau_model_attributable": kendall_tau({k: target[k] for k in common},
                                                          {k: attr[k] for k in common})})
    write_csv(report / "ranking_recovery.csv", recovery or [{"note": "none"}])

    # how much does parser leniency alone move the measured score?
    parser_shift = []
    by_key = {}
    for r in parser_all:
        by_key.setdefault((r["model_id"], r["condition"], r["agent"], r["view"]), {})[r["parser"]] = r
    for key, d in sorted(by_key.items()):
        a, b = d.get("strict"), d.get("fence_tolerant")
        if not a or not b:
            continue
        parser_shift.append({"model_id": key[0], "condition": key[1], "agent": key[2], "view": key[3],
                             "valid_rate_strict": a["valid_rate"], "valid_rate_tolerant": b["valid_rate"],
                             "measured_strict": a["measured_regret"], "measured_tolerant": b["measured_regret"],
                             "valid_rate_delta": b["valid_rate"] - a["valid_rate"],
                             "measured_delta": b["measured_regret"] - a["measured_regret"]})
    write_csv(report / "parser_shift.csv", parser_shift or [{"note": "none"}])
    reachable = [r for r in inversions if r.get("inversion_reachable")]
    summary = {"models": models, "fixed_rows": len(fixed_all), "closed_rows": len(closed_all),
               "integrity": integrity, "rank_flips": len(flips),
               "pairs_analysed": len(inversions), "pairs_invertible_by_default_choice": len(reachable),
               "ranking_recovery_raw_min": min((r["kendall_tau_raw_measured"] for r in recovery), default=math.nan),
               "ranking_recovery_attributable": (recovery[0]["kendall_tau_model_attributable"]
                                                 if recovery else math.nan),
               "max_attributable_spread_fixed": max((r["model_attributable_spread"] for r in invariance
                                                     if not math.isnan(r["model_attributable_spread"])), default=math.nan),
               "max_measured_ratio_fixed": max((r["measured_ratio"] for r in invariance
                                                if not math.isnan(r["measured_ratio"])), default=math.nan),
               "max_valid_rate_shift_from_parser": max((r["valid_rate_delta"] for r in parser_shift), default=math.nan),
               "pairs_invertible_share": (len(reachable) / len(inversions)) if inversions else math.nan,
               "mixture_identity_max_abs_error": max((r["mixture_identity_abs_error"] for r in fsum
                                                      if not math.isnan(r["mixture_identity_abs_error"])), default=math.nan)}
    write_json(report / "analysis_summary.json", summary)
    print(json.dumps({k: summary[k] for k in ("models", "fixed_rows", "closed_rows", "rank_flips",
                                              "pairs_analysed", "pairs_invertible_by_default_choice",
                                              "mixture_identity_max_abs_error")}, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--atlas-run", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args(argv)
    analyse(args.run_dir, args.atlas_run, args.report)


if __name__ == "__main__":
    main()
