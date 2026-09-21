"""S4: reconcile request identifiers, attempts, replies and scored cells from the journals.

The reviewed audit asserted 20,736 distinct first model calls while its own replay covered 6,912.
Neither figure was derived from the journals directly. This module counts every quantity from the
durable journals and the frozen request plan, keeps failed and uncertain dispatches inside their
denominators, and reports the arithmetic that relates them.
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path


def journal_counts(path: Path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        cols = [d[1] for d in con.execute("PRAGMA table_info(calls)")]
        rows = [dict(zip(cols, r)) for r in con.execute("select * from calls")]
    finally:
        con.close()
    kinds = Counter()
    states = Counter()
    ids = set()
    for r in rows:
        rid = r["id"]
        ids.add(rid)
        states[r["state"]] += 1
        if rid.endswith("/first"):
            kinds["first"] += 1
        elif "/repair_" in rid:
            kinds["repair"] += 1
        else:
            kinds["other"] += 1
    return {"rows": len(rows), "distinct_ids": len(ids), "kinds": dict(kinds),
            "states": dict(states)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    rel = json.loads((a.run_dir / "release.json").read_text())
    models = sorted(rel["models"])

    per_model, totals = [], Counter()
    for m in models:
        safe = m.replace("/", "--")
        for stage in ("fixed", "dev"):
            p = a.run_dir / "journals" / f"{stage}_{safe}.sqlite"
            if not p.exists():
                continue
            c = journal_counts(p)
            per_model.append({"model_id": m, "stage": stage, **{k: v for k, v in c.items()
                                                                if k in ("rows", "distinct_ids")},
                              "first": c["kinds"].get("first", 0),
                              "repair": c["kinds"].get("repair", 0),
                              "other": c["kinds"].get("other", 0),
                              "response_saved": c["states"].get("response_saved", 0),
                              "non_saved_states": c["rows"] - c["states"].get("response_saved", 0)})
            if stage == "fixed":
                totals["fixed_rows"] += c["rows"]
                totals["fixed_first"] += c["kinds"].get("first", 0)
                totals["fixed_repair"] += c["kinds"].get("repair", 0)
                totals["fixed_saved"] += c["states"].get("response_saved", 0)
            else:
                totals["dev_rows"] += c["rows"]

    # closed-loop step files are separate measurements
    steps = sorted((a.run_dir / "steps").glob("*.jsonl")) if (a.run_dir / "steps").exists() else []
    closed_calls = 0
    for f in steps:
        with open(f) as fh:
            closed_calls += sum(1 for _ in fh)

    # scored cells from the per-record table
    cells = set()
    recs = set()
    patients = set()
    with open(a.records) as fh:
        n_rows = 0
        for r in csv.DictReader(fh):
            n_rows += 1
            cells.add((r["model_id"], r["condition"], r["protocol"], r["default"], r["agent"],
                       r["view"]))
            recs.add(int(r["record"]))
            patients.add(r["patient_cluster"])

    summary = {
        "models": len(models),
        "fixed_history": {
            "journal_rows_total": totals["fixed_rows"],
            "first_action_requests": totals["fixed_first"],
            "repair_requests": totals["fixed_repair"],
            "responses_saved": totals["fixed_saved"],
            "not_saved": totals["fixed_rows"] - totals["fixed_saved"],
        },
        "development_gate": {"journal_rows_total": totals["dev_rows"]},
        "closed_loop": {"step_files": len(steps), "logged_steps": closed_calls},
        "scoring": {
            "per_record_rows": n_rows,
            "scored_cells": len(cells),
            "distinct_records": len(recs),
            "distinct_patients": len(patients),
        },
        "arithmetic": {
            "first_actions_expected":
                "9 models x 3 conditions x 2 agents x 2 views x 64 records = 6,912",
            "per_record_row_expansion":
                "6,912 first actions x 3 protocols x 4 defaults = 82,944 scored rows",
            "note": ("The reviewed audit reported 20,736 distinct first calls. That figure "
                     "multiplied the 6,912 first actions by the three protocols, which reuse the "
                     "same stored first reply rather than issuing new calls. The journal count "
                     "below is authoritative."),
        },
    }
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "call_reconciliation.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_model[0].keys()))
        w.writeheader(); w.writerows(per_model)
    (a.out / "call_reconciliation.json").write_text(json.dumps(summary, indent=1, sort_keys=True))
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
