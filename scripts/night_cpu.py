"""Single-process, cumulative-budget supervisor for the authorized night CPU checks."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import resource
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/night_20260911"
MODULES = {
    "atlas": "night_atlas",
    "priors": "night_priors",
    "language": "night_language",
    "decomposition": "night_decomposition",
    "acceptance": "night_acceptance",
    "portability": "night_portability",
    "replay": "night_replay",
    "summary": "night_summary",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=MODULES)
    parser.add_argument("--seconds", type=int, default=600)
    parser.add_argument("--run-dir", type=Path)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600:
        raise ValueError("Individual authorized limit is 1..600 seconds")
    if (args.kind == "replay") != (args.run_dir is not None):
        raise ValueError("--run-dir is required only for replay")
    REPORT.mkdir(parents=True, exist_ok=True)
    with (REPORT / "resource.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger_path = REPORT / "resource_ledger.json"
        ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else []
        consumed = sum(r.get("elapsed_seconds", r["reserved_seconds"]) for r in ledger)
        if consumed + args.seconds > 3600:
            raise ValueError("Cumulative night authorization would exceed 3,600 seconds")
        receipt = {
            "id": uuid.uuid4().hex,
            "kind": args.kind,
            "reserved_seconds": args.seconds,
            "status": "reserved",
            "memory_limit_mib": 2048,
        }
        ledger.append(receipt)
        ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
        env = dict(os.environ)
        for name in (
            "OPENBLAS_NUM_THREADS",
            "OMP_NUM_THREADS",
            "MKL_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS",
            "NUMEXPR_NUM_THREADS",
            "BLIS_NUM_THREADS",
        ):
            env[name] = "1"
        env["REHAB_NIGHT_SUPERVISED"] = "night_20260911_v1"
        if args.run_dir:
            env["REHAB_NIGHT_RUN_DIR"] = str(args.run_dir.resolve())
        log_path = REPORT / f"{args.kind}_{receipt['id']}.log"
        started, reason = time.monotonic(), None
        with log_path.open("w") as log:
            process = subprocess.Popen(
                [sys.executable, "-m", f"rehab_benchmark.{MODULES[args.kind]}"],
                cwd=ROOT,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            try:
                while process.poll() is None:
                    # No compute children are permitted; provenance's brief git child is tiny.
                    # The child's passive getrusage guard checks RSS every .1 seconds.
                    # The local sandbox denies ps; unavailable sampling is not zero use.
                    if time.monotonic() - started > args.seconds:
                        reason = "Experiment wall timeout"
                    if reason:
                        os.killpg(process.pid, signal.SIGKILL)
                        break
                    time.sleep(0.25)
                process.wait()
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                receipt.update(
                    elapsed_seconds=time.monotonic() - started,
                    peak_rss_mib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
                    / (1024**2 if sys.platform == "darwin" else 1024),
                    returncode=process.returncode,
                    failure=reason,
                    status="passed" if process.returncode == 0 else "failed",
                    log=log_path.relative_to(ROOT).as_posix(),
                )
                ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
        print(json.dumps(receipt, indent=2))
        if process.returncode != 0:
            raise SystemExit(process.returncode or 1)


if __name__ == "__main__":
    main()
