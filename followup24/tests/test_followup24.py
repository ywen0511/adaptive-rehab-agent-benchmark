"""Scientific-invariant tests for followup24_v1 (CPU only, synthetic fixtures, no model calls)."""

from __future__ import annotations

import gzip
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from followup24 import audit_evidence as ae
from followup24 import feedback_diagnostic as fd
from followup24 import permissions as pm
from rehab_benchmark.environment import DoseEnvironment, Episode
from rehab_benchmark.model import Parameters
from rehab_benchmark.planning import FinitePriorPlanner, PlanningPrior
from rehab_benchmark.policies import Baseline, exact_oracle
from rehab_benchmark.representations import render_vector

SPLITS = fd.SPLITS


def episode(key, patient, task=0, b=1.0, D=0.2, kappa=0.05, tau=10.0, budget=32):
    gaps = (0.0,) + tuple(1.0 + (i % 3) * 1.5 for i in range(15))
    return Episode(key, patient, task, Parameters(b, D, kappa, tau, 0.3, 0.01), gaps, (1, 2, 4), 0.05, budget,
                   history_length=16, provenance="synthetic_test")


def synthetic_atlas(tmp_path):
    rows, plan = [], []
    rng = np.random.default_rng(0)
    idx = 0
    for pool, split, n in (("train", None, 40), ("train", "known_patient_task", 6), ("new_patient", "new_patient", 6),
                           ("new_task", "new_task", 6), ("new_patient_new_task", "new_patient_new_task", 6)):
        for i in range(n):
            task = int(rng.integers(0, 3)) if pool in ("train", "new_patient") else 3
            e = episode(f"atlas_{idx:05d}", f"atlas_patient_{idx:04d}", task, b=float(rng.uniform(0.5, 1.5)),
                        D=float(rng.uniform(0.05, 0.4)), kappa=float(rng.uniform(0.01, 0.1)), tau=float(rng.uniform(3, 30)))
            d = {**e.__dict__, "parameters": e.parameters.__dict__, "gaps": list(e.gaps), "action_units": list(e.action_units)}
            plan.append(d)
            rows.append({"key": e.key, "patient_cluster": e.patient_cluster, "task_code": task, "pool": pool,
                         "validation": bool(pool == "train" and split is None and i < 5), "eval_split": split,
                         "source_episode_sha256": f"s{idx}"})
            idx += 1
    atlas = tmp_path / "atlas"
    atlas.mkdir()
    (atlas / "episodes.privileged.json").write_text(json.dumps({"episodes": plan}))
    pd.DataFrame(rows).to_parquet(atlas / "episode_meta.parquet", index=False)
    return atlas


# ------------------------------------------------------------------ permissions

def test_prior_pool_membership_excludes_validation_nontrain_and_evaluated_patients():
    meta = [{"key": "a", "pool": "train", "validation": False, "patient_cluster": "p1"},
            {"key": "b", "pool": "train", "validation": True, "patient_cluster": "p2"},
            {"key": "c", "pool": "new_patient", "validation": False, "patient_cluster": "p3"},
            {"key": "d", "pool": "train", "validation": False, "patient_cluster": "p4"}]
    assert pm.prior_pool(meta) == ["a", "d"]
    assert pm.prior_pool(meta, frozenset({"p4"})) == ["a"]


def test_priors_have_no_own_fit_and_truth_guard_rejects_same_patient(tmp_path):
    atlas = synthetic_atlas(tmp_path)
    episodes, meta = ae.load_atlas(atlas)
    rows = meta.to_dict("records")
    by_key = {m["key"]: m for m in rows}
    evaluated = [m for m in rows if m["eval_split"]]
    priors = pm.build_priors(episodes, rows, {m["patient_cluster"] for m in evaluated})
    for m in evaluated:
        ctx = pm.ordinary_context(m, priors)
        assert len(ctx["candidates"]) <= pm.K and "own_fit" not in ctx["label"]
        pm.assert_no_truth(ctx, episodes[m["key"]], by_key)
    leaky = pm.build_priors(episodes, rows, set())  # KPT patients remain in the pool here
    kpt = [m for m in evaluated if m["eval_split"] == "known_patient_task"]
    bad = 0
    for m in kpt:
        try:
            pm.assert_no_truth(pm.ordinary_context(m, leaky), episodes[m["key"]], by_key)
        except ValueError:
            bad += 1
    assert bad == len(kpt)  # without patient exclusion every small-pool KPT prior contains its own truth
    fake = {**pm.ordinary_context(kpt[0], leaky), "candidate_keys": [kpt[0]["key"]]}
    with pytest.raises(ValueError):
        pm.assert_no_truth(fake, episodes[kpt[0]["key"]], by_key)


