"""Exploratory amendment 01, arm `stage_cx`: repair versus fallback on common first failures at fixed histories.

The same 64 frozen Stage C records. First turn = the v1 interface (observation [+ identical M1 tool block], NO
feasible list, unconstrained). Only after an invalid first reply are both repairs requested (v1 generic and
v1 feasible-list templates). Protocols: p1x no repair -> uniform fallback; p2x generic repair -> fallback;
p3x feasible-list repair -> fallback. Repair-minus-fallback is scored on the SAME saved invalid first reply
and record, so no downstream history confounds it. Also reported: the effect of adding the feasible list on the
first turn (Stage C p1 minus p1x, same model and records). Added after Qwen Stage C/D responses were seen.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
from pathlib import Path

import numpy as np

from followup24 import interface as ix
from followup24 import stage_c as sc
from followup24.audit_evidence import Oracle, load_atlas, sha256_file, write_json
from followup24.journal import BatchJournal, StopRun
from followup24.live_release import ALLOWED_MODELS, ReleaseDenied, load_release, preflight

PROTOCOLS_X = ("p1x_no_repair", "p2x_generic_repair", "p3x_feasible_list_repair")


def load_plans(run_dir):
    return (json.loads((run_dir / "stage_cx" / "request_plan.restricted.json").read_text()),
            json.loads((run_dir / "stage_c" / "request_plan.restricted.json").read_text()))


def worker(run_dir: Path, model_id: str, backend=None, job=None, fake=False, hub=None):
    run_dir = Path(run_dir).resolve()
    xplan, cplan = load_plans(run_dir)
    job = job or {"job": os.environ.get("LSB_JOBID", "local"), "walltime_hours": float(os.environ.get("F24_WALLTIME_HOURS", "1")), "gpus": 1}
    device, runtime = (({}, {}) if fake else (sc.device_info(), sc.runtime_versions()))
    receipt = preflight(run_dir, "stage_cx", model_id, device=device, runtime=runtime, journal_usage=sc.run_usage(run_dir),
                        planned_new_attempts=len(xplan["ids"]), job=job, fake=fake)
    write_json(run_dir / "stage_cx" / f"preflight_{sc.safe(model_id)}.json", {**receipt, "utc": sc.now()})
    rel = load_release(run_dir)
    if backend is None:
        from followup24.backend import VLLMBackend

        manifest = json.loads((run_dir / rel["models"][model_id]["manifest"]).read_text())
        backend = VLLMBackend(Path(hub), model_id, ALLOWED_MODELS[model_id], manifest)
    journal = BatchJournal(run_dir / "stage_cx" / f"journal_{sc.safe(model_id)}.sqlite",
                           sc.journal_identity(run_dir, model_id, "fake" if fake else "vllm"), xplan["ids"],
                           rel["stages"]["stage_cx"]["request_plan_sha256"], sc.LIMITS_PER_JOURNAL)
    try:
        write_json(run_dir / "stage_cx" / f"backend_identity_{sc.safe(model_id)}.json", backend.identity)
        firsts = [(i, xplan["requests"][i]) for i in xplan["ids"] if i.endswith("/first_nolist")]
        replies = dict(zip([i for i, _ in firsts], sc.dispatch(journal, firsts, backend)))
        repairs = []
        for rec in cplan["records"]:
            record = ix.record_from_json(rec["record"])
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    base = f"x/{rec['index']:02d}/{agent}/{view}"
                    first = replies[f"{base}/first_nolist"]
                    reason = first["error"] or ix.classify(record, first["raw"])
                    if reason is None:
                        continue
                    for mode in ("generic", "feasible_list"):
                        repairs.append((f"{base}/repair_{mode}", ix.repair_request(xplan["requests"][f"{base}/first_nolist"],
                                                                                  first["raw"], reason, record, mode)))
        sc.dispatch(journal, repairs, backend)
        write_json(run_dir / "stage_cx" / f"worker_done_{sc.safe(model_id)}.json", {"utc": sc.now(), "attempts": len(journal.rows())})
    finally:
        journal.close()


def score_rows(run_dir, atlas_run, model_id):
    xplan, cplan = load_plans(run_dir)
    rows, _ = sc.read_journal(run_dir / "stage_cx" / f"journal_{sc.safe(model_id)}.sqlite")
    uncertain = [i for i, r in rows.items() if r["state"] != "response_saved"]
    for rid, r in rows.items():
        if rid not in xplan["ids"]:
            raise ValueError(f"unplanned journal row: {rid}")
        if rid in xplan["requests"] and r["request"] != xplan["requests"][rid]:
            raise ValueError(f"journal request differs from frozen plan: {rid}")
        if "/repair_" in rid:
            base, mode = rid.rsplit("/repair_", 1)
            record = ix.record_from_json(cplan["records"][int(base.split("/")[1])]["record"])
            first = rows[f"{base}/first_nolist"]["reply"]
            reason = first["error"] or ix.classify(record, first["raw"])
            if reason is None or r["request"] != ix.repair_request(xplan["requests"][f"{base}/first_nolist"], first["raw"], reason, record, mode):
                raise ValueError(f"repair request not reproducible from the saved first reply: {rid}")
    with_list, _, _, _, _ = sc.score_rows(run_dir, atlas_run, model_id)
    ref = {(r["record"], r["agent"], r["view"]): r for r in with_list if r["protocol"] == "p1_no_repair"}
    episodes, _ = load_atlas(atlas_run)
    oracles, out, missing = {}, [], []
    for rec in cplan["records"]:
        e = episodes[rec["key"]]
        record = ix.record_from_json(rec["record"])
        orc = oracles.setdefault(rec["key"], Oracle(e))
        t, B, T = record.visit, record.remaining_budget_units, record.horizon

        def loss(u):
            j = record.action_units.index(u)
            return float((orc.V[t, B] - orc.a[t, j] - orc.V[t + 1, B - u]) / T)

        fb = int(round(ix.uniform_dose(record) / record.dose_unit))
        tool_units = int(round(rec["tool"]["recommended_normalized_dose_now"] / record.dose_unit))
        for agent in ix.AGENTS:
            for view in ix.VIEWS:
                base = f"x/{rec['index']:02d}/{agent}/{view}"

                def attempt(kind):
                    row = rows.get(f"{base}/{kind}")
                    if row is None or row["state"] != "response_saved":
                        return None
                    tax = ix.taxonomy(record, row["reply"])
                    u = ix.executed_units(record, row["reply"]["raw"]) if tax is None else None
                    return {"reply": row["reply"], "taxonomy": tax, "valid": tax is None, "units": u, "loss": loss(u) if u is not None else math.nan}

                first = attempt("first_nolist")
                if first is None:
                    missing.append(f"{base}/first_nolist")
                    continue
                reps = {m: attempt(f"repair_{m}") for m in ("generic", "feasible_list")}
                c1 = ref[(rec["index"], agent, view)]
                for protocol in PROTOCOLS_X:
                    mode = {"p2x_generic_repair": "generic", "p3x_feasible_list_repair": "feasible_list"}.get(protocol)
                    repair = reps[mode] if mode and not first["valid"] else None
                    if mode and not first["valid"] and repair is None:
                        missing.append(f"{base}/repair_{mode}")
                    if first["valid"]:
                        src, units = "first", first["units"]
                    elif repair is not None and repair["valid"]:
                        src, units = "repair", repair["units"]
                    else:
                        src, units = "fallback", fb
                    out.append({"model_id": model_id, "record": rec["index"], "patient_cluster": rec["patient_cluster"],
                                "split": rec["split"], "visit": rec["visit"], "agent": agent, "view": view, "protocol": protocol,
                                "first_valid": int(first["valid"]), "first_taxonomy": first["taxonomy"] or "valid",
                                "first_conditional_regret": first["loss"], "repair_attempted": int(repair is not None),
                                "repair_valid": int(bool(repair and repair["valid"])),
                                "repair_taxonomy": (repair["taxonomy"] or "valid") if repair else "",
                                "executed_source": src, "executed_units": units, "executed_conditional_regret": loss(units),
                                "fallback_conditional_regret": loss(fb),
                                "first_equals_tool": int(bool(first["valid"] and first["units"] == tool_units)),
                                "with_list_p1_first_valid": c1["first_valid"],
                                "with_list_p1_executed_conditional_regret": c1["executed_conditional_regret"],
                                "input_tokens": first["reply"]["input_tokens"] + (repair["reply"]["input_tokens"] if repair else 0),
                                "output_tokens": first["reply"]["output_tokens"] + (repair["reply"]["output_tokens"] if repair else 0)})
    return out, rows, missing, uncertain


def aggregate(scored, model_id):
    groups, summary, contrasts = {}, [], []
    for r in scored:
        groups.setdefault((r["agent"], r["view"], r["protocol"]), []).append(r)
    boot = sc.patient_bootstrap
    for (agent, view, protocol), g in sorted(groups.items()):
        n = len(g)
        tax = {}
        for r in g:
            tax[r["first_taxonomy"]] = tax.get(r["first_taxonomy"], 0) + 1
        summary.append({"model_id": model_id, "arm": "no_list_first_turn", "agent": agent, "view": view, "protocol": protocol,
                        "records": n, "patients": len({r["patient_cluster"] for r in g}),
                        "first_invalid_rate": 1 - sum(r["first_valid"] for r in g) / n,
                        "repair_attempts": sum(r["repair_attempted"] for r in g), "repair_success": sum(r["repair_valid"] for r in g),
                        "share_executed_first": sum(r["executed_source"] == "first" for r in g) / n,
                        "share_executed_repair": sum(r["executed_source"] == "repair" for r in g) / n,
                        "share_executed_fallback": sum(r["executed_source"] == "fallback" for r in g) / n,
                        "mean_executed_conditional_regret": float(np.mean([r["executed_conditional_regret"] for r in g])),
                        "with_list_first_invalid_rate": 1 - sum(r["with_list_p1_first_valid"] for r in g) / n,
                        "with_list_mean_executed_conditional_regret": float(np.mean([r["with_list_p1_executed_conditional_regret"] for r in g])),
                        "input_tokens": sum(r["input_tokens"] for r in g), "output_tokens": sum(r["output_tokens"] for r in g),
                        "first_taxonomy_counts": json.dumps(tax, sort_keys=True)})

    def add(label, agent, view, protocol, vals, clusters, key):
        if not vals:
            contrasts.append({"model_id": model_id, "contrast": label, "agent": agent, "view": view, "protocol": protocol,
                              "mean": math.nan, "ci95_lo": math.nan, "ci95_hi": math.nan, "n_patients": 0, "n_records": 0})
            return
        mean, lo, hi, npat, nrec = boot(vals, clusters, key)
        contrasts.append({"model_id": model_id, "contrast": label, "agent": agent, "view": view, "protocol": protocol,
                          "mean": mean, "ci95_lo": lo, "ci95_hi": hi, "n_patients": npat, "n_records": nrec})

    for agent in ix.AGENTS:
        for protocol in PROTOCOLS_X:
            j = {r["record"]: r for r in groups.get((agent, "json", protocol), [])}
            en = {r["record"]: r for r in groups.get((agent, "english", protocol), [])}
            common = sorted(set(j) & set(en))
            add("english_minus_json_executed_conditional_regret", agent, "", protocol,
                [en[k]["executed_conditional_regret"] - j[k]["executed_conditional_regret"] for k in common],
                [j[k]["patient_cluster"] for k in common], f"x/{model_id}/{agent}/{protocol}/ej_regret")
            add("english_minus_json_first_invalid", agent, "", protocol,
                [(1 - en[k]["first_valid"]) - (1 - j[k]["first_valid"]) for k in common],
                [j[k]["patient_cluster"] for k in common], f"x/{model_id}/{agent}/{protocol}/ej_invalid")
        for view in ix.VIEWS + ("both",):
            views = ix.VIEWS if view == "both" else (view,)
            for protocol in ("p2x_generic_repair", "p3x_feasible_list_repair"):
                g = [r for v in views for r in groups.get((agent, v, protocol), []) if r["first_valid"] == 0]
                add("repair_minus_fallback_on_common_first_failures", agent, view, protocol,
                    [r["executed_conditional_regret"] - r["fallback_conditional_regret"] for r in g],
                    [r["patient_cluster"] for r in g], f"x/{model_id}/{agent}/{view}/{protocol}/rvf")
            g = [r for v in views for r in groups.get((agent, v, "p1x_no_repair"), [])]
            add("feasible_list_on_first_turn_minus_no_list_first_invalid", agent, view, "p1_vs_p1x",
                [(1 - r["with_list_p1_first_valid"]) - (1 - r["first_valid"]) for r in g],
                [r["patient_cluster"] for r in g], f"x/{model_id}/{agent}/{view}/list_invalid")
            add("feasible_list_on_first_turn_minus_no_list_executed_conditional_regret", agent, view, "p1_vs_p1x",
                [r["with_list_p1_executed_conditional_regret"] - r["executed_conditional_regret"] for r in g],
                [r["patient_cluster"] for r in g], f"x/{model_id}/{agent}/{view}/list_regret")
    return summary, contrasts


def score(run_dir: Path, atlas_run: Path, model_id: str, report: Path | None = None):
    run_dir = Path(run_dir).resolve()
    scored, rows, missing, uncertain = score_rows(run_dir, atlas_run, model_id)
    summary, contrasts = aggregate(scored, model_id)
    out, s = run_dir / "stage_cx", sc.safe(model_id)
    sc.write_csv(out / f"scored_records_{s}.restricted.csv", scored)
    sc.write_csv(out / f"repair_fallback_summary_{s}.csv", summary)
    sc.write_csv(out / f"repair_fallback_contrasts_{s}.csv", contrasts)
    ok = replay(run_dir, atlas_run, model_id, quiet=True)
    planned_first = [i for i in load_plans(run_dir)[0]["ids"] if i.endswith("/first_nolist")]
    coverage = {"planned_first_attempts": len(planned_first),
                "saved_first_attempts": sum(1 for i in planned_first if i in rows and rows[i]["state"] == "response_saved"),
                "repair_attempts": sum(1 for i in rows if "/repair_" in i), "missing": missing, "uncertain_dispatches": uncertain,
                "total_attempts": len(rows), "total_input_tokens": sum(r["reply"]["input_tokens"] for r in rows.values() if r["reply"]),
                "total_output_tokens": sum(r["reply"]["output_tokens"] for r in rows.values() if r["reply"]),
                "backend_stops": [i for i, r in rows.items() if r["reply"] and r["reply"].get("stop")]}
    status = "passed" if (ok and not missing and not uncertain and not coverage["backend_stops"]
                          and coverage["saved_first_attempts"] == len(planned_first)) else "failed"
    receipt = {"status": status, "utc": sc.now(), "model_id": model_id, "replay_passed": ok, "coverage": coverage,
               "label": "exploratory_amendment_01", "journal_sha256": sha256_file(out / f"journal_{s}.sqlite")}
    write_json(out / f"stage_cx_integrity_{s}.json", receipt)
    if report:
        shutil.copyfile(out / f"repair_fallback_summary_{s}.csv", report / f"repair_fallback_summary_{s}.csv")
        shutil.copyfile(out / f"repair_fallback_contrasts_{s}.csv", report / f"repair_fallback_contrasts_{s}.csv")
        write_json(report / f"stage_cx_integrity_{s}.json", receipt)
    print(json.dumps({"status": status, "coverage": {k: v for k, v in coverage.items() if k != "missing"}}))
    return receipt


def replay(run_dir: Path, atlas_run: Path, model_id: str, quiet=False):
    import csv

    out, s = run_dir / "stage_cx", sc.safe(model_id)
    scored, _, _, _ = score_rows(run_dir, atlas_run, model_id)
    summary, contrasts = aggregate(scored, model_id)
    ok = True
    for name, now_rows in ((f"scored_records_{s}.restricted.csv", scored), (f"repair_fallback_summary_{s}.csv", summary),
                           (f"repair_fallback_contrasts_{s}.csv", contrasts)):
        saved = list(csv.DictReader(open(out / name)))
        if len(saved) != len(now_rows):
            ok = False
            continue
        for a, b in zip(now_rows, saved):
            for k, v in a.items():
                sv = b.get(k)
                if isinstance(v, float):
                    if not ((math.isnan(v) and sv == "nan") or (sv not in (None, "", "nan") and abs(float(sv) - v) <= 1e-12)):
                        ok = False
                elif str(v) != sv:
                    ok = False
    if not quiet:
        print(json.dumps({"replay": "passed" if ok else "failed", "model_calls": 0}))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["worker", "score", "replay"])
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--atlas-run", type=Path)
    ap.add_argument("--hub", type=Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "worker":
        try:
            worker(args.run_dir, args.model, hub=args.hub)
        except (ReleaseDenied, StopRun) as exc:
            print(json.dumps({"stopped": type(exc).__name__, "reason": str(exc)}), flush=True)
            os._exit(3)
        os._exit(0)
    elif args.cmd == "score":
        score(args.run_dir, args.atlas_run, args.model, args.report)
    else:
        raise SystemExit(0 if replay(args.run_dir.resolve(), args.atlas_run, args.model) else 1)


if __name__ == "__main__":
    main()
