"""Gate T: the replay validator must FAIL on tampering, not merely report a nonzero count.

These tests run against the real journals. They are skipped where the run directory is absent, and
they never write restricted material.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
RUN = REPO / "outputs" / "runs" / "harness_attr_20260916T034836Z"
RECORDS = RUN / "fixed_records.restricted.csv"
MODEL = "Qwen/Qwen3.5-9B"

needs_run = pytest.mark.skipif(
    not (RUN / "records.restricted.json").exists() or not RECORDS.exists(),
    reason="restricted run directory not present here")

gt = pytest.importorskip("evidence_audit.gate_t_replay",
                         reason="followup24/rehab_benchmark not importable here")


@pytest.fixture(scope="module")
def inputs():
    records = json.loads((RUN / "records.restricted.json").read_text())
    by_index = {int(r["index"]): r for r in records}
    stored = {}
    with open(RECORDS) as fh:
        for r in csv.DictReader(fh):
            if r.get("protocol") == "no_repair" and r.get("default") == "uniform":
                stored[(r["model_id"], r["condition"], r["agent"], r["view"],
                        int(r["record"]))] = (int(r["first_valid"]), r["first_taxonomy"])
    return by_index, stored


@needs_run
def test_untampered_replay_agrees_with_the_summary(inputs):
    by_index, stored = inputs
    rec = gt.replay_model(RUN, MODEL, by_index, dict(stored), {})
    assert rec["first_action"]["replayed"] > 0
    assert rec["first_action"]["compared_against_summary"] > 0
    assert rec["first_action"]["mismatches"] == 0


@needs_run
def test_flipped_validity_in_the_summary_is_detected(inputs):
    """A single flipped first_valid must be caught by re-parsing the raw reply."""
    by_index, stored = inputs
    tampered = dict(stored)
    key = next(k for k in tampered if k[0] == MODEL)
    sv, st = tampered[key]
    tampered[key] = (1 - sv, st)
    rec = gt.replay_model(RUN, MODEL, by_index, tampered, {})
    assert rec["first_action"]["mismatches"] >= 1
    ex = rec["first_action"]["mismatch_examples"][0]
    assert ex["replayed_valid"] != ex["stored_valid"]


@needs_run
def test_coordinated_edit_to_taxonomy_is_also_detected(inputs):
    """Editing the taxonomy column consistently with a flipped flag does not escape detection."""
    by_index, stored = inputs
    tampered = dict(stored)
    keys = [k for k in tampered if k[0] == MODEL][:5]
    for k in keys:
        tampered[k] = (0, "schema_violation")
    rec = gt.replay_model(RUN, MODEL, by_index, tampered, {})
    assert rec["first_action"]["mismatches"] >= 1


@needs_run
def test_repair_eligibility_is_reconstructed_not_trusted(inputs):
    """Every dispatched repair must correspond to a first action that re-parses as invalid."""
    by_index, stored = inputs
    rec = gt.replay_model(RUN, MODEL, by_index, dict(stored), {})
    assert rec["repair_eligibility"]["repair_kinds"]
    for kind, e in rec["repair_eligibility"]["by_kind"].items():
        assert e["dispatched"] > 0, kind
        assert e["dispatched_but_not_eligible_count"] == 0, kind
        assert e["eligible_but_not_dispatched_count"] == 0, kind


@needs_run
def test_dispatch_reconciliation_flags_an_unplanned_request():
    meta = {"plan_ids": ["f/c/00/direct/json/first"]}
    rows = [{"id": "f/c/00/direct/json/first", "state": "response_saved"},
            {"id": "f/c/01/direct/json/first", "state": "response_saved"}]
    d = gt.reconcile_dispatch(meta, rows)
    assert d["dispatched_but_unplanned_count"] == 1


@needs_run
def test_dispatch_reconciliation_flags_a_missing_first_action():
    meta = {"plan_ids": ["f/c/00/direct/json/first", "f/c/01/direct/json/first"]}
    rows = [{"id": "f/c/00/direct/json/first", "state": "response_saved"}]
    d = gt.reconcile_dispatch(meta, rows)
    assert d["unexplained_absent_first_actions"] == 1


@needs_run
def test_absent_repairs_are_not_counted_as_unexplained():
    """A planned repair that was never needed is expected, not a gap."""
    meta = {"plan_ids": ["f/c/00/direct/json/first", "f/c/00/direct/json/repair_generic"]}
    rows = [{"id": "f/c/00/direct/json/first", "state": "response_saved"}]
    d = gt.reconcile_dispatch(meta, rows)
    assert d["unexplained_absent_first_actions"] == 0
    assert d["planned_but_absent_by_kind"] == {"repair_generic": 1}


@needs_run
def test_unsaved_response_is_flagged():
    meta = {"plan_ids": ["f/c/00/direct/json/first"]}
    rows = [{"id": "f/c/00/direct/json/first", "state": "reserved"}]
    d = gt.reconcile_dispatch(meta, rows)
    assert d["dispatched_but_not_saved"] == 1