def test_excluding_retriever_requires_and_enforces_trusted_exclusion():
    corpus = [{"case_id": f"c{i}", "source_key": f"e{i % 3}", "task_code": 0, "planned_visits": 16,
               "initial_budget_units": 32, "max_units": 4, "observed_outcomes": [1.0] * 16, "dose_schedule": [0.1] * 16}
              for i in range(9)]
    r = pm.ExcludingRetriever(corpus, {"e0": "p0", "e1": "p0", "e2": "p2"})
    record = DoseEnvironment(episode("e0", "p0"), 1).observe()
    with pytest.raises(ValueError):
        r.query(record, True, exclude_episode_key="", exclude_patient="p0")
    got = r.query(record, True, exclude_episode_key="e0", exclude_patient="p0")
    assert got and all(c["source_key"] == "e2" for c in got)
    assert "e0" not in json.dumps(render_vector(record))  # identity is never rendered


def test_historical_retriever_has_no_self_exclusion_probe():
    code = os.environ.get("REHAB_GM_STUDY_CODE")
    if not code:
        pytest.skip("historical GM study code path not supplied")
    sys.path.insert(0, code)
    from fullstudy.agents import Retriever  # historical module, pure NumPy

    corpus = [{"case_id": f"c{i}", "source_key": "self" if i == 0 else f"o{i}", "task_code": 0, "planned_visits": 16,
               "initial_budget_units": 32, "max_units": 4, "observed_outcomes": [1.0 + i] * 16,
               "dose_schedule": [0.1] * 16} for i in range(6)]
    record = DoseEnvironment(episode("self", "p"), 1).observe()
    returned = [c["source_key"] for c in Retriever(corpus).query(record, task_known=True)]
    assert "self" in returned  # confirms the missing exclusion in v1


# ---------------------------------------------------------------- planners

def two_candidate_prior():
    cands = (Parameters(1.0, 0.05, 0.01, 5.0, 0.3, 0.01), Parameters(1.0, 0.6, 0.2, 40.0, 0.3, 0.01))
    return PlanningPrior(cands, (1.0, 3.0), (0.5, 0.5), "deterministic", (0.5, 0.5))


def record_with_history(outcomes):
    e = episode("x", "p", budget=40)
    env = DoseEnvironment(e, 3, "strict")
    for y in outcomes:
        env.step({"normalized_dose": 0.1})
    rec = env.observe()
    hist = list(rec.history)
    real = [i for i, p in enumerate(rec.padding_mask) if p]
    for i, y in zip(real, outcomes):
        v, g, d, _ = hist[i]
        hist[i] = (v, g, d, y)
    return rec.__class__(**{**rec.__dict__, "history": tuple(hist)})


def test_fixed_and_posterior_planners_differ_only_in_mixture_weights():
    prior = two_candidate_prior()
    low, high = record_with_history([0.2] * 6), record_with_history([3.0] * 6)
    fixed, post = (FinitePriorPlanner("prior_unknown_schedule", prior), FinitePriorPlanner("posterior_unknown_schedule", prior))
    actions = {}
    for name, rec in (("low", low), ("high", high)):
        for p in (fixed, post):
            actions[(name, p.policy_id)] = p.act(render_vector(rec), "vector")["normalized_dose"]
            if p is fixed:
                assert p.diagnostics["planning_probabilities"] == [0.5, 0.5]
        assert fixed.diagnostics["posterior"] == post.diagnostics["posterior"]  # identical candidate filters
        assert post.diagnostics["planning_probabilities"] == post.diagnostics["posterior"]
    assert actions[("low", "prior_unknown_schedule")] == actions[("high", "prior_unknown_schedule")]
    single = PlanningPrior(prior.candidates[:1], prior.gap_values, prior.gap_probabilities, "deterministic", (1.0,))
    a = FinitePriorPlanner("prior_unknown_schedule", single).act(render_vector(high), "vector")
    b = FinitePriorPlanner("posterior_unknown_schedule", single).act(render_vector(high), "vector")
    assert a == b


# ------------------------------------------------------------------- audit

