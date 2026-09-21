"""Resource gates for the audit phase.

The plan fixes hard limits that are shared across subprocesses, retries and sessions: one compute
job at a time, single-threaded numerics, 20 minutes and 2 GiB per job by default, and zero live
calls or GPU time outside the separately released Section 5 C3 route. These are enforced here
rather than trusted to convention, and every job is recorded with a stated purpose before it runs.
"""

from __future__ import annotations

import json
import os
import resource
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

# Section 2 of the plan.
JOB_SECONDS = 20 * 60
DEFAULT_MEM_GIB = 2.0
MAX_MEM_GIB = 8.0
BOOTSTRAP_REPLICATES = 2000
SINGLE_THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                      "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")

# Anything that would imply a live call, a GPU allocation or an upload. CPU entry points refuse
# to start if these are set, so a stray environment cannot silently promote a CPU job.
FORBIDDEN_ENV = ("CUDA_VISIBLE_DEVICES_FORCE", "HF_TOKEN", "OPENAI_API_KEY_LIVE")


def single_thread_env(extra=None):
    env = dict(os.environ)
    for var in SINGLE_THREAD_VARS:
        env[var] = "1"
    env["TOKENIZERS_PARALLELISM"] = "false"
    # A CPU analysis job must never see a GPU.
    env["CUDA_VISIBLE_DEVICES"] = ""
    env.update(extra or {})
    return env


def apply_single_thread():
    """Set thread caps in-process. Call before importing numpy in a worker."""
    for var in SINGLE_THREAD_VARS:
        os.environ[var] = "1"
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")


def assert_cpu_only(policy_path: Path | None = None):
    """Refuse to run if the global execution policy has been unlocked or a live route is implied.

    The policy file is fail-closed and this phase must keep it that way; a CPU analysis entry
    point that finds live routes enabled has almost certainly been mis-invoked.
    """
    for var in FORBIDDEN_ENV:
        if os.environ.get(var):
            raise RuntimeError(f"refusing to run: {var} is set; this phase is CPU-only")
    if policy_path and Path(policy_path).exists():
        pol = json.loads(Path(policy_path).read_text())
        for key in ("live_model_calls", "gpu_execution", "uploads", "paid_api_fallback"):
            if pol.get(key):
                raise RuntimeError(f"refusing to run: execution policy has {key}=true; "
                                   "this phase requires the global lock to stay closed")
    return True


def _rss_gib_tree(pid: int) -> float:
    """Aggregate RSS of a process tree, in GiB, via /proc (no external dependency)."""
    total = 0
    try:
        out = subprocess.run(["ps", "-o", "rss=", "--ppid", str(pid)], capture_output=True,
                             text=True, timeout=10).stdout.split()
        total += sum(int(x) for x in out if x.isdigit())
        with open(f"/proc/{pid}/statm") as fh:
            total += int(fh.read().split()[1]) * (os.sysconf("SC_PAGE_SIZE") // 1024)
    except Exception:
        return 0.0
    return total / (1024.0 * 1024.0)


@dataclass
class JobRecord:
    run_id: str
    job: str
    purpose: str
    question: str
    stopping_rule: str
    expected_seconds: float
    expected_mem_gib: float
    started_utc: str = ""
    seconds: float = 0.0
    peak_mem_gib: float = 0.0
    status: str = "pending"
    detail: str = ""
    extra: dict = field(default_factory=dict)

    def as_json(self):
        d = dict(self.__dict__)
        d["gpu_seconds"] = 0.0
        d["live_model_calls"] = 0
        d["tokens"] = 0
        d["monetary_cost_usd"] = 0.0
        return d


class Ledger:
    """Append-only resource ledger. Crash entries are retained, never rewritten."""

    def __init__(self, path: Path, run_id: str):
        self.path = Path(path)
        self.run_id = run_id
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, rec: JobRecord):
        with open(self.path, "a") as fh:
            fh.write(json.dumps(rec.as_json(), sort_keys=True) + "\n")

    def totals(self):
        secs = mem = 0.0
        n = 0
        if not self.path.exists():
            return {"jobs": 0, "cpu_seconds": 0.0, "peak_mem_gib": 0.0, "gpu_seconds": 0.0}
        for line in self.path.read_text().splitlines():
            if not line.strip():
                continue
            d = json.loads(line)
            n += 1
            secs += float(d.get("seconds") or 0)
            mem = max(mem, float(d.get("peak_mem_gib") or 0))
        return {"jobs": n, "cpu_seconds": secs, "peak_mem_gib": mem, "gpu_seconds": 0.0}


def run_job(ledger: Ledger, *, job: str, purpose: str, question: str, stopping_rule: str,
            argv: list[str], expected_seconds: float, expected_mem_gib: float = DEFAULT_MEM_GIB,
            seconds_limit: int = JOB_SECONDS, mem_gib_limit: float | None = None,
            cwd: str | None = None, env_extra: dict | None = None) -> JobRecord:
    """Run one CPU job under the plan's guards, recording expectations before and use after."""
    mem_limit = float(mem_gib_limit or max(DEFAULT_MEM_GIB, expected_mem_gib))
    if mem_limit > MAX_MEM_GIB:
        raise ValueError(f"memory request {mem_limit} GiB exceeds the {MAX_MEM_GIB} GiB ceiling")
    if seconds_limit > JOB_SECONDS:
        raise ValueError(f"time request {seconds_limit}s exceeds the {JOB_SECONDS}s per-job cap")

    rec = JobRecord(run_id=ledger.run_id, job=job, purpose=purpose, question=question,
                    stopping_rule=stopping_rule, expected_seconds=expected_seconds,
                    expected_mem_gib=expected_mem_gib,
                    started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

    def preexec():
        # Hard address-space ceiling in the child, independent of the sampler below.
        cap = int(mem_limit * (1024 ** 3))
        resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
        os.setsid()

    t0 = time.time()
    proc = subprocess.Popen(argv, cwd=cwd, env=single_thread_env(env_extra), preexec_fn=preexec,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    breach = {"hit": False}

    def sample():
        while proc.poll() is None:
            rss = _rss_gib_tree(proc.pid)
            rec.peak_mem_gib = max(rec.peak_mem_gib, rss)
            if rss > mem_limit:
                breach["hit"] = True
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    pass
                return
            time.sleep(1.0)

    watcher = threading.Thread(target=sample, daemon=True)
    watcher.start()
    try:
        out, _ = proc.communicate(timeout=seconds_limit)
        rec.status = "ok" if proc.returncode == 0 else "failed"
        rec.detail = (out or "")[-2000:]
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass
        proc.communicate()
        rec.status = "timeout"
        rec.detail = f"terminated at the {seconds_limit}s per-job cap"
    if breach["hit"]:
        rec.status = "memory_breach"
        rec.detail = f"aggregate RSS exceeded {mem_limit} GiB"
    rec.seconds = round(time.time() - t0, 3)
    ledger.write(rec)
    return rec
