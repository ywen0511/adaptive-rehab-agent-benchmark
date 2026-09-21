"""Rejection tests for the phase-scoped GPU release gate. Every gate must fail closed."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from evidence_audit.gpu_release import (ELIGIBLE_MODELS, CostEvidence, ReleaseDenied,
                                        check_release)

GOOD_EVIDENCE = dict(
    infrastructure="on-premises institutional LSF cluster (no cloud provider)",
    scheduler="IBM Spectrum LSF",
    chargeback_fields_present=False,
    external_services_used=[],
    offline_weights=True,
    owner_instruction="PROMPT_RESEARCH_COMPLETION.md section 1",
    verified_by="bacct/bqueues inspection recorded in GPU_COST_EVIDENCE.md",
    limitations="internal inspection cannot prove institutional accounting policy",
)


def good_request(**over):
    req = dict(model_id="Qwen/Qwen3.5-9B", environment="babyai", host="dcwipphhgc172",
               endpoint="http://127.0.0.1:8123/v1", purpose="paired seeded fallback comparison",
               episodes=8, cost_evidence=dict(GOOD_EVIDENCE))
    req.update(over)
    return req


def test_a_complete_request_is_granted():
    out = check_release(good_request())
    assert out["granted"] and out["model_id"] in ELIGIBLE_MODELS


@pytest.mark.parametrize("field", ["model_id", "environment", "host", "endpoint", "purpose",
                                   "episodes", "cost_evidence"])
def test_missing_field_denies(field):
    req = good_request()
    req.pop(field)
    with pytest.raises(ReleaseDenied, match="missing required field"):
        check_release(req)


def test_unknown_model_denies():
    with pytest.raises(ReleaseDenied, match="not eligible"):
        check_release(good_request(model_id="meta-llama/Llama-3.3-70B"))


def test_unknown_environment_denies():
    with pytest.raises(ReleaseDenied, match="environment not eligible"):
        check_release(good_request(environment="alfworld"))


def test_host_outside_allocation_denies():
    with pytest.raises(ReleaseDenied, match="not in the assigned allocation"):
        check_release(good_request(host="dcwipphhgc219"))


@pytest.mark.parametrize("endpoint", ["https://api.openai.com/v1",
                                      "http://10.0.0.5:8000/v1",
                                      "https://api.anthropic.com/v1"])
def test_remote_endpoint_denies(endpoint):
    with pytest.raises(ReleaseDenied, match="not local loopback"):
        check_release(good_request(endpoint=endpoint))


def test_missing_cost_evidence_fields_deny():
    ev = dict(GOOD_EVIDENCE); ev["infrastructure"] = ""
    with pytest.raises(ReleaseDenied, match="cost evidence incomplete"):
        check_release(good_request(cost_evidence=ev))


def test_unknown_chargeback_status_denies():
    ev = dict(GOOD_EVIDENCE); ev["chargeback_fields_present"] = None
    with pytest.raises(ReleaseDenied, match="chargeback"):
        check_release(good_request(cost_evidence=ev))


def test_present_chargeback_denies():
    ev = dict(GOOD_EVIDENCE); ev["chargeback_fields_present"] = True
    with pytest.raises(ReleaseDenied, match="incremental cost is not established"):
        check_release(good_request(cost_evidence=ev))


def test_external_service_denies():
    ev = dict(GOOD_EVIDENCE); ev["external_services_used"] = ["openai"]
    with pytest.raises(ReleaseDenied, match="external services"):
        check_release(good_request(cost_evidence=ev))


def test_non_offline_weights_deny():
    ev = dict(GOOD_EVIDENCE); ev["offline_weights"] = False
    with pytest.raises(ReleaseDenied, match="offline cache"):
        check_release(good_request(cost_evidence=ev))


def test_unlocked_global_policy_denies(tmp_path):
    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps({"gpu_execution": True}))
    with pytest.raises(ReleaseDenied, match="global execution policy"):
        check_release(good_request(), policy_path=pol)


def test_locked_global_policy_allows(tmp_path):
    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps({"gpu_execution": False, "live_model_calls": False,
                               "uploads": False, "paid_api_fallback": False}))
    assert check_release(good_request(), policy_path=pol)["granted"]


def test_zero_episodes_denies():
    with pytest.raises(ReleaseDenied, match="episode count"):
        check_release(good_request(episodes=0))


def test_real_repository_policy_is_still_locked():
    """The production policy file must remain fail-closed for this phase to be legitimate."""
    pol = Path(__file__).resolve().parents[2] / "configs" / "execution_policy.json"
    data = json.loads(pol.read_text())
    assert data["gpu_execution"] is False
    assert data["live_model_calls"] is False
    assert data["uploads"] is False
    assert data["paid_api_fallback"] is False