def test_neumaier_sum_reproduces_python312_builtin_sum():
    gaps = (0.0, 0.0394059043981, 0.7323383277429, 2.909737388609)
    assert ae.neumaier_sum(gaps) == 3.68148162075
    if sys.version_info >= (3, 12):
        assert ae.neumaier_sum(gaps) == sum(gaps)


def test_oracle_table_matches_exact_oracle_and_losses_telescope():
    e = episode("o", "p", D=0.3, kappa=0.08, tau=12.0, budget=30)
    orc = ae.Oracle(e)
    assert abs(orc.value - exact_oracle(e)[1]) < 1e-12
    env = DoseEnvironment(e, 5, "strict")
    policy = Baseline("front_loaded", np.random.default_rng(0), 0.0)
    total, value = 0.0, 0.0
    while not env.terminated:
        rec = env.observe()
        u = int(round(policy.act(render_vector(rec), "vector")["normalized_dose"] / e.dose_unit))
        j = e.action_units.index(u)
        total += orc.V[rec.visit, rec.remaining_budget_units] - orc.a[rec.visit, j] - orc.V[rec.visit + 1, rec.remaining_budget_units - u]
        value += orc.a[rec.visit, j]
        env.step({"normalized_dose": u * e.dose_unit})
    assert abs(total - (orc.value - value)) < 1e-10 and total >= -1e-12


@pytest.mark.parametrize("raw", ['{"normalized_dose": 0.1}', '{"normalized_dose": 0.15}', '{"normalized_dose": 0.2}',
                                 "not json", '{"normalized_dose": true}', '{"normalized_dose": 5.0}', "",
                                 '{"normalized_dose": 0.1, "normalized_dose": 0.2}', '{"dose": 0.1}'])
def test_audit_validation_replica_matches_environment(raw):
    e = episode("v", "p", budget=17)
    env = DoseEnvironment(e, 1, "fallback")
    for _ in range(3):
        env.step({"normalized_dose": 0.2})
    rec = env.observe()
    _, _, _, info = env.step(raw)
    assert ae.classify(e, rec, raw) == info["violation_reason"]


def write_eval_fixture(root, atlas, tamper=None, drop_last=False):
    episodes, meta = ae.load_atlas(atlas)
    run = root / "runs" / "eval_v1_primary_nonllm"
    run.mkdir(parents=True)
    keys = [m["key"] for m in meta.to_dict("records") if m["eval_split"]][:3]
    steps = {}
    for key in keys:
        e = episodes[key]
        for pol in ("uniform_budget", "front_loaded"):
            for rep in ("vector", "language"):
                env = DoseEnvironment(e, 101, "fallback")
                policy = Baseline(pol, np.random.default_rng(0), 0.0)
                from rehab_benchmark.representations import canonical_hash
                while not env.terminated:
                    rec = env.observe()
                    action = policy.act(render_vector(rec), "vector")
                    _, reward, _, info = env.step(action)
                    steps.setdefault(rec.visit, []).append({
                        "item_id": f"{key}|101|{pol}|{rep}", "episode_key": key, "seed": 101, "policy_id": pol,
                        "representation": rep, "step": rec.visit, "canonical_record_sha256": canonical_hash(rec),
                        "executed_units": info["executed_units"], "executed_action": info["executed_action"],
                        "budget_before": info["budget_before"], "budget_after": info["budget_after"],
                        "outcome": info["outcome"], "reward": reward, "executed_source": "policy", "split": "x"})
    if tamper:
        steps[5][0]["outcome"] += 1e-6
        steps[5][0]["reward"] = steps[5][0]["outcome"] / 16
    last = max(steps)
    for t, rows in steps.items():
        if drop_last and t == last:
            rows = rows[1:]
        with gzip.open(run / f"rows_shard00_step{t:02d}.jsonl.gz", "wt") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    corpus = root / "corpus.jsonl.gz"
    with gzip.open(corpus, "wt") as f:
        f.write(json.dumps({"case_id": "c", "source_key": keys[0]}) + "\n")
    return corpus


@pytest.mark.parametrize("variant", ["clean", "tamper", "drop"])
def test_stream_recompute_detects_tampering_and_missing_rows(tmp_path, variant):
    atlas = synthetic_atlas(tmp_path)
    corpus = write_eval_fixture(tmp_path, atlas, tamper=variant == "tamper", drop_last=variant == "drop")
    out = tmp_path / "audit"
    out.mkdir()
    res = ae.recompute_run(tmp_path, "eval_v1_primary_nonllm", atlas, corpus, out)
    disc = {k: v for k, v in res["discrepancies"].items() if not k.startswith("info_")}
    if variant == "clean":
        assert disc == {} and res["items"] == 12
    elif variant == "tamper":
        assert disc.get("outcome_reconstruction_mismatch") == 1
    else:
        assert disc.get("incomplete_item") == 1


