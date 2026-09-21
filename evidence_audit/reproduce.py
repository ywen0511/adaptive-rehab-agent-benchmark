"""CPU-only reproduce/replay entry point for the evidence audit.

Runs the whole analysis path against either the recorded run or the synthetic fixture. It is
fail-closed: it refuses to start if the global execution policy has been unlocked or if a live-call
environment variable is present, and it never starts a server, a GPU job or an upload.

    python -m evidence_audit.reproduce --repo <repo> --run-id <id> --records <csv> --out <dir>
    python -m evidence_audit.reproduce --repo <repo> --run-id demo --fixture --out <dir>

With --fixture the outputs are SOFTWARE VALIDATION ONLY and are labelled as such.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from evidence_audit import fixture
from evidence_audit.guards import (Ledger, apply_single_thread, assert_cpu_only,
                                   supervise)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--records", type=Path, default=None)
    ap.add_argument("--production-summary", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fixture", action="store_true")
    ap.add_argument("--replicates", type=int, default=2000)
    ap.add_argument("--seconds-limit", type=int, default=1200)
    ap.add_argument("--mem-gib-limit", type=float, default=4.0)
    ap.add_argument("--no-reserve", action="store_true",
                    help="skip the single-job reservation (tests only)")
    a = ap.parse_args(argv)

    apply_single_thread()
    assert_cpu_only(a.repo / "configs" / "execution_policy.json")

    from evidence_audit import rank_flips, selection, source_accounting

    tmp = None
    records = a.records
    if a.fixture:
        tmp = Path(tempfile.mkdtemp(prefix="evidence_audit_fixture_"))
        # One coherent panel: every model carries the same default set, which is what the
        # contrast analysis requires. The selection panel is exercised separately by the tests.
        records = fixture.write(fixture.two_default_panel(), tmp / "fixture_records.csv")
    if records is None:
        ap.error("--records is required unless --fixture is given")

    a.out.mkdir(parents=True, exist_ok=True)
    out = {"run_id": a.run_id, "mode": "fixture" if a.fixture else "recorded_run"}
    reps = min(a.replicates, 200) if a.fixture else a.replicates

    # This entry point does the analysis in its own process, so it must supervise itself: without
    # this it ran with no time cap, no memory cap, no single-job reservation and no ledger entry,
    # while the phase claimed all four. `supervise` writes a ledger record whatever the outcome.
    ledger = Ledger(a.repo / "reports" / "evidence_audit" / a.run_id / "RESOURCE_LEDGER.jsonl",
                    a.run_id)
    with supervise(ledger, job="reproduce", reserve=not a.no_reserve,
                   purpose="rerun the full audit analysis path end to end",
                   question="do the recorded analyses reproduce from the inputs and code alone?",
                   stopping_rule="single pass over the given records; no retry on an unexpected "
                                 "result",
                   expected_seconds=float(a.seconds_limit) / 2,
                   expected_mem_gib=a.mem_gib_limit,
                   seconds_limit=a.seconds_limit, mem_gib_limit=a.mem_gib_limit):
        out["rank_flips"] = rank_flips.analyse(records, a.out, replicates=reps)
        out["selection"] = selection.analyse(records, a.out, replicates=reps)
        if a.production_summary:
            out["source_accounting"] = source_accounting.analyse(records, a.production_summary,
                                                                 a.out)
    if a.fixture:
        out["disclaimer"] = ("FIXTURE RUN: SOFTWARE VALIDATION ONLY. These outputs exercise the "
                             "analysis path on a synthetic panel and are not research findings.")
    (a.out / "reproduce_summary.json").write_text(json.dumps(out, indent=1, sort_keys=True,
                                                            default=str))
    print(json.dumps({k: v for k, v in out.items() if k in ("run_id", "mode", "disclaimer")},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
