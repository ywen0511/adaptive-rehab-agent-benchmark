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
from evidence_audit.guards import apply_single_thread, assert_cpu_only


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--records", type=Path, default=None)
    ap.add_argument("--production-summary", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fixture", action="store_true")
    ap.add_argument("--replicates", type=int, default=2000)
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
    out["rank_flips"] = rank_flips.analyse(records, a.out, replicates=min(a.replicates, 200)
                                           if a.fixture else a.replicates)
    out["selection"] = selection.analyse(records, a.out, replicates=min(a.replicates, 200)
                                         if a.fixture else a.replicates)
    if a.production_summary:
        out["source_accounting"] = source_accounting.analyse(records, a.production_summary, a.out)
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
