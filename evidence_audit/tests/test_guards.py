"""Regression tests for the resource guards.

Each test here fails against the behaviour it replaced, which is the only reason to write it:
a guard that is never tested against its own failure mode is a comment.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import pytest

from evidence_audit import guards


# --------------------------------------------------------------- CUDA visibility must be assigned

def test_apply_single_thread_overrides_an_inherited_gpu_assignment(monkeypatch):
    """setdefault left an inherited CUDA_VISIBLE_DEVICES in place; assignment must win."""
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    guards.apply_single_thread()
    assert os.environ["CUDA_VISIBLE_DEVICES"] == ""


def test_apply_single_thread_sets_thread_caps(monkeypatch):
    for var in guards.SINGLE_THREAD_VARS:
        monkeypatch.setenv(var, "16")
    guards.apply_single_thread()
    assert all(os.environ[v] == "1" for v in guards.SINGLE_THREAD_VARS)


def test_single_thread_env_blinds_the_child_to_gpus(monkeypatch):
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0,1")
    assert guards.single_thread_env()["CUDA_VISIBLE_DEVICES"] == ""


# ------------------------------------------------------------------- the policy must be present

def test_missing_policy_file_is_refused(tmp_path):
    """A guard that passes when its policy is absent is strongest exactly when it is needed least."""
    with pytest.raises(RuntimeError, match="not found"):
        guards.assert_cpu_only(tmp_path / "does_not_exist.json")


def test_unreadable_policy_file_is_refused(tmp_path):
    bad = tmp_path / "execution_policy.json"
    bad.write_text("{not json")
    with pytest.raises(RuntimeError, match="unreadable"):
        guards.assert_cpu_only(bad)


@pytest.mark.parametrize("flag", ["live_model_calls", "gpu_execution", "uploads",
                                  "paid_api_fallback"])
def test_each_unlocked_flag_is_refused(tmp_path, flag):
    pol = tmp_path / "execution_policy.json"
    pol.write_text(json.dumps({flag: True}))
    with pytest.raises(RuntimeError, match=flag):
        guards.assert_cpu_only(pol)


def test_locked_policy_passes(tmp_path):
    pol = tmp_path / "execution_policy.json"
    pol.write_text(json.dumps({"live_model_calls": False, "gpu_execution": False,
                               "uploads": False, "paid_api_fallback": False}))
    assert guards.assert_cpu_only(pol) is True


@pytest.mark.parametrize("var", guards.FORBIDDEN_ENV)
def test_forbidden_environment_is_refused(tmp_path, monkeypatch, var):
    pol = tmp_path / "execution_policy.json"
    pol.write_text(json.dumps({"gpu_execution": False}))
    monkeypatch.setenv(var, "x")
    with pytest.raises(RuntimeError, match=var):
        guards.assert_cpu_only(pol)


def test_the_real_repository_policy_is_locked_and_present():
    assert guards.DEFAULT_POLICY_PATH.exists(), guards.DEFAULT_POLICY_PATH
    assert guards.assert_cpu_only() is True


# ------------------------------------------------------------- RSS must cover every descendant

def test_descendants_walks_past_direct_children():
    children = {1: [2], 2: [3], 3: [4]}
    assert sorted(guards._descendants(1, children)) == [2, 3, 4]


def test_descendants_is_cycle_safe():
    children = {1: [2], 2: [3], 3: [1]}          # a cycle cannot occur in /proc, but must not hang
    assert sorted(guards._descendants(1, children)) == [2, 3]


def test_rss_tree_counts_a_grandchild(tmp_path):
    """The sampler must see memory held two levels down; `ps --ppid` sees only one.

    The allocation sits at depth 3 from the measured pid on purpose. Placed at depth 1 the old
    `ps --ppid` implementation also finds it, so a shallower test would pass against the bug and
    prove nothing. Verified with evidence_audit/tests/guard_power_check.py: old 0.023 GiB, new
    0.247 GiB, threshold 0.15 GiB.
    """
    alloc = tmp_path / "alloc.py"
    alloc.write_text("import time\nx = bytearray(220 * 1024 * 1024)\ntime.sleep(10)\n")
    mid = tmp_path / "mid.py"
    mid.write_text(
        "import subprocess, sys, time\n"
        f"p = subprocess.Popen([sys.executable, {str(alloc)!r}])\n"
        "time.sleep(10)\np.kill()\n")
    top = tmp_path / "top.py"
    top.write_text(
        "import subprocess, sys, time\n"
        f"p = subprocess.Popen([sys.executable, {str(mid)!r}])\n"
        "time.sleep(10)\np.kill()\n")

    proc = subprocess.Popen([sys.executable, str(top)])
    try:
        peak = 0.0
        for _ in range(60):
            peak = max(peak, guards._rss_gib_tree(proc.pid))
            if peak > 0.15:
                break
            time.sleep(0.25)
        assert peak > 0.15, f"depth-3 allocation not observed (peak {peak:.3f} GiB)"
    finally:
        proc.kill()
        proc.wait(timeout=10)
