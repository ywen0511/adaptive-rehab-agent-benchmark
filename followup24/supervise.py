"""Cooperative CPU supervisor for followup24_v1 (plan section 2).

One compute child at a time, single-threaded numerical libraries, <=1800 s per command,
<=2 GiB process-tree RSS, and a 4-hour cumulative append-only ledger. Interrupted or
unfinished reservations count in full. Not an OS sandbox.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

TOTAL_SECONDS = 4 * 3600
PER_COMMAND = 1800
FINAL_RESERVE = 45 * 60
RSS_LIMIT = 2 * 1024**3
THREAD_VARS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
               "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def used_seconds(events):
    started = {e["id"]: e for e in events if e["event"] == "start"}
    done = {e["id"]: e for e in events if e["event"] == "end"}
    return sum(done[i]["seconds"] if i in done else s["timeout"] for i, s in started.items())


def tree_rss(root):
    children = {}
    for entry in os.listdir("/proc"):
        if entry.isdigit():
            try:
                fields = Path(f"/proc/{entry}/stat").read_text().rsplit(")", 1)[1].split()
                children.setdefault(int(fields[1]), []).append(int(entry))
            except (OSError, IndexError):
                pass
    total, stack = 0, [root]
    while stack:
        pid = stack.pop()
        stack.extend(children.get(pid, []))
        try:
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1]) * 1024
        except OSError:
            pass
    return total


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--label", required=True)
    parser.add_argument("--timeout", type=int, default=PER_COMMAND)
    parser.add_argument("--final-validation", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command or not 0 < args.timeout <= PER_COMMAND:
        raise SystemExit("command and 0 < timeout <= 1800 required")
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(args.ledger, "a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.seek(0)
        events = [json.loads(line) for line in handle if line.strip()]
        if any(e["event"] == "start" and e["id"] not in {d["id"] for d in events if d["event"] == "end"}
               for e in events):
            raise SystemExit("another supervised command is unfinished; one compute process at a time")
        used = used_seconds(events)
        limit = TOTAL_SECONDS if args.final_validation else TOTAL_SECONDS - FINAL_RESERVE
        if used + args.timeout > limit:
            raise SystemExit(f"CPU budget refused: used {used}s + reserve {args.timeout}s > {limit}s")
        run_id = f"{len(events):04d}_{args.label}"
        handle.write(json.dumps({"event": "start", "id": run_id, "label": args.label, "utc": now(),
                                 "timeout": args.timeout, "command": command,
                                 "cwd": os.getcwd()}, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    env = dict(os.environ, **{k: "1" for k in THREAD_VARS})
    start, peak, status = time.monotonic(), 0, "completed"
    child = subprocess.Popen(command, env=env, start_new_session=True)
    try:
        while child.poll() is None:
            peak = max(peak, tree_rss(child.pid))
            if peak > RSS_LIMIT:
                status = "killed_rss_limit"
                os.killpg(child.pid, signal.SIGKILL)
            elif time.monotonic() - start > args.timeout:
                status = "killed_timeout"
                os.killpg(child.pid, signal.SIGKILL)
            time.sleep(0.5)
    except KeyboardInterrupt:
        status = "interrupted"
        os.killpg(child.pid, signal.SIGKILL)
    child.wait()
    seconds = time.monotonic() - start
    record = {"event": "end", "id": run_id, "utc": now(), "status": status,
              "seconds": round(seconds if status == "completed" else max(seconds, args.timeout if status == "interrupted" else seconds), 1),
              "returncode": child.returncode, "peak_rss_mib": round(peak / 1024**2, 1)}
    with open(args.ledger, "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.write(json.dumps(record, sort_keys=True) + "\n")
    print(json.dumps(record), file=sys.stderr)
    return 0 if status == "completed" and child.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
