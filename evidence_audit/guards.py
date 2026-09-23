"""Resource gates for the audit phase.

The plan fixes hard limits that are shared across subprocesses, retries and sessions: one compute
job at a time, single-threaded numerics, 20 minutes and 2 GiB per job by default, and zero live
calls or GPU time outside the separately released Section 5 C3 route. These are enforced here
rather than trusted to convention, and every job is recorded with a stated purpose before it runs.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import resource
import signal
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

# Section 2 of the plan.
JOB_SECONDS = 20 * 60
DEFAULT_MEM_GIB = 2.0
MAX_MEM_GIB = 8.0
BOOTSTRAP_REPLICATES = 2000
SINGLE_THREAD_VARS = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)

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
    """Set thread caps in-process. Call before importing numpy in a worker.

    CUDA_VISIBLE_DEVICES is assigned, not defaulted. `setdefault` leaves an inherited value in
    place, so a CPU analysis job launched from a shell that already exported CUDA_VISIBLE_DEVICES=0
    -- which is exactly what an LSF GPU job does to its children -- would still see the GPU. The
    guard has to win over the inherited environment or it is not a guard.
    """
    for var in SINGLE_THREAD_VARS:
        os.environ[var] = "1"
    os.environ["CUDA_VISIBLE_DEVICES"] = ""


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "configs" / "execution_policy.json"


def assert_cpu_only(policy_path: Path | None = None):
    """Refuse to run if the global execution policy has been unlocked or a live route is implied.

    Fail-closed in both directions. The previous version checked the policy only when a path was
    supplied AND the file existed, so `assert_cpu_only()` with no argument, or with a path that had
    been renamed or deleted, passed unconditionally -- the guard was strongest when the policy was
    present and absent exactly when it went missing. Now the file must exist and must parse; if it
    does not, the job does not run.
    """
    for var in FORBIDDEN_ENV:
        if os.environ.get(var):
            raise RuntimeError(f"refusing to run: {var} is set; this phase is CPU-only")
    path = Path(policy_path) if policy_path else DEFAULT_POLICY_PATH
    if not path.exists():
        raise RuntimeError(
            f"refusing to run: execution policy not found at {path}; the lock must "
            "be present and readable, not merely un-contradicted"
        )
    try:
        pol = json.loads(path.read_text())
    except Exception as exc:
        raise RuntimeError(f"refusing to run: execution policy at {path} is unreadable: {exc}")
    if True:
        for key in ("live_model_calls", "gpu_execution", "uploads", "paid_api_fallback"):
            if pol.get(key):
                raise RuntimeError(
                    f"refusing to run: execution policy has {key}=true; "
                    "this phase requires the global lock to stay closed"
                )
    return True


def _descendants(pid: int, children: dict) -> list:
    """Every descendant of pid, breadth first, cycle-safe."""
    seen, out, queue = {pid}, [], list(children.get(pid, ()))
    while queue:
        p = queue.pop()
        if p in seen:
            continue
        seen.add(p)
        out.append(p)
        queue.extend(children.get(p, ()))
    return out


def _rss_gib_tree(pid: int) -> float:
    """Aggregate RSS of a whole process TREE, in GiB.

    `ps --ppid <pid>` lists only direct children, so a worker that forks its own pool -- which is
    precisely how the evaluator runs, and the only case where the memory cap matters -- was
    invisible to the sampler and its memory went uncounted. The full descendant set is walked here
    instead.
    """
    total = 0
    try:
        out = subprocess.run(
            ["ps", "-eo", "pid=,ppid=,rss="], capture_output=True, text=True, timeout=10, check=True
        ).stdout
        children, rss = {}, {}
        for line in out.splitlines():
            parts = line.split()
            if len(parts) != 3 or not all(x.lstrip("-").isdigit() for x in parts):
                continue
            cpid, ppid, kb = (int(x) for x in parts)
            children.setdefault(ppid, []).append(cpid)
            rss[cpid] = kb
        total = rss.get(pid, 0) + sum(rss.get(p, 0) for p in _descendants(pid, children))
    except Exception as exc:
        raise RuntimeError("process-tree resource measurement unavailable") from exc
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


def run_job(
    ledger: Ledger,
    *,
    job: str,
    purpose: str,
    question: str,
    stopping_rule: str,
    argv: list[str],
    expected_seconds: float,
    expected_mem_gib: float = DEFAULT_MEM_GIB,
    seconds_limit: int = JOB_SECONDS,
    mem_gib_limit: float | None = None,
    cwd: str | None = None,
    env_extra: dict | None = None,
) -> JobRecord:
    """Run one CPU job under the plan's guards, recording expectations before and use after."""
    mem_limit = float(mem_gib_limit or max(DEFAULT_MEM_GIB, expected_mem_gib))
    if mem_limit > MAX_MEM_GIB:
        raise ValueError(f"memory request {mem_limit} GiB exceeds the {MAX_MEM_GIB} GiB ceiling")
    if seconds_limit > JOB_SECONDS:
        raise ValueError(f"time request {seconds_limit}s exceeds the {JOB_SECONDS}s per-job cap")

    rec = JobRecord(
        run_id=ledger.run_id,
        job=job,
        purpose=purpose,
        question=question,
        stopping_rule=stopping_rule,
        expected_seconds=expected_seconds,
        expected_mem_gib=expected_mem_gib,
        started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    )

    def preexec():
        # Hard address-space ceiling in the child, independent of the sampler below.
        cap = int(mem_limit * (1024**3))
        if sys.platform != "darwin":
            resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
        os.setsid()

    t0 = time.time()
    # One compute job at a time, shared with the in-process `supervise` path.
    slot = reservation(purpose=f"{job}: {purpose}")
    slot.__enter__()
    try:
        _rss_gib_tree(os.getpid())  # Fail before launching if monitoring is unavailable.
        proc = subprocess.Popen(
            argv,
            cwd=cwd,
            env=single_thread_env(env_extra),
            preexec_fn=preexec,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
    except BaseException as exc:
        slot.__exit__(None, None, None)
        rec.status, rec.detail = "failed", f"launch: {type(exc).__name__}"
        rec.seconds = round(time.time() - t0, 3)
        ledger.write(rec)
        raise
    breach = {"hit": False}

    def sample():
        while proc.poll() is None:
            try:
                rss = _rss_gib_tree(proc.pid)
            except RuntimeError:
                breach["monitor_failed"] = True
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                return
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
    if breach.get("monitor_failed"):
        rec.status, rec.detail = "failed", "resource monitor unavailable; child terminated"
    rec.seconds = round(time.time() - t0, 3)
    slot.__exit__(None, None, None)
    ledger.write(rec)
    return rec


# --------------------------------------------------------------------------- job reservation
# The plan fixes "one compute job at a time". That was documented but never enforced: nothing
# stopped two driver invocations, or a driver and a reproduce run, from executing concurrently.
# A lock held in memory would not help, because the competing jobs are separate processes and
# often separate sessions. The reservation is therefore a file lock, which the kernel releases
# even if the holder is killed.

RESERVATION_PATH = Path(
    os.environ.get(
        "EVIDENCE_AUDIT_RESERVATION", Path(tempfile.gettempdir()) / "evidence_audit.job.lock"
    )
)


class ReservationBusy(RuntimeError):
    """Another compute job of this phase already holds the single slot."""


@contextlib.contextmanager
def reservation(path: Path | None = None, *, wait_seconds: float = 0.0, purpose: str = ""):
    """Hold the phase's single compute slot for the duration of the block.

    Persisted as an flock on a file so the limit survives across processes and sessions, and is
    released by the kernel if the holder dies. `wait_seconds=0` fails immediately rather than
    queueing, so an accidental second job is reported instead of silently doubling resource use.
    """
    p = Path(path or RESERVATION_PATH)
    p.parent.mkdir(parents=True, exist_ok=True)
    fh = open(p, "a+")
    deadline = time.time() + max(0.0, wait_seconds)
    while True:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            if time.time() >= deadline:
                fh.seek(0)
                holder = fh.read()[-200:].strip()
                fh.close()
                raise ReservationBusy(
                    f"the single compute slot is held (reservation {p}); holder: {holder or '?'}"
                )
            time.sleep(0.25)
    try:
        fh.seek(0)
        fh.truncate()
        fh.write(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "purpose": purpose,
                    "since": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
        )
        fh.flush()
        yield p
    finally:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        finally:
            fh.close()


class _TimeCap(Exception):
    pass


@contextlib.contextmanager
def supervise(
    ledger: "Ledger",
    *,
    job: str,
    purpose: str,
    question: str,
    stopping_rule: str,
    expected_seconds: float,
    expected_mem_gib: float = DEFAULT_MEM_GIB,
    seconds_limit: int = JOB_SECONDS,
    mem_gib_limit: float | None = None,
    reserve: bool = True,
):
    """Run an IN-PROCESS analysis under the same caps and ledger as a subprocess job.

    `run_job` supervises children only. Entry points that do the work in their own process --
    reproduce.py did -- ran with no time cap, no memory cap and no ledger entry, which is exactly
    the accounting the phase claims to keep. This gives them the same treatment: an address-space
    ceiling, a wall-clock alarm, the single-job reservation, and a ledger record written whatever
    the outcome.
    """
    mem_limit = float(mem_gib_limit or max(DEFAULT_MEM_GIB, expected_mem_gib))
    if mem_limit > MAX_MEM_GIB:
        raise ValueError(f"memory request {mem_limit} GiB exceeds the {MAX_MEM_GIB} GiB ceiling")
    if seconds_limit > JOB_SECONDS:
        raise ValueError(f"time request {seconds_limit}s exceeds the {JOB_SECONDS}s per-job cap")

    rec = JobRecord(
        run_id=ledger.run_id,
        job=job,
        purpose=purpose,
        question=question,
        stopping_rule=stopping_rule,
        expected_seconds=expected_seconds,
        expected_mem_gib=expected_mem_gib,
        started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    )
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    cap = int(mem_limit * (1024**3))
    stop = threading.Event()
    monitor_failed = []

    def memory_signal(_sig, _frm):
        raise MemoryError(
            "resource monitor failed" if monitor_failed else "process-tree RSS limit exceeded"
        )

    previous_memory_signal = signal.signal(signal.SIGUSR1, memory_signal)

    def monitor_memory():
        while not stop.wait(0.2):
            try:
                rss = _rss_gib_tree(os.getpid())
                rec.peak_mem_gib = max(rec.peak_mem_gib, rss)
                if rss <= mem_limit:
                    continue
            except RuntimeError:
                monitor_failed.append(True)
            os.kill(os.getpid(), signal.SIGUSR1)
            return

    watcher = threading.Thread(target=monitor_memory, daemon=True)

    def _alarm(_sig, _frm):
        raise _TimeCap(f"exceeded the {seconds_limit}s per-job cap")

    prev = signal.signal(signal.SIGALRM, _alarm)
    t0 = time.time()
    stack = contextlib.ExitStack()
    try:
        if reserve:
            stack.enter_context(reservation(purpose=f"{job}: {purpose}"))
        _rss_gib_tree(os.getpid())
        if sys.platform != "darwin":
            # Never lower the caller's hard limit: it cannot reliably be restored.
            resource.setrlimit(
                resource.RLIMIT_AS,
                (min(cap, hard) if hard != resource.RLIM_INFINITY else cap, hard),
            )
        watcher.start()
        signal.alarm(int(seconds_limit))
        yield rec
        rec.status = "ok"
    except _TimeCap as exc:
        rec.status, rec.detail = "timeout", str(exc)
        raise
    except MemoryError as exc:
        rec.status, rec.detail = "memory_breach", f"address space capped at {mem_limit} GiB: {exc}"
        raise
    except ReservationBusy as exc:
        rec.status, rec.detail = "reservation_busy", str(exc)
        raise
    except BaseException as exc:
        rec.status, rec.detail = "failed", f"{type(exc).__name__}: {exc}"
        raise
    finally:
        stop.set()
        if watcher.ident is not None:
            watcher.join(timeout=11)
        signal.signal(signal.SIGUSR1, previous_memory_signal)
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prev)
        try:
            if sys.platform != "darwin":
                resource.setrlimit(resource.RLIMIT_AS, (soft, hard))
        except Exception:
            pass
        stack.close()
        rec.seconds = round(time.time() - t0, 3)
        rec.peak_mem_gib = max(
            rec.peak_mem_gib,
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            / (1024.0 ** (3 if sys.platform == "darwin" else 2)),
        )
        ledger.write(rec)
