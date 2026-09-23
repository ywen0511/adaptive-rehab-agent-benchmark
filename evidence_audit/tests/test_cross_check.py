"""Two independent implementations of the same contrast must agree.

`evidence_audit/endpoints_v2.py` evaluates the preregistered endpoints; `evidence_audit/paper_assets.py`
generates the manuscript macros. They were written separately and they disagreed: paper_assets was
comparing a 128-world Crafter model condition against the 32-episode Crafter floor, giving the wrong
denominator and the wrong floor. Nothing in either script could detect that on its own -- both
produced plausible numbers.

This test pins the agreement. It is the safeguard that would have caught the bug on the first run.
"""
from __future__ import annotations

import json
import re
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
ROOT = REPO / "outputs" / "runs" / "harness_attr_20260916T034836Z" / "balrog"

MANIFEST = os.environ.get("ARB_PUBLIC_PANEL_MANIFEST", "")

needs_data = pytest.mark.skipif(not ROOT.exists(), reason="run outputs not present here")


def _macros(text):
    return dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^}]*)\}", text))


@pytest.fixture(scope="module")
def both(tmp_path_factory):
    out = tmp_path_factory.mktemp("crosscheck")
    r1 = subprocess.run([sys.executable, str(REPO / "evidence_audit" / "endpoints_v2.py"),
                         "--panel-manifest", MANIFEST, "--root", str(ROOT), "--out", str(out / "endpoints.json")],
                        capture_output=True, text=True, cwd=str(REPO))
    assert r1.returncode == 0, r1.stderr[-2000:]
    r2 = subprocess.run([sys.executable, str(REPO / "evidence_audit" / "paper_assets.py"),
                         "--panel-manifest", MANIFEST,
                         "--root", str(ROOT), "--out-macros", str(out / "m.tex"),
                         "--out-tables", str(out), "--lineage", str(out / "lin.json")],
                        capture_output=True, text=True, cwd=str(REPO))
    assert r2.returncode == 0, r2.stderr[-2000:]
    return (json.loads((out / "endpoints.json").read_text()),
            _macros((out / "m.tex").read_text()))


CONTRASTS = [
    ("babyai", "Qwen3.5-9B", "BabyQwenMinusExpertFloor"),
    ("babyai", "Llama-3.1-8B", "BabyLlamaMinusExpertFloor"),
    ("crafter", "Qwen3.5-9B", "CraftQwenMinusRandomFloor"),
    ("crafter", "Llama-3.1-8B", "CraftLlamaMinusRandomFloor"),
]


@needs_data
@pytest.mark.parametrize("env,model,macro", CONTRASTS)
def test_point_estimates_agree(both, env, model, macro):
    endpoints, macros = both
    row = next((e for e in endpoints["endpoints"]
                if e.get("environment") == env and e.get("model") == model
                and not e.get("status")), None)
    if row is None or macro not in macros:
        pytest.fail(f"{env}/{model} missing from required outputs")
    assert abs(float(macros[macro]) - row["difference"]) < 5e-4, (
        f"{macro}={macros[macro]} vs endpoint {row['difference']:.4f} -- the two analyses "
        "disagree, which last time meant a mismatched floor size")


@needs_data
@pytest.mark.parametrize("env,model,macro", CONTRASTS)
def test_interval_bounds_agree(both, env, model, macro):
    endpoints, macros = both
    row = next((e for e in endpoints["endpoints"]
                if e.get("environment") == env and e.get("model") == model
                and not e.get("status")), None)
    if row is None or macro + "Lo" not in macros:
        pytest.fail("required contrast absent from outputs")
    for suffix, got in (("Lo", row["ci95"][0]), ("Hi", row["ci95"][1])):
        assert abs(float(macros[macro + suffix]) - got) < 5e-4, (
            f"{macro}{suffix} disagrees with the endpoint interval")


@needs_data
def test_denominators_agree(both):
    """The bug was a size mismatch, so the world counts are pinned too."""
    endpoints, macros = both
    for env, key in (("babyai", "PairedBabyAIWorlds"), ("crafter", "PairedCrafterWorlds")):
        rows = [e for e in endpoints["endpoints"]
                if e.get("environment") == env and not e.get("status")]
        assert rows and key in macros, f"required denominator absent: {env}"
        for r in rows:
            assert r["paired_worlds"] == int(macros[key]), (
                f"{env}: endpoint used {r['paired_worlds']} worlds but the macro says "
                f"{macros[key]}")


@needs_data
def test_crafter_floor_matches_the_model_size(both):
    """A model condition must never be compared against a floor of a different size."""
    endpoints, macros = both
    rows = [e for e in endpoints["endpoints"]
            if e.get("environment") == "crafter" and not e.get("status")]
    for r in rows:
        assert r["paired_worlds"] == 128, (
            f"crafter contrast used {r['paired_worlds']} worlds; the preregistered size is 128")
