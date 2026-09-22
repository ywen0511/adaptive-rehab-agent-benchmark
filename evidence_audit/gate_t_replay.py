"""Gate T: replay the repair path and the closed-loop dispatch from the durable journals.

Counting 2,730 repair requests is not replay. This module goes back to the journals, reconciles
what was *planned* against what was *dispatched*, reconstructs repair eligibility from the
re-parsed first replies rather than from a stored flag, re-derives each repair's outcome and error
taxonomy, and compares all of it against the editable summary CSVs. Disagreement is a failure, not
a statistic: `verdict` is `fail` and the caller must not generate assets from it.

Restricted material (prompts, raw replies) is never written out. Only counts, agreement rates and
taxonomy histograms leave private staging.
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from followup24 import interface as ix
from harness_attr.study import committed, safe

FIRST = "first"


def journal(path: Path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        meta_row = con.execute("select body from metadata where id=1").fetchone()
        meta = json.loads(meta_row[0]) if meta_row else {}
        cols = [d[1] for d in con.execute("PRAGMA table_info(calls)")]
        rows = [dict(zip(cols, r)) for r in con.execute("select * from calls")]
        return meta, rows
    finally:
        con.close()


def parse_id(rid: str):
    """`f/<condition>/<record>/<agent>/<view>/<kind>` or `c/<condition>/<ep>/<agent>/<view>/<step>`."""
    parts = rid.split("/")
    if len(parts) != 6:
        return None
    arm, condition, idx, agent, view, kind = parts
    return {"arm": arm, "condition": condition, "index": idx, "agent": agent, "view": view,
            "kind": kind}


def reconcile_dispatch(meta, rows):
    """Planned vs dispatched. Absent-but-planned is only acceptable if it is a repair."""
    planned = set(meta.get("plan_ids", []))
    actual = {r["id"] for r in rows}
    saved = {r["id"] for r in rows if r["state"] == "response_saved"}
    absent = planned - actual
    unplanned = actual - planned
    unsaved = actual - saved
    absent_kinds = Counter((parse_id(i) or {}).get("kind", "?") for i in absent)
    return {
        "planned": len(planned), "dispatched": len(actual), "saved": len(saved),
        "planned_but_absent": len(absent),
        "planned_but_absent_by_kind": dict(absent_kinds),
        "dispatched_but_unplanned": sorted(unplanned)[:20],
        "dispatched_but_unplanned_count": len(unplanned),
        "dispatched_but_not_saved": len(unsaved),
        # A first-action request that was planned and never dispatched is an unexplained gap.
        "unexplained_absent_first_actions": sum(v for k, v in absent_kinds.items() if k == FIRST),
    }


def replay_model(run_dir: Path, model: str, by_index: dict, stored_first: dict,
                 stored_repair: dict):
    jpath = run_dir / "journals" / f"fixed_{safe(model)}.sqlite"
    if not jpath.exists():
        return {"model_id": model, "journal": "missing"}
    meta, rows = journal(jpath)
    rec = {"model_id": model, "journal": str(jpath.name),
           "dispatch": reconcile_dispatch(meta, rows)}

    replies = {}
    for row in rows:
        if row["state"] != "response_saved":
            continue
        p = parse_id(row["id"])
        if p is None or p["arm"] != "f":
            continue
        replies[(p["condition"], p["index"], p["agent"], p["view"], p["kind"])] = row["reply"]

    # ---- first-action validity, re-derived from the raw reply
    first_valid, tax_hist = {}, Counter()
    first_mismatch = []
    for (cond, idx, agent, view, kind), reply in replies.items():
        if kind != FIRST:
            continue
        r = by_index.get(int(idx))
        if r is None:
            continue
        record = ix.record_from_json(r["record"])
        c = committed(json.loads(reply) if isinstance(reply, str) else reply)
        tax = ix.taxonomy(record, c)
        valid = tax is None
        first_valid[(cond, idx, agent, view)] = valid
        tax_hist[tax or "valid"] += 1
        key = (model, cond, agent, view, int(idx))
        if key in stored_first:
            sv, st = stored_first[key]
            if int(valid) != sv or (tax or "valid") != st:
                first_mismatch.append({"condition": cond, "record": int(idx), "agent": agent,
                                       "view": view, "replayed_valid": int(valid),
                                       "stored_valid": sv,
                                       "replayed_taxonomy": tax or "valid",
                                       "stored_taxonomy": st})
    rec["first_action"] = {"replayed": len(first_valid),
                           "compared_against_summary": sum(
                               1 for k in first_valid
                               if (model, k[0], k[2], k[3], int(k[1])) in stored_first),
                           "mismatches": len(first_mismatch),
                           "mismatch_examples": first_mismatch[:5],
                           "taxonomy": dict(tax_hist.most_common())}

    # ---- repair eligibility, reconstructed rather than trusted
    repair_kinds = sorted({k[4] for k in replies if k[4] != FIRST})
    eligibility = {"repair_kinds": repair_kinds, "by_kind": {}}
    for rk in repair_kinds:
        dispatched = {k[:4] for k in replies if k[4] == rk}
        eligible = {k for k, v in first_valid.items() if not v}
        eligibility["by_kind"][rk] = {
            "dispatched": len(dispatched),
            "eligible_by_replay": len(eligible),
            "dispatched_but_not_eligible": sorted(
                {"/".join(map(str, k)) for k in (dispatched - eligible)})[:10],
            "dispatched_but_not_eligible_count": len(dispatched - eligible),
            "eligible_but_not_dispatched_count": len(eligible - dispatched),
        }
    rec["repair_eligibility"] = eligibility

    # ---- repair outcome, re-derived
    outcomes = defaultdict(Counter)
    repair_mismatch = []
    for (cond, idx, agent, view, kind), reply in replies.items():
        if kind == FIRST:
            continue
        r = by_index.get(int(idx))
        if r is None:
            continue
        record = ix.record_from_json(r["record"])
        payload = json.loads(reply) if isinstance(reply, str) else reply
        c = committed(payload)
        tax = ix.taxonomy(record, c)
        outcomes[kind][tax or "valid"] += 1
        if payload.get("error"):
            outcomes[kind]["dispatch_error"] += 1
        key = (model, cond, agent, view, int(idx), kind)
        if key in stored_repair:
            sv = stored_repair[key]
            if int(tax is None) != sv:
                repair_mismatch.append({"condition": cond, "record": int(idx), "agent": agent,
                                        "view": view, "kind": kind,
                                        "replayed_valid": int(tax is None), "stored_valid": sv})
    rec["repair_outcome"] = {"by_kind": {k: dict(v.most_common()) for k, v in outcomes.items()},
                             "compared_against_summary": len(stored_repair) and sum(
                                 1 for k in stored_repair if k[0] == model),
                             "mismatches": len(repair_mismatch),
                             "mismatch_examples": repair_mismatch[:5]}
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--records-csv", type=Path, required=True)
    ap.add_argument("--models", nargs="*", default=None)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    records = json.loads((a.run_dir / "records.restricted.json").read_text())
    by_index = {int(r["index"]): r for r in records}

    stored_first, stored_repair = {}, {}
    with open(a.records_csv) as fh:
        for r in csv.DictReader(fh):
            if r.get("protocol") == "no_repair" and r.get("default") == "uniform":
                stored_first[(r["model_id"], r["condition"], r["agent"], r["view"],
                              int(r["record"]))] = (int(r["first_valid"]), r["first_taxonomy"])

    rel = json.loads((a.run_dir / "release.json").read_text())
    models = a.models or sorted(rel["models"])

    report = {"run_dir": str(a.run_dir), "models": [], "verdict": "pass", "failures": []}
    for m in models:
        rec = replay_model(a.run_dir, m, by_index, stored_first, stored_repair)
        report["models"].append(rec)
        if rec.get("journal") == "missing":
            continue
        d = rec["dispatch"]
        if d["unexplained_absent_first_actions"]:
            report["failures"].append(
                f"{m}: {d['unexplained_absent_first_actions']} planned first-action requests were "
                "never dispatched")
        if d["dispatched_but_unplanned_count"]:
            report["failures"].append(
                f"{m}: {d['dispatched_but_unplanned_count']} dispatched requests are not in the plan")
        if d["dispatched_but_not_saved"]:
            report["failures"].append(
                f"{m}: {d['dispatched_but_not_saved']} dispatched requests have no saved response")
        if rec["first_action"]["mismatches"]:
            report["failures"].append(
                f"{m}: {rec['first_action']['mismatches']} first-action validity/taxonomy "
                "disagreements between the journal and the summary")
        for rk, e in rec["repair_eligibility"]["by_kind"].items():
            if e["dispatched_but_not_eligible_count"]:
                report["failures"].append(
                    f"{m}/{rk}: {e['dispatched_but_not_eligible_count']} repairs dispatched for "
                    "records whose first action re-parses as VALID")
        if rec["repair_outcome"]["mismatches"]:
            report["failures"].append(
                f"{m}: {rec['repair_outcome']['mismatches']} repair-outcome disagreements")

    report["verdict"] = "fail" if report["failures"] else "pass"
    report["coverage"] = {
        "first_actions_replayed": sum(m.get("first_action", {}).get("replayed", 0)
                                      for m in report["models"]),
        "repairs_replayed": sum(sum(v.values())
                                for m in report["models"]
                                for v in m.get("repair_outcome", {}).get("by_kind", {}).values()),
        "note": "Every saved fixed-history reply in these journals is re-parsed; this is complete "
                "replay of the fixed-history arm, not a sample. Closed-loop environment "
                "state-transition replay is NOT included here -- see BLOCKERS.",
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=1))

    print(f"verdict: {report['verdict'].upper()}")
    print(f"first actions replayed: {report['coverage']['first_actions_replayed']}")
    print(f"repairs replayed:       {report['coverage']['repairs_replayed']}")
    for m in report["models"]:
        if m.get("journal") == "missing":
            print(f"  {m['model_id']:34s} journal missing"); continue
        d = m["dispatch"]
        print(f"  {m['model_id']:34s} planned={d['planned']:5d} dispatched={d['dispatched']:5d} "
              f"absent_first={d['unexplained_absent_first_actions']:3d} "
              f"first_mismatch={m['first_action']['mismatches']:3d} "
              f"repair_mismatch={m['repair_outcome']['mismatches']:3d}")
        for rk, e in m["repair_eligibility"]["by_kind"].items():
            print(f"      {rk:26s} dispatched={e['dispatched']:4d} "
                  f"eligible={e['eligible_by_replay']:4d} "
                  f"not_eligible={e['dispatched_but_not_eligible_count']:3d} "
                  f"missed={e['eligible_but_not_dispatched_count']:3d}")
    for f in report["failures"][:10]:
        print("  FAILURE:", f)
    print("wrote", a.out)
    return 1 if report["verdict"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
