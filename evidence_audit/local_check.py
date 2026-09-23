"""Bounded, single-process local checks; never launches a model or network service itself."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import signal
import subprocess
import time
from pathlib import Path


def tree_rss(pid):
    rows = subprocess.check_output(["ps", "-axo", "pid=,ppid=,rss="], text=True)
    entries = [tuple(map(int, line.split())) for line in rows.splitlines() if line.strip()]
    descendants = {pid}
    while True:
        new = descendants | {p for p, parent, _ in entries if parent in descendants}
        if new == descendants:
            break
        descendants = new
    return sum(rss * 1024 for p, _, rss in entries if p in descendants)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--label", required=True)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command or not 0 < a.timeout <= 600 or Path(a.label).name != a.label:
        ap.error("command, simple label and timeout in 1..600 required")
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / "supervisor.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with (a.out / f"{a.label}.log").open("x") as log:
            env = dict(os.environ)
            for key in (
                "OMP_NUM_THREADS",
                "OPENBLAS_NUM_THREADS",
                "MKL_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS",
                "NUMEXPR_NUM_THREADS",
                "BLIS_NUM_THREADS",
            ):
                env[key] = "1"
            start = time.monotonic()
            child = subprocess.Popen(
                command, stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True
            )
            peak, status = 0, "completed"
            try:
                while child.poll() is None:
                    peak = max(peak, tree_rss(child.pid))
                    if peak > 2 * 1024**3 or time.monotonic() - start > a.timeout:
                        status = "resource_limit"
                        os.killpg(child.pid, signal.SIGKILL)
                        break
                    time.sleep(0.25)
            except BaseException:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
                raise
            code = child.wait()
            receipt = dict(
                label=a.label,
                command=command,
                cwd=os.getcwd(),
                status=status,
                returncode=code,
                seconds=time.monotonic() - start,
                peak_tree_rss_bytes=peak,
                timeout_seconds=a.timeout,
                rss_limit_bytes=2 * 1024**3,
                numerical_threads=1,
            )
            with (a.out / "resources.jsonl").open("a") as ledger:
                ledger.write(json.dumps(receipt) + "\n")
            print(json.dumps(receipt))
            return 0 if status == "completed" and code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
