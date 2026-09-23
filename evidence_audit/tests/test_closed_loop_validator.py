"""The strict closed-loop validator must fail closed, through the actual command line.

Every test here mutates real artifacts and runs the real CLI. A warning with exit code zero is not
rejection, so each case asserts a non-zero exit. The superseded validator passed all of the first
three.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
RUN = REPO / "outputs" / "runs" / "followup24_v1_20260915T015604Z"
ATLAS = Path(os.environ.get(
    "ARB_ATLAS",
    "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/runs/"
    "20260912T221315Z_atlas_build_1f070f"))
MODEL = "Qwen/Qwen3-8B"
SAFE = "Qwen--Qwen3-8B"
CLI = REPO / "evidence_audit" / "closed_loop_validator.py"

needs_data = pytest.mark.skipif(
    not (RUN / "stage_d").exists() or not ATLAS.exists(),
    reason="closed-loop run or atlas not present here")


def run_cli(run_dir, out):
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO}:{REPO / 'src'}:" + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, str(CLI), "--run-dir", str(run_dir), "--atlas-run", str(ATLAS),
         "--models", MODEL, "--out", str(out)],
        capture_output=True, text=True, env=env, cwd=str(REPO))


def staged(tmp_path, mutate=None, drop_steps=False):
    """A run directory whose files link to the real ones, with the steps file optionally mutated."""
    d = tmp_path / "run"
    (d / "stage_d").mkdir(parents=True)
    for f in RUN.iterdir():
        if f.is_file():
            os.symlink(f, d / f.name)
    for f in (RUN / "stage_d").iterdir():
        if f.is_file() and not (drop_steps and f.name.startswith(f"steps_{SAFE}")):
            os.symlink(f, d / "stage_d" / f.name)
    if mutate is not None:
        src = RUN / "stage_d" / f"steps_{SAFE}.jsonl"
        rows = [json.loads(l) for l in src.read_text().splitlines() if l.strip()]
        rows = mutate(rows)
        tgt = d / "stage_d" / f"steps_{SAFE}.jsonl"
        if tgt.is_symlink():
            tgt.unlink()
        tgt.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return d


@needs_data
def test_untampered_run_passes(tmp_path):
    r = run_cli(staged(tmp_path), tmp_path / "o.json")
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert json.loads((tmp_path / "o.json").read_text())["verdict"] == "pass"


@needs_data
def test_empty_run_directory_is_rejected(tmp_path):
    """The superseded validator reported PASS with exit 0 here."""
    d = tmp_path / "empty"
    (d / "stage_d").mkdir(parents=True)
    for f in RUN.iterdir():
        if f.is_file():
            os.symlink(f, d / f.name)
    r = run_cli(d, tmp_path / "o.json")
    assert r.returncode != 0


@needs_data
def test_missing_source_label_is_rejected(tmp_path):
    def m(rows):
        rows[0]["executed_source"] = None
        return rows
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_wrong_executed_units_is_rejected(tmp_path):
    """The dose mapping the superseded validator never checked."""
    def m(rows):
        rows[0]["executed_units"] = rows[0]["executed_units"] + 1
        return rows
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_coordinated_budget_and_units_edit_is_rejected(tmp_path):
    """Internally consistent tampering: units and the budget ledger changed together."""
    def m(rows):
        r0 = rows[0]
        r0["executed_units"] += 1
        r0["budget_after"] = r0["budget_before"] - r0["executed_units"]
        return rows
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_tampered_outcome_is_rejected(tmp_path):
    def m(rows):
        rows[0]["outcome"] = float(rows[0]["outcome"]) + 0.01
        return rows
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_tampered_state_hash_is_rejected(tmp_path):
    def m(rows):
        rows[0]["record_sha256"] = "0" * 64
        return rows
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_duplicate_identity_is_rejected(tmp_path):
    def m(rows):
        return rows + [dict(rows[0])]
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_missing_step_is_rejected(tmp_path):
    def m(rows):
        return rows[1:]
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_unexpected_identity_is_rejected(tmp_path):
    def m(rows):
        extra = dict(rows[0], id="d/99/direct/json/00", episode_index=99)
        return rows + [extra]
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0


@needs_data
def test_corrupt_json_line_is_rejected(tmp_path):
    d = staged(tmp_path)
    p = d / "stage_d" / f"steps_{SAFE}.jsonl"
    text = (RUN / "stage_d" / f"steps_{SAFE}.jsonl").read_text()
    if p.is_symlink():
        p.unlink()
    p.write_text(text + "{not json\n")
    assert run_cli(d, tmp_path / "o.json").returncode != 0


@needs_data
def test_partial_but_nonempty_panel_is_rejected(tmp_path):
    """One whole trajectory removed: the join still matches rows, but not all of them."""
    def m(rows):
        return [r for r in rows if not r["id"].startswith("d/00/direct/json/")]
    assert run_cli(staged(tmp_path, m), tmp_path / "o.json").returncode != 0
