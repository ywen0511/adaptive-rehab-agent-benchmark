"""Bounded offline upload preparation; no model, GPU, upload or credential operations."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import resource
import runpy
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/delivery_20260911"
THREADS = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
)


def portable(payload):
    from rehab_benchmark.delivery import verify

    verify(payload)
    base = ROOT / ".handoff_checks" / ("delivery_" + uuid.uuid4().hex[:12])
    checkout = base / "checkout"
    shutil.copytree(payload / "github", checkout)
    executable = shutil.which("uv")
    if not executable:
        raise ValueError("Put isolated uv on PATH; no installation attempted")
    receipt = {
        "checkout": checkout.relative_to(ROOT).as_posix(),
        "checks": [],
        "limitations": "same Mac/interpreter/public package cache; no remote retrieval",
    }

    def command(name, args, expected=0):
        result = subprocess.run(args, cwd=base, capture_output=True, text=True, timeout=90)
        log = base / f"{name}.log"
        log.write_text(result.stdout + result.stderr)
        receipt["checks"].append(
            {"name": name, "returncode": result.returncode, "log": log.relative_to(ROOT).as_posix()}
        )
        if (result.returncode == 0) != (expected == 0):
            raise ValueError(f"Portable {name} failed; retained log")
        return result.stdout + result.stderr

    try:
        command(
            "install",
            [
                executable,
                "sync",
                "--project",
                str(checkout),
                "--offline",
                "--locked",
                "--all-groups",
                "--python",
                sys.executable,
            ],
        )
        python = str(checkout / ".venv/bin/python")
        command(
            "import",
            [
                python,
                "-I",
                "-c",
                "import sys; from pathlib import Path; "
                "from rehab_benchmark.data import ROOT; "
                "assert ROOT == Path(sys.argv[1]); "
                "assert Path(sys.prefix) == ROOT / '.venv'; print(ROOT)",
                str(checkout),
            ],
        )
        output = command(
            "missing_inputs", [python, "-I", str(checkout / "scripts/verify_bundle.py")], 1
        )
        if "BUNDLE VERIFICATION FAILED" not in output:
            raise ValueError("Missing-input check did not reach expected guard")
        output = command(
            "missing_revision",
            [
                python,
                "-I",
                "-c",
                "import json, runpy, sys; from pathlib import Path; "
                "root=Path(sys.argv[1]); "
                "ns=runpy.run_path(str(root / 'scripts/fetch_inputs.py')); "
                "config=json.loads((root / 'configs/remotes.json').read_text()); "
                "config['hugging_face']['input_dataset']['revision']=None; "
                "ns['input_destination'](config)",
                str(checkout),
            ],
            1,
        )
        if "immutable 40-character" not in output:
            raise ValueError("Unpinned revision did not stop before credential lookup")
        command("status", [python, "-I", str(checkout / "scripts/prepare_delivery.py"), "status"])
        command(
            "synthetic",
            [python, "-I", str(checkout / "scripts/pilot_offline.py"), "run", "--child"],
        )
        copied_run = next((checkout / "outputs/runs").glob("*_pilot_offline_*"))
        original = ROOT / "outputs/runs/20260911T191144_pilot_offline_b3439eff"
        compared = []
        for name in (
            "probes.jsonl",
            "trajectories.jsonl",
            "raw_events.jsonl",
            "metrics.json",
            "worlds.json",
            "fake_accounting.json",
            "request_plan.json",
        ):
            from rehab_benchmark.data import sha256

            if sha256(copied_run / name) != sha256(original / name):
                raise ValueError(f"Copied scientific artifact differs: {name}")
            compared.append(name)
        runtime_run = checkout / "outputs/runs/portable_runtime_fixture_v1"
        command(
            "runtime_demo",
            [
                python,
                "-I",
                str(checkout / "scripts/runtime_workflow.py"),
                "demo",
                "--run-dir",
                str(runtime_run),
            ],
        )
        command(
            "runtime_replay",
            [
                python,
                "-I",
                str(checkout / "scripts/runtime_workflow.py"),
                "replay",
                "--run-dir",
                str(runtime_run),
            ],
        )
        receipt.update(status="passed", byte_identical_files=compared)
    except Exception:
        receipt["status"] = "failed"
        raise
    finally:
        (REPORT / f"portability_{base.name}.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def child(kind, path):
    def deny_network(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.bind"}:
            raise RuntimeError("Zero-cost preparation: network access forbidden")

    sys.addaudithook(deny_network)

    def monitor():
        while True:
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if rss / (1024**2 if sys.platform == "darwin" else 1024) > 1280:
                os._exit(137)
            time.sleep(0.1)

    threading.Thread(target=monitor, daemon=True).start()
    sys.path.insert(0, str(ROOT / "src"))
    from rehab_benchmark import delivery

    delivery.check_policy()
    if kind == "tests":
        sys.argv = [
            "pytest",
            "-q",
            str(ROOT / "tests"),
            "--basetemp",
            str(ROOT / ".handoff_checks" / ("delivery_tests_" + uuid.uuid4().hex[:12])),
        ]
        runpy.run_module("pytest", run_name="__main__")
    elif kind == "inputs":
        from rehab_benchmark.cli import verify

        verify()
    elif kind == "replay":
        from rehab_benchmark.pilot_offline import replay

        print(json.dumps(replay(path), indent=2))
    elif kind == "build":
        print(delivery.build())
    elif kind == "verify":
        print(json.dumps(delivery.verify(path), indent=2))
    elif kind == "portable":
        print(json.dumps(portable(path), indent=2))
    elif kind == "runtime-demo":
        from rehab_benchmark.runtime_workflow import demo

        print(demo(path))


def main():
    global REPORT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "kind",
        choices=[
            "status",
            "tests",
            "inputs",
            "replay",
            "build",
            "verify",
            "portable",
            "runtime-demo",
        ],
    )
    parser.add_argument("--path", type=Path)
    parser.add_argument("--seconds", type=int, default=120)
    parser.add_argument("--phase", choices=["delivery", "runtime"], default="delivery")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    REPORT = ROOT / f"reports/{args.phase}_20260911"
    if not 1 <= args.seconds <= 120 or (
        (args.kind in {"replay", "verify", "portable", "runtime-demo"}) != (args.path is not None)
    ):
        raise ValueError("Invalid timeout/path; maximum 120 seconds per command")
    if args.path is not None:
        args.path = args.path.resolve()
    if args.kind == "status":
        sys.path.insert(0, str(ROOT / "src"))
        from rehab_benchmark.delivery import readiness

        print(json.dumps(readiness(), indent=2))
        return
    if args.child:
        if os.environ.get("REHAB_DELIVERY_SUPERVISED") != "delivery_v1":
            raise ValueError("Use the supervisor")
        child(args.kind, args.path)
        return
    REPORT.mkdir(parents=True, exist_ok=True)
    with (REPORT / "resource.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger_path = REPORT / "resource_ledger.json"
        ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else []
        if (
            sum(r.get("elapsed_seconds", r["reserved_seconds"]) for r in ledger) + args.seconds
            > 600
        ):
            raise ValueError("Cumulative preparation cap exceeded; do not reset ledger")
        receipt = {
            "id": uuid.uuid4().hex,
            "kind": args.kind,
            "reserved_seconds": args.seconds,
            "status": "reserved",
            "child_rss_limit_mib": 1280,
        }
        ledger.append(receipt)
        ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
        env = dict(os.environ)
        env.update({name: "1" for name in THREADS})
        env.update(
            REHAB_DELIVERY_SUPERVISED="delivery_v1", REHAB_PILOT_OFFLINE_SUPERVISED="offline_v1"
        )
        command = [
            sys.executable,
            str(Path(__file__).resolve()),
            args.kind,
            "--child",
            "--phase",
            args.phase,
        ]
        if args.path:
            command += ["--path", str(args.path)]
        log = REPORT / f"{args.kind}_{receipt['id']}.log"
        started = time.monotonic()
        with log.open("x") as handle:
            process = subprocess.Popen(
                command,
                cwd=ROOT,
                env=env,
                stdout=handle,
                stderr=subprocess.STDOUT,
                start_new_session=True,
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
                ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
        print(json.dumps(receipt, indent=2))
        if process.returncode:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
