"""Offline-only supervised checks; independent 600-second ledger, never live calls."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import resource
import runpy
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/pilot_offline_20260911"
THREADS = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
)


def child(kind, run_dir):
    def deny_network(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.bind"}:
            raise RuntimeError("Offline pilot: network access forbidden")

    sys.addaudithook(deny_network)

    def monitor():
        while True:
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            mib = rss / (1024**2 if sys.platform == "darwin" else 1024)
            if mib > 1280:
                print("Offline pilot RSS limit exceeded", flush=True)
                os._exit(137)
            time.sleep(0.1)

    threading.Thread(target=monitor, daemon=True).start()
    sys.path.insert(0, str(ROOT / "src"))
    if kind == "verify":
        from rehab_benchmark.cli import verify

        verify()
    elif kind in {"tests", "targeted"}:
        sys.argv = [
            "pytest",
            "-q",
            str(ROOT / "tests") if kind == "tests" else str(ROOT / "tests/test_pilot_offline.py"),
            "--basetemp",
            str(ROOT / ".handoff_checks" / ("pilot_tests_" + uuid.uuid4().hex[:12])),
        ]
        runpy.run_module("pytest", run_name="__main__")
    else:
        from rehab_benchmark import pilot_offline

        if kind == "run":
            print(pilot_offline.run())
        elif kind == "replay":
            print(json.dumps(pilot_offline.replay(Path(run_dir)), indent=2))
        elif kind == "portable":
            print(json.dumps(pilot_offline.portable(), indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "kind", choices=["verify", "targeted", "tests", "run", "replay", "portable"]
    )
    parser.add_argument("--seconds", type=int, default=120)
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600 or (args.kind == "replay") != (args.run_dir is not None):
        raise ValueError("Invalid timeout or replay path")
    if args.child:
        if os.environ.get("REHAB_PILOT_OFFLINE_SUPERVISED") != "offline_v1":
            raise ValueError("Use supervisor, not --child")
        child(args.kind, args.run_dir)
        return
    REPORT.mkdir(parents=True, exist_ok=True)
    with (REPORT / "resource.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = REPORT / "resource_ledger.json"
        ledger = json.loads(path.read_text()) if path.exists() else []
        if (
            sum(r.get("elapsed_seconds", r["reserved_seconds"]) for r in ledger) + args.seconds
            > 600
        ):
            raise ValueError("Offline cumulative 600-second budget exceeded; do not reset ledger")
        receipt = {
            "id": uuid.uuid4().hex,
            "kind": args.kind,
            "reserved_seconds": args.seconds,
            "status": "reserved",
            "child_rss_limit_mib": 1280,
        }
        ledger.append(receipt)
        path.write_text(json.dumps(ledger, indent=2) + "\n")
        for name in THREADS:
            os.environ[name] = "1"
        os.environ["REHAB_PILOT_OFFLINE_SUPERVISED"] = "offline_v1"
        command = [sys.executable, str(Path(__file__).resolve()), args.kind, "--child"]
        if args.run_dir:
            command += ["--run-dir", str(args.run_dir.resolve())]
        started = time.monotonic()
        log = REPORT / f"{args.kind}_{receipt['id']}.log"
        with log.open("w") as handle:
            process = subprocess.Popen(
                command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True
            )
            try:
                process.wait(timeout=args.seconds)
            except subprocess.TimeoutExpired:
                receipt["failure"] = "wall_timeout"
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                receipt.update(
                    elapsed_seconds=time.monotonic() - started,
                    returncode=process.returncode,
                    status="passed" if process.returncode == 0 else "failed",
                    peak_child_rss_mib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
                    / (1024**2 if sys.platform == "darwin" else 1024),
                    log=log.relative_to(ROOT).as_posix(),
                )
                path.write_text(json.dumps(ledger, indent=2) + "\n")
        print(json.dumps(receipt, indent=2))
        if process.returncode:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
