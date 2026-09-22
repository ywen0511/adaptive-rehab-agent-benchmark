"""Gate Z: the release gate must fail closed, and must not mistake silence for permission.

Every test here is a rejection the previous gate did not make, or a positive path that must still
work. None of them needs a paid call: the point is that the refusals happen before dispatch.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

import pytest

from evidence_audit.gpu_release import (
    ACCEPTED_AUTHORITY_KINDS, REJECTED_AUTHORITY_KINDS, CostEvidence, NoChargeAuthority,
    ReleaseDenied, check_release, verify_at_execution,
)

ACCOUNT = "kztrgg"
QUEUE = "gpu_large_shared"
HOST = "dcwipphhgc176"
REV = "a" * 40


@pytest.fixture()
def policy(tmp_path):
    p = tmp_path / "execution_policy.json"
    p.write_text(json.dumps({"live_model_calls": False, "gpu_execution": False,
                             "uploads": False, "paid_api_fallback": False}))
    return p


def authority(**over):
    d = dict(kind="administrative_statement", source="allocation operators (role)",
             statement_date=date.today().isoformat(),
             scope="GPU hours on the assigned research allocation",
             accounts=[ACCOUNT], queues=[QUEUE], hosts=sorted({HOST}),
             reference="private-staging/no-charge-confirmation")
    d.update(over)
    return NoChargeAuthority(**d)


def evidence(**over):
    d = dict(infrastructure="on-premises institutional LSF cluster",
             scheduler="IBM Spectrum LSF",
             chargeback_fields_present=False, external_services_used=[], offline_weights=True,
             owner_instruction="zero monetary cost", verified_by="reports/.../GPU_COST_EVIDENCE.md",
             limitations="", authority=authority())
    d.update(over)
    return CostEvidence(**d)


def request(**over):
    d = dict(model_id="Qwen/Qwen3.5-9B", model_revision=REV, environment="babyai",
             host=HOST, queue=QUEUE, account=ACCOUNT,
             endpoint="http://127.0.0.1:8000/v1", purpose="paired re-measurement",
             episodes=32, cost_evidence=evidence(),
             job_manifest={"script_sha256": "c" * 64, "policies": "benchmark,random_valid",
                           "episodes_per_task": 32, "seed_base": "c20260921"})
    d.update(over)
    return d


# ----------------------------------------------------------------- the positive path still works

def test_a_fully_evidenced_request_is_granted(policy):
    rel = check_release(request(), policy_path=policy)
    assert rel["granted"] and rel["authority_kind"] == "administrative_statement"
    assert rel["endpoint_host"] == "127.0.0.1"


@pytest.mark.parametrize("kind", sorted(ACCEPTED_AUTHORITY_KINDS))
def test_each_accepted_authority_kind_is_honoured(policy, kind):
    r = request(cost_evidence=evidence(authority=authority(kind=kind)))
    assert check_release(r, policy_path=policy)["granted"]


# ------------------------------------------------- the decisive refusals this gate exists to make

def test_absent_authority_is_refused(policy):
    with pytest.raises(ReleaseDenied, match="no no-charge authority"):
        check_release(request(cost_evidence=evidence(authority=None)), policy_path=policy)


@pytest.mark.parametrize("kind", sorted(REJECTED_AUTHORITY_KINDS))
def test_each_insufficient_authority_kind_is_named_and_refused(policy, kind):
    """These are exactly the arguments the previous gate accepted."""
    r = request(cost_evidence=evidence(authority=authority(kind=kind)))
    with pytest.raises(ReleaseDenied, match="not acceptable"):
        check_release(r, policy_path=policy)


def test_absence_of_chargeback_fields_alone_does_not_authorise(policy):
    """The specific defect: silence from the scheduler was treated as a statement of zero cost."""
    ev = evidence(authority=None, chargeback_fields_present=False)
    with pytest.raises(ReleaseDenied):
        check_release(request(cost_evidence=ev), policy_path=policy)


def test_authority_for_another_account_is_inapplicable(policy):
    r = request(cost_evidence=evidence(authority=authority(accounts=["someone_else"])))
    with pytest.raises(ReleaseDenied, match="does not cover account"):
        check_release(r, policy_path=policy)


def test_authority_for_another_queue_is_inapplicable(policy):
    r = request(cost_evidence=evidence(authority=authority(queues=["other_queue"])))
    with pytest.raises(ReleaseDenied, match="does not cover queue"):
        check_release(r, policy_path=policy)


def test_authority_for_another_host_is_inapplicable(policy):
    r = request(cost_evidence=evidence(authority=authority(hosts=["dcwipphhgc214"])))
    with pytest.raises(ReleaseDenied, match="does not cover host"):
        check_release(r, policy_path=policy)


def test_stale_authority_is_refused(policy):
    old = (date.today() - timedelta(days=400)).isoformat()
    with pytest.raises(ReleaseDenied, match="days old"):
        check_release(request(cost_evidence=evidence(authority=authority(statement_date=old))),
                      policy_path=policy)


def test_future_dated_authority_is_refused(policy):
    ahead = (date.today() + timedelta(days=2)).isoformat()
    with pytest.raises(ReleaseDenied, match="future"):
        check_release(request(cost_evidence=evidence(authority=authority(statement_date=ahead))),
                      policy_path=policy)


@pytest.mark.parametrize("missing", ["source", "statement_date", "scope", "reference"])
def test_authority_missing_a_required_field_is_refused(policy, missing):
    with pytest.raises(ReleaseDenied, match=missing):
        check_release(request(cost_evidence=evidence(authority=authority(**{missing: ""}))),
                      policy_path=policy)


# ----------------------------------------------------------------- policy, host, revision, route

def test_missing_policy_file_is_refused(tmp_path):
    with pytest.raises(ReleaseDenied, match="not found"):
        check_release(request(), policy_path=tmp_path / "nope.json")


def test_unreadable_policy_file_is_refused(tmp_path):
    p = tmp_path / "execution_policy.json"
    p.write_text("{not json")
    with pytest.raises(ReleaseDenied, match="unreadable"):
        check_release(request(), policy_path=p)


def test_no_policy_path_is_refused():
    with pytest.raises(ReleaseDenied, match="must be checked"):
        check_release(request(), policy_path=None)


@pytest.mark.parametrize("flag", ["live_model_calls", "gpu_execution", "uploads",
                                  "paid_api_fallback"])
def test_unlocked_global_policy_is_refused(tmp_path, flag):
    p = tmp_path / "execution_policy.json"
    p.write_text(json.dumps({flag: True}))
    with pytest.raises(ReleaseDenied, match=flag):
        check_release(request(), policy_path=p)


def test_host_outside_the_allocation_is_refused(policy):
    with pytest.raises(ReleaseDenied, match="not in the assigned allocation"):
        check_release(request(host="dcwipphhgc219"), policy_path=policy)


def test_queue_outside_the_allocation_is_refused(policy):
    with pytest.raises(ReleaseDenied, match="queue not in"):
        check_release(request(queue="gpu_xlg"), policy_path=policy)


@pytest.mark.parametrize("endpoint,reason", [
    ("https://api.openai.com/v1", "not a loopback"),
    ("https://api.anthropic.com/v1", "not a loopback"),
    ("http://10.1.2.3:8000/v1", "not loopback"),
    ("http://127.0.0.1.evil.example:8000/v1", "not a loopback"),   # defeats prefix matching
    ("http://localhost.evil.example/v1", "not a loopback"),
    ("ftp://127.0.0.1/v1", "scheme"),
])
def test_non_local_routes_are_refused(policy, endpoint, reason):
    with pytest.raises(ReleaseDenied, match=reason):
        check_release(request(endpoint=endpoint), policy_path=policy)


def test_loopback_variants_are_accepted(policy):
    for ep in ("http://127.0.0.1:9000/v1", "http://localhost:9000/v1", "http://127.0.0.5:1/v1"):
        assert check_release(request(endpoint=ep), policy_path=policy)["granted"]


@pytest.mark.parametrize("rev", ["", "main", "v1.0", "abc123"])
def test_unpinned_or_malformed_revision_is_refused(policy, rev):
    with pytest.raises(ReleaseDenied, match="revision|pinned"):
        check_release(request(model_revision=rev), policy_path=policy)


def test_revision_absent_from_the_local_cache_is_refused(policy, tmp_path):
    with pytest.raises(ReleaseDenied, match="not present in the local offline cache"):
        check_release(request(), policy_path=policy, weights_root=tmp_path)


def test_revision_present_in_the_local_cache_is_accepted(policy, tmp_path):
    (tmp_path / "models--Qwen--Qwen3.5-9B" / "snapshots" / REV).mkdir(parents=True)
    assert check_release(request(), policy_path=policy, weights_root=tmp_path)["granted"]


@pytest.mark.parametrize("field", ["model_id", "environment", "host", "queue", "account",
                                   "endpoint", "purpose", "episodes", "cost_evidence",
                                   "job_manifest", "model_revision"])
def test_missing_request_field_is_refused(policy, field):
    r = request()
    del r[field]
    with pytest.raises(ReleaseDenied, match="missing required field"):
        check_release(r, policy_path=policy)


def test_ineligible_model_and_environment_are_refused(policy):
    with pytest.raises(ReleaseDenied, match="model not eligible"):
        check_release(request(model_id="gpt-4"), policy_path=policy)
    with pytest.raises(ReleaseDenied, match="environment not eligible"):
        check_release(request(environment="nethack"), policy_path=policy)


def test_zero_episodes_and_empty_purpose_are_refused(policy):
    with pytest.raises(ReleaseDenied, match="episode count"):
        check_release(request(episodes=0), policy_path=policy)
    with pytest.raises(ReleaseDenied, match="scientific purpose"):
        check_release(request(purpose="   "), policy_path=policy)


def test_external_services_and_online_weights_are_refused(policy):
    with pytest.raises(ReleaseDenied, match="external services"):
        check_release(request(cost_evidence=evidence(external_services_used=["openai"])),
                      policy_path=policy)
    with pytest.raises(ReleaseDenied, match="offline cache"):
        check_release(request(cost_evidence=evidence(offline_weights=False)), policy_path=policy)


def test_present_chargeback_fields_are_refused(policy):
    with pytest.raises(ReleaseDenied, match="bills"):
        check_release(request(cost_evidence=evidence(chargeback_fields_present=True)),
                      policy_path=policy)


@pytest.mark.parametrize("key", ["script_sha256", "policies", "episodes_per_task", "seed_base"])
def test_incomplete_job_manifest_is_refused(policy, key):
    m = request()["job_manifest"]
    del m[key]
    with pytest.raises(ReleaseDenied, match=key):
        check_release(request(job_manifest=m), policy_path=policy)


# ----------------------------------------------------------------- binding checked at execution

def test_execution_verification_accepts_a_matching_job(policy):
    rel = check_release(request(), policy_path=policy)
    assert verify_at_execution(rel, {"host": HOST + ".edc.nam.gm.com",
                                     "endpoint": "http://127.0.0.1:8123/v1",
                                     "job_manifest": rel["job_manifest"]})


def test_execution_verification_catches_a_host_drift(policy):
    rel = check_release(request(), policy_path=policy)
    with pytest.raises(ReleaseDenied, match="dispatched to"):
        verify_at_execution(rel, {"host": "dcwipphhgc214",
                                  "endpoint": "http://127.0.0.1:8123/v1",
                                  "job_manifest": rel["job_manifest"]})


def test_execution_verification_catches_an_endpoint_drift(policy):
    rel = check_release(request(), policy_path=policy)
    with pytest.raises(ReleaseDenied):
        verify_at_execution(rel, {"host": HOST, "endpoint": "https://api.openai.com/v1",
                                  "job_manifest": rel["job_manifest"]})


def test_execution_verification_catches_a_manifest_drift(policy):
    rel = check_release(request(), policy_path=policy)
    drifted = dict(rel["job_manifest"], script_sha256="d" * 64)
    with pytest.raises(ReleaseDenied, match="script_sha256"):
        verify_at_execution(rel, {"host": HOST, "endpoint": "http://127.0.0.1:8123/v1",
                                  "job_manifest": drifted})


# ----------------------------------------------------------------- the live repository state

def test_the_real_repository_policy_is_still_locked():
    from pathlib import Path
    pol = Path(__file__).resolve().parents[2] / "configs" / "execution_policy.json"
    assert pol.exists()
    d = json.loads(pol.read_text())
    assert not any(d.get(f) for f in ("live_model_calls", "gpu_execution", "uploads",
                                      "paid_api_fallback"))
