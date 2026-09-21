"""B3: independent replay of stored requests and replies.

The aggregate CSVs cannot establish that the per-record columns were derived correctly from what
the models actually returned. This module goes back to the durable journals, re-parses each stored
raw reply with the harness's own interface, re-derives first-action validity and the failure
taxonomy, and compares them against `fixed_records.restricted.csv`. It deliberately does not import
`harness_attr.score`; only the parsing layer under audit is reused, because that layer *is* the
object being checked.

Restricted material (prompts, raw replies) stays in private staging. Only counts, agreement rates
and taxonomy histograms are written to the reviewable report.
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


def journal_rows(path: Path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        cols = [d[1] for d in con.execute("PRAGMA table_info(calls)")]
        for row in con.execute("select * from calls"):
            yield dict(zip(cols, row))
    finally:
        con.close()


def replay(run_dir: Path, records_csv: Path, out_dir: Path, models=None, restricted_dir=None):
    records = json.loads((run_dir / "records.restricted.json").read_text())
    by_index = {int(r["index"]): r for r in records}

    stored = {}
    with open(records_csv) as fh:
        for r in csv.DictReader(fh):
            if r["protocol"] != "no_repair" or r["default"] != "uniform":
                continue  # first-action validity does not depend on protocol or default
            stored[(r["model_id"], r["condition"], r["agent"], r["view"], int(r["record"]))] = (
                int(r["first_valid"]), r["first_taxonomy"])

    rel = json.loads((run_dir / "release.json").read_text())
    all_models = sorted(rel["models"])
    targets = models or all_models

    per_model, mismatches = [], []
    tax_hist = Counter()
    for model in targets:
        jpath = run_dir / "journals" / f"fixed_{safe(model)}.sqlite"
        if not jpath.exists():
            per_model.append({"model_id": model, "journal": "missing", "compared": 0})
            continue
        compared = agree_valid = agree_tax = 0
        missing_stored = 0
        for row in journal_rows(jpath):
            rid = row["id"]
            if not rid.startswith("f/") or not rid.endswith("/first"):
                continue
            if row["state"] != "response_saved":
                continue
            _, condition, idx, agent, view, _ = rid.split("/")
            key = (model, condition, agent, view, int(idx))
            if key not in stored:
                missing_stored += 1
                continue
            rec = by_index.get(int(idx))
            if rec is None:
                missing_stored += 1
                continue
            record = ix.record_from_json(rec["record"])
            reply = row["reply"]
            c = committed(json.loads(reply) if isinstance(reply, str) else reply)
            tax = ix.taxonomy(record, c)
            valid = int(tax is None)
            tax_hist[tax or "valid"] += 1
            sv, st = stored[key]
            compared += 1
            agree_valid += int(valid == sv)
            agree_tax += int((tax or "valid") == st)
            if valid != sv or (tax or "valid") != st:
                mismatches.append({"model_id": model, "condition": condition, "agent": agent,
                                   "view": view, "record": int(idx),
                                   "replayed_valid": valid, "stored_valid": sv,
                                   "replayed_taxonomy": tax or "valid", "stored_taxonomy": st})
        per_model.append({"model_id": model, "journal": "present", "compared": compared,
                          "validity_agreement": (agree_valid / compared) if compared else None,
                          "taxonomy_agreement": (agree_tax / compared) if compared else None,
                          "journal_rows_without_stored_record": missing_stored})

    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "replay_by_model.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_model[0].keys()))
        w.writeheader(); w.writerows(per_model)

    total = sum(m["compared"] for m in per_model)
    summary = {
        "models_targeted": len(targets),
        "journals_present": sum(1 for m in per_model if m["journal"] == "present"),
        "first_actions_replayed": total,
        "validity_agreement_min": min([m["validity_agreement"] for m in per_model
                                       if m.get("validity_agreement") is not None], default=None),
        "taxonomy_agreement_min": min([m["taxonomy_agreement"] for m in per_model
                                       if m.get("taxonomy_agreement") is not None], default=None),
        "mismatches": len(mismatches),
        "replayed_taxonomy_histogram": dict(sorted(tax_hist.items())),
        "coverage_note": ("Replay covers stored first actions in the fixed-history journals. "
                          "Repair turns and closed-loop trajectories are not replayed here."),
    }
    (out_dir / "replay_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True))
    if mismatches and restricted_dir:
        Path(restricted_dir).mkdir(parents=True, exist_ok=True)
        (Path(restricted_dir) / "replay_mismatches.json").write_text(json.dumps(mismatches, indent=1))
    print(json.dumps(summary, indent=1, sort_keys=True))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--restricted-dir", type=Path, default=None)
    ap.add_argument("--models", nargs="*", default=None)
    a = ap.parse_args(argv)
    replay(a.run_dir, a.records, a.out, a.models, a.restricted_dir)


if __name__ == "__main__":
    main()
