"""CLI wrapper that runs one audit analysis under the plan's resource guards and ledgers it.

Every compute job in this phase goes through here so that its purpose, question, stopping rule and
expected cost are recorded before it starts, and its actual wall time and peak RSS afterwards.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from evidence_audit.guards import Ledger, assert_cpu_only, run_job


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--job", required=True)
    ap.add_argument("--purpose", required=True)
    ap.add_argument("--question", required=True)
    ap.add_argument("--stopping-rule", required=True)
    ap.add_argument("--expected-seconds", type=float, required=True)
    ap.add_argument("--expected-mem-gib", type=float, default=2.0)
    ap.add_argument("--seconds-limit", type=int, default=1200)
    ap.add_argument("--mem-gib-limit", type=float, default=None)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.error("a command is required after --")
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd

    assert_cpu_only(a.repo / "configs" / "execution_policy.json")
    ledger = Ledger(a.repo / "reports" / "evidence_audit" / a.run_id / "RESOURCE_LEDGER.jsonl",
                    a.run_id)
    rec = run_job(ledger, job=a.job, purpose=a.purpose, question=a.question,
                  stopping_rule=a.stopping_rule, argv=cmd,
                  expected_seconds=a.expected_seconds, expected_mem_gib=a.expected_mem_gib,
                  seconds_limit=a.seconds_limit, mem_gib_limit=a.mem_gib_limit, cwd=str(a.repo))
    print(json.dumps({"job": rec.job, "status": rec.status, "seconds": rec.seconds,
                      "peak_mem_gib": round(rec.peak_mem_gib, 3)}))
    if rec.detail:
        print(rec.detail[-1500:])
    return 0 if rec.status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