# ----------------------------------------------------- diagnostic + replay

def test_selection_is_one_per_patient_deterministic_and_regret_blind(tmp_path):
    episodes, meta = ae.load_atlas(synthetic_atlas(tmp_path))
    rows = meta.to_dict("records")
    a, b = fd.select(rows), fd.select(list(reversed(rows)))
    assert a == b
    assert len({s["patient_cluster"] for s in a}) == len(a) == 24
    assert {s["split"] for s in a} == set(SPLITS)


def test_diagnostic_replay_passes_and_rejects_rehashed_tampering(tmp_path):
    atlas = synthetic_atlas(tmp_path)
    bundle = tmp_path / "bundle"
    fd.run(atlas, bundle, tmp_path / "report")
    fd.replay(atlas, bundle)
    rows = [json.loads(l) for l in gzip.open(bundle / "trajectories.restricted.jsonl.gz", "rt")]

    def rewrite(mutate, name="trajectories.restricted.jsonl.gz"):
        copy = tmp_path / f"copy_{len(list(tmp_path.iterdir()))}"
        import shutil
        shutil.copytree(bundle, copy)
        mutate(copy)
        man = json.loads((copy / "manifest.json").read_text())
        man["files"][name] = ae.sha256_file(copy / name)
        (copy / "manifest.json").write_text(json.dumps(man))
        with pytest.raises(SystemExit):
            fd.replay(atlas, copy)

    def change_outcome(copy):
        rows[0]["steps"][3]["outcome"] += 0.01
        with gzip.open(copy / "trajectories.restricted.jsonl.gz", "wt") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        rows[0]["steps"][3]["outcome"] -= 0.01

    def drop_trajectory(copy):
        with gzip.open(copy / "trajectories.restricted.jsonl.gz", "wt") as f:
            for r in rows[1:]:
                f.write(json.dumps(r) + "\n")

    def change_aggregate(copy):
        text = (copy / "cpu_feedback.csv").read_text().splitlines()
        parts = text[1].split(",")
        idx = next(i for i, p in enumerate(parts) if p.replace(".", "", 1).replace("-", "", 1).replace("e", "").isdigit() and "." in p)
        parts[idx] = str(float(parts[idx]) + 1e-3)
        text[1] = ",".join(parts)
        (copy / "cpu_feedback.csv").write_text("\n".join(text) + "\n")

    rewrite(change_outcome)
    rewrite(drop_trajectory)
    rewrite(change_aggregate, "cpu_feedback.csv")


def test_supervisor_refuses_budget_overrun(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(json.dumps({"event": "start", "id": "0", "timeout": 1800}) + "\n"
                      + json.dumps({"event": "end", "id": "0", "seconds": 14000}) + "\n")
    proc = subprocess.run([sys.executable, "-m", "followup24.supervise", "--ledger", str(ledger), "--label", "x",
                           "--timeout", "600", "--", sys.executable, "-c", "print(1)"], capture_output=True, text=True)
    assert proc.returncode != 0 and "budget refused" in (proc.stderr + proc.stdout)


def test_posterior_weighting_can_change_actions_in_a_constructed_world():
    """Guards against a vacuous zero feedback gain: the posterior planner is able to act differently."""
    cands = (Parameters(1.0, 0.02, 0.30, 60.0, 0.05, 0.001), Parameters(1.0, 0.60, 0.0, 1.0, 0.05, 0.001))
    prior = PlanningPrior(cands, (1.0,), (1.0,), "deterministic", (0.5, 0.5))
    e = Episode("s", "p", 0, cands[1], (0.0,) + (1.0,) * 11, (1, 4, 8), 0.05, 48, history_length=12)
    env = DoseEnvironment(e, 7, "strict")
    differ = 0
    for t in range(12):
        rec = env.observe()
        fixed = FinitePriorPlanner("prior_unknown_schedule", prior).act(render_vector(rec), "vector")
        post = FinitePriorPlanner("posterior_unknown_schedule", prior).act(render_vector(rec), "vector")
        differ += fixed != post
        env.step({"normalized_dose": 0.2 if t < 4 else post["normalized_dose"]})
    assert differ > 0
