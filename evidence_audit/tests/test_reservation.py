"""Tests for the persisted single-job reservation and in-process supervision."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import pytest

from evidence_audit import guards


@pytest.fixture()
def ledger(tmp_path):
    return guards.Ledger(tmp_path / "RESOURCE_LEDGER.jsonl", "test-run")


def test_reservation_excludes_a_second_holder(tmp_path):
    lock = tmp_path / "job.lock"
    with guards.reservation(lock, purpose="first"):
        with pytest.raises(guards.ReservationBusy):
            with guards.reservation(lock):
                pass


def test_reservation_is_released_on_exit(tmp_path):
    lock = tmp_path / "job.lock"
    with guards.reservation(lock, purpose="first"):
        pass
    with guards.reservation(lock, purpose="second"):
        pass  # must not raise


def test_reservation_is_released_when_the_holder_dies(tmp_path):
    """A lock that outlives its holder would wedge the phase; the kernel must release it."""
    lock = tmp_path / "job.lock"
    code = (f"import sys; sys.path.insert(0, {str(guards.Path(guards.__file__).parents[1])!r});"
            "from evidence_audit import guards;"
            f"c = guards.reservation({str(lock)!r}); c.__enter__();"
            "print('held', flush=True); import time; time.sleep(30)")
    proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    try:
        assert proc.stdout.readline().strip() == "held"
        with pytest.raises(guards.ReservationBusy):
            with guards.reservation(lock):
                pass
    finally:
        proc.kill()
        proc.wait(timeout=10)
    for _ in range(40):                      # the kernel drops the flock when the process dies
        try:
            with guards.reservation(lock):
                return
        except guards.ReservationBusy:
            time.sleep(0.25)
    pytest.fail("reservation was not released after the holder died")


def test_reservation_records_the_holder(tmp_path):
    lock = tmp_path / "job.lock"
    with guards.reservation(lock, purpose="analysis"):
        held = json.loads(lock.read_text())
    assert held["pid"] == os.getpid() and held["purpose"] == "analysis"


def test_supervise_ledgers_a_successful_job(tmp_path, ledger):
    with guards.supervise(ledger, job="j", purpose="p", question="q", stopping_rule="s",
                          expected_seconds=1, reserve=False):
        pass
    rec = json.loads(ledger.path.read_text().splitlines()[-1])
    assert rec["status"] == "ok" and rec["job"] == "j"
    assert rec["gpu_seconds"] == 0.0 and rec["monetary_cost_usd"] == 0.0


def test_supervise_ledgers_a_failure_and_reraises(tmp_path, ledger):
    with pytest.raises(ValueError):
        with guards.supervise(ledger, job="j", purpose="p", question="q", stopping_rule="s",
                              expected_seconds=1, reserve=False):
            raise ValueError("boom")
    rec = json.loads(ledger.path.read_text().splitlines()[-1])
    assert rec["status"] == "failed" and "boom" in rec["detail"]


def test_supervise_enforces_the_time_cap(tmp_path, ledger):
    with pytest.raises(Exception):
        with guards.supervise(ledger, job="slow", purpose="p", question="q", stopping_rule="s",
                              expected_seconds=1, seconds_limit=1, reserve=False):
            time.sleep(5)
    rec = json.loads(ledger.path.read_text().splitlines()[-1])
    assert rec["status"] == "timeout"


def test_supervise_takes_the_reservation(tmp_path, ledger, monkeypatch):
    lock = tmp_path / "job.lock"
    monkeypatch.setattr(guards, "RESERVATION_PATH", lock)
    with guards.reservation(lock, purpose="someone else"):
        with pytest.raises(guards.ReservationBusy):
            with guards.supervise(ledger, job="j", purpose="p", question="q", stopping_rule="s",
                                  expected_seconds=1):
                pass
    rec = json.loads(ledger.path.read_text().splitlines()[-1])
    assert rec["status"] == "reservation_busy"


def test_supervise_refuses_an_over_ceiling_request(ledger):
    with pytest.raises(ValueError, match="exceeds"):
        with guards.supervise(ledger, job="j", purpose="p", question="q", stopping_rule="s",
                              expected_seconds=1, mem_gib_limit=guards.MAX_MEM_GIB + 1,
                              reserve=False):
            pass
