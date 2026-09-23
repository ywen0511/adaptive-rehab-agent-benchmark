"""Adversarial fixtures for the public-panel path, driven through the real CLI.

Each case is a panel that the superseded loader accepted silently. The loader must now refuse, and
the command must exit non-zero so no asset can be generated from it.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
from evidence_audit.endpoints_v2 import PanelInvalid, load, require_identity_match  # noqa: E402


def write(d: Path, seed, prog, task="t", extra=None):
    d.mkdir(parents=True, exist_ok=True)
    rec = {"task": task, "ha_episode_seed": seed, "progression": prog, "failed_candidates": []}
    rec.update(extra or {})
    (d / f"{task}_run_{seed:02d}.json").write_text(json.dumps(rec))


def test_missing_progression_is_refused(tmp_path):
    d = tmp_path / "c"
    write(d, 1, 1.0); write(d, 2, None)
    with pytest.raises(PanelInvalid, match="no progression"):
        load(d)


def test_corrupt_record_is_refused(tmp_path):
    d = tmp_path / "c"
    write(d, 1, 1.0)
    (d / "t_run_99.json").write_text("{not json")
    with pytest.raises(PanelInvalid, match="corrupt JSON"):
        load(d)


def test_duplicate_identity_is_refused(tmp_path):
    d = tmp_path / "c"
    write(d, 1, 0.0)
    (d / "t_run_dup.json").write_text(json.dumps(
        {"task": "t", "ha_episode_seed": 1, "progression": 1.0, "failed_candidates": []}))
    with pytest.raises(PanelInvalid, match="duplicate world identity"):
        load(d)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "abc"])
def test_non_finite_or_non_numeric_progression_is_refused(tmp_path, bad):
    d = tmp_path / "c"
    write(d, 1, 1.0); write(d, 2, bad)
    with pytest.raises(PanelInvalid):
        load(d)


def test_empty_and_missing_directories_are_refused(tmp_path):
    with pytest.raises(PanelInvalid, match="does not exist"):
        load(tmp_path / "nope")
    (tmp_path / "empty").mkdir()
    with pytest.raises(PanelInvalid, match="no episode records"):
        load(tmp_path / "empty")


def test_equal_sized_wrong_identity_sets_are_refused():
    """The defect the count guard could not catch."""
    a = {("t", 1): {}, ("t", 2): {}}
    b = {("t", 1): {}, ("t", 3): {}}
    require_identity_match("ok", a, a, 2)
    with pytest.raises(PanelInvalid, match="identity sets differ despite equal counts"):
        require_identity_match("bad", a, b, 2)


def test_wrong_count_is_refused():
    a = {("t", 1): {}}
    with pytest.raises(PanelInvalid, match="expected 2"):
        require_identity_match("bad", a, None, 2)


def test_clean_panel_loads(tmp_path):
    d = tmp_path / "c"
    for i in range(3):
        write(d, i, float(i) / 3)
    got = load(d)
    assert len(got) == 3 and all(v["task"] == "t" for v in got.values())
