"""Portable synthetic acceptance, not validation of historical model experiments."""

from __future__ import annotations

import csv
import json
import sqlite3
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from evidence_audit.closed_loop_validator import oracle_tables, validate_model
from evidence_audit.public_panel import PanelInvalid, PublicStudy
from evidence_audit.strict_metrics import compare_metrics
from followup24 import interface as ix
from followup24.audit_evidence import Oracle
from followup24.stage_d import apply_reply
from rehab_benchmark.environment import DoseEnvironment, Episode
from rehab_benchmark.model import Parameters
from rehab_benchmark.representations import canonical_hash

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def synthetic_run(tmp_path):
    run, atlas = tmp_path / "run", tmp_path / "atlas"
    stage = run / "stage_d"
    stage.mkdir(parents=True)
    atlas.mkdir()
    e = Episode(
        "fixture-eval-4a921",
        "synthetic-patient",
        1,
        Parameters(b=1, D=2, kappa=0.3, tau=4, sigma=0.1, q=0.05),
        (0.0, 1.0, 3.0),
        (0, 1, 2),
        0.5,
        3,
        zero_is_research_action=True,
    )
    item = dict(
        index=0, key=e.key, env_seed=123, patient_cluster=e.patient_cluster, split="synthetic_only"
    )
    plan = dict(episodes=[item], ids=[])
    steps, metrics = [], []
    journal = sqlite3.connect(stage / "journal_fixture.sqlite")
    journal.execute("create table calls (id text primary key, state text, reply text)")
    for agent in ix.AGENTS:
        for view in ix.VIEWS:
            env = DoseEnvironment(e, 123, "strict")
            units, outcomes, saved = [], [], []
            for t in range(3):
                record = env.observe()
                rid = f"d/00/{agent}/{view}/{t:02d}"
                reply = dict(
                    raw=json.dumps({"normalized_dose": ix.uniform_dose(record)})
                    if t == 0
                    else "invalid output",
                    error=None,
                    input_tokens=10,
                    output_tokens=3,
                )
                if t == 2:
                    reply.update(raw="", error="synthetic service failure")
                tax, source, info = apply_reply(env, record, reply)
                row = dict(
                    id=rid,
                    episode_index=0,
                    agent=agent,
                    view=view,
                    step=t,
                    record_sha256=canonical_hash(record),
                    **reply,
                    taxonomy=tax or "valid",
                    executed_source=source,
                    executed_units=info["executed_units"],
                    outcome=info["outcome"],
                    budget_before=info["budget_before"],
                    budget_after=info["budget_after"],
                )
                steps.append(row)
                saved.append(row)
                units.append(info["executed_units"])
                outcomes.append(info["outcome"])
                plan["ids"].append(rid)
                journal.execute(
                    "insert into calls values (?, ?, ?)", (rid, "response_saved", json.dumps(reply))
                )
            oracle = Oracle(e)
            value = sum(oracle.a[t, e.action_units.index(u)] for t, u in enumerate(units))
            metrics.append(
                dict(
                    episode_index=0,
                    system=f"llm/{agent}/{view}",
                    expected_utility=e.parameters.b + value / 3,
                    regret=(oracle.value - value) / 3,
                    realized_utility=float(np.mean(outcomes)),
                    fallback_steps=sum(r["executed_source"] != "model" for r in saved),
                    input_tokens=30,
                    output_tokens=9,
                )
            )
    journal.commit()
    journal.close()
    (stage / "request_plan.restricted.json").write_text(json.dumps(plan))
    (stage / "steps_fixture.jsonl").write_text("".join(json.dumps(r) + "\n" for r in steps))
    metric_path = stage / "episode_metrics_fixture.restricted.csv"
    with metric_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    (run / "release.json").write_text(json.dumps({"models": {"fixture": {}}}))
    (atlas / "episodes.privileged.json").write_text(json.dumps({"episodes": [asdict(e)]}))
    pd.DataFrame([dict(key=e.key, patient_cluster=e.patient_cluster)]).to_parquet(
        atlas / "episode_meta.parquet"
    )
    return run, atlas, plan, {e.key: e}, steps, metrics, metric_path


def test_synthetic_replay_with_invalid_outputs_and_service_failure(synthetic_run):
    run, atlas, plan, episodes, _, _, _ = synthetic_run
    result, rows = validate_model(run, atlas, "fixture", plan, episodes, {})
    assert not result["failures"], result
    assert len(rows) == 4 and all(r["fallback_steps"] == 2 for r in rows)
    assert result["checks"]["trajectory_replay"]["actions_rederived"] == 12
    e = episodes["fixture-eval-4a921"]
    assert np.allclose(oracle_tables(e)[0], Oracle(e).a, atol=1e-12)


@pytest.mark.parametrize(
    "mutation",
    [
        "clean",
        "outcome_nan",
        "raw",
        "taxonomy",
        "tokens",
        "units",
        "state",
        "missing_step",
        "duplicate_step",
        "journal_extra",
        "journal_uncertain",
        "metric_nan",
        "metric_missing",
        "metric_duplicate",
        "absent_model",
    ],
)
def test_real_cli_from_other_working_directory(synthetic_run, tmp_path, mutation):
    run, atlas, _, _, steps, _, metric_path = synthetic_run
    if mutation in {"outcome_nan", "raw", "taxonomy", "tokens", "units", "state"}:
        field, value = {
            "outcome_nan": ("outcome", float("nan")),
            "raw": ("raw", "changed"),
            "taxonomy": ("taxonomy", "bad"),
            "tokens": ("output_tokens", 99),
            "units": ("executed_units", 2),
            "state": ("record_sha256", "0" * 64),
        }[mutation]
        steps[0][field] = value
    if mutation == "missing_step":
        steps.pop()
    if mutation == "duplicate_step":
        steps.append(dict(steps[0]))
    (run / "stage_d/steps_fixture.jsonl").write_text("".join(json.dumps(r) + "\n" for r in steps))
    if mutation.startswith("journal_"):
        with sqlite3.connect(run / "stage_d/journal_fixture.sqlite") as con:
            if mutation == "journal_extra":
                con.execute("insert into calls values ('extra', 'response_saved', '{}')")
            else:
                con.execute("update calls set state='reserved' where id=?", (steps[0]["id"],))
    if mutation.startswith("metric_"):
        rows = list(csv.DictReader(metric_path.open()))
        if mutation == "metric_nan":
            rows[0]["regret"] = "nan"
        elif mutation == "metric_missing":
            for row in rows:
                del row["regret"]
        else:
            rows.append(dict(rows[0]))
        with metric_path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    if mutation == "absent_model":
        (run / "release.json").write_text(json.dumps({"models": ["fixture", "missing"]}))
    out = tmp_path / "acceptance.json"
    result = subprocess.run(
        [
            sys.executable,
            str(REPO / "evidence_audit/closed_loop_validator.py"),
            "--run-dir",
            str(run),
            "--atlas-run",
            str(atlas),
            "--out",
            str(out),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if mutation == "clean":
        assert result.returncode == 0, result.stderr + result.stdout
        assert json.loads(out.read_text())["verdict"] == "pass"
    else:
        assert result.returncode != 0, mutation


@pytest.mark.parametrize("value", ["", "nan", "inf", "-inf", "missing"])
def test_missing_and_nonfinite_metrics_are_not_agreement(synthetic_run, value):
    *_, metrics, path = synthetic_run
    rows = [dict(r) for r in metrics]
    for r in rows:
        if value == "missing":
            del r["regret"]
        else:
            r["regret"] = value
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    assert not compare_metrics(path, metrics)["pass"]


@pytest.mark.parametrize(
    "mutation",
    ["clean", "wrong_seed", "missing_tape", "wrong_tag", "duplicate_expected", "undeclared"],
)
def test_frozen_panel_manifest_is_not_inferred_from_successes(tmp_path, mutation):
    directory = tmp_path / "condition"
    directory.mkdir()
    (directory / "t_run_0.json").write_text(
        json.dumps(
            dict(task="t", ha_episode_seed=1, progression=0.5, failed_candidates=[], tag="frozen")
        )
    )
    (directory / "t_run_0.csv").write_text("Action\nmove\n")
    condition = dict(
        directory="condition", worlds=[dict(task="t", seed=1)], metadata={"tag": "frozen"}
    )
    if mutation == "wrong_seed":
        condition["worlds"][0]["seed"] = 2
    if mutation == "duplicate_expected":
        condition["worlds"] *= 2
    if mutation == "missing_tape":
        (directory / "t_run_0.csv").unlink()
    if mutation == "wrong_tag":
        condition["metadata"]["tag"] = "other"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            dict(
                schema="public_panel_manifest_v1",
                design_source="synthetic-frozen-design",
                conditions=[condition],
            )
        )
    )
    if mutation == "clean":
        assert PublicStudy(tmp_path, manifest).receipt()["rows"] == 1
    elif mutation == "undeclared":
        with pytest.raises(PanelInvalid):
            PublicStudy(tmp_path, manifest).load(tmp_path / "unlisted")
    else:
        with pytest.raises(PanelInvalid):
            PublicStudy(tmp_path, manifest)


@pytest.fixture
def main_study(synthetic_run):
    import hashlib

    from followup24.permissions import ordinary_context
    from harness_attr.score import closed_rows
    from harness_attr.study import CLOSED_CONDITIONS, build_first, committed, default_units

    run, atlas, original_plan, episodes, *_ = synthetic_run
    e = episodes["fixture-eval-4a921"]
    item = dict(original_plan["episodes"][0], split="known_patient_task")
    meta = [
        dict(
            key=e.key,
            patient_cluster=e.patient_cluster,
            eval_split="known_patient_task",
            task_code=1,
        ),
        dict(
            key="training-only", patient_cluster="training-patient", pool="train", validation=False
        ),
    ]
    pd.DataFrame(meta).to_parquet(atlas / "episode_meta.parquet")
    ctx = dict(
        label="task/1",
        candidate_keys=["training-only"],
        candidates=[asdict(Parameters(1.2, 1.6, 0.2, 3, 0.1, 0.05))],
        candidate_probabilities=[1.0],
        gap_values=[1.0, 3.0],
        gap_probabilities=[0.5, 0.5],
    )
    priors = {"task/1": ctx}
    assert ordinary_context(meta[0], priors) == ctx
    (run / "priors.restricted.json").write_text(json.dumps(priors))
    (run / "episodes.restricted.json").write_text(json.dumps([item]))
    (run / "steps").mkdir()
    (run / "journals").mkdir()
    ids = []
    for condition in CLOSED_CONDITIONS:
        rows = []
        with sqlite3.connect(run / "journals" / f"closed_{condition}_fixture.sqlite") as con:
            con.execute(
                "create table calls (id text primary key, state text, request text, reply text, reserve integer, batch text)"
            )
            con.execute("create table metadata (id integer primary key, body text)")
            con.execute("insert into metadata values (1, '{}')")
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    env = DoseEnvironment(e, item["env_seed"], "strict")
                    for t in range(3):
                        record = env.observe()
                        tool = (
                            ix.tool_output(record, ctx, e.initialization)
                            if agent == "m1_tool"
                            else None
                        )
                        req = build_first(
                            condition, agent, view, record, ctx, tool, e.initialization
                        )
                        reply = dict(
                            raw=json.dumps({"normalized_dose": ix.uniform_dose(record)})
                            if t == 0
                            else "<think>test</think>invalid",
                            error=None,
                            input_tokens=12,
                            output_tokens=4,
                        )
                        c = committed(reply)
                        tax = ix.taxonomy(record, c)
                        default = default_units(
                            condition.rsplit("_", 1)[1], record, e, item["env_seed"]
                        )
                        units = ix.executed_units(record, c["raw"]) if tax is None else default
                        source = (
                            "model" if tax is None else "default_" + condition.rsplit("_", 1)[1]
                        )
                        _, _, _, info = env.step({"normalized_dose": units * record.dose_unit})
                        rid = f"c/{condition}/00/{agent}/{view}/{t:02d}"
                        ids.append(rid)
                        rows.append(
                            dict(
                                id=rid,
                                condition=condition,
                                episode_index=0,
                                agent=agent,
                                view=view,
                                step=t,
                                record_sha256=canonical_hash(record),
                                **c,
                                taxonomy=tax or "valid",
                                executed_source=source,
                                executed_units=units,
                                outcome=info["outcome"],
                                budget_before=info["budget_before"],
                                budget_after=info["budget_after"],
                                default_units=default,
                                tool_recommended_dose=tool["recommended_normalized_dose_now"]
                                if tool
                                else None,
                            )
                        )
                        con.execute(
                            "insert into calls values (?, 'response_saved', ?, ?, 16, 'fixture')",
                            (rid, json.dumps(req), json.dumps(reply)),
                        )
        (run / "steps" / f"{condition}_fixture.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows)
        )
    plan_path = run / "closed_loop_plan.restricted.json"
    plan_path.write_text(json.dumps(dict(conditions=list(CLOSED_CONDITIONS), ids=ids)))
    release = dict(
        planned_models=["fixture"],
        stages={
            "closed_loop": {
                "request_plan_sha256": hashlib.sha256(plan_path.read_bytes()).hexdigest()
            }
        },
    )
    (run / "release.json").write_text(json.dumps(release))
    rows, _ = closed_rows(run, atlas, "fixture")
    with (run / "closed_episodes.restricted.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return run, atlas


@pytest.mark.parametrize(
    "mutation", ["clean", "request", "default", "missing_condition", "metric", "extra_model"]
)
def test_main_study_scope_and_fallback_replay(main_study, mutation):
    from evidence_audit.harness_closed_validator import validate

    run, atlas = main_study
    if mutation == "request":
        with sqlite3.connect(run / "journals/closed_nolist_free_uniform_fixture.sqlite") as con:
            con.execute("update calls set request='{}'")
    if mutation in {"default", "missing_condition"}:
        path = run / "steps/nolist_free_uniform_fixture.jsonl"
        if mutation == "missing_condition":
            path.unlink()
        else:
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            rows[0]["default_units"] += 1
            path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    if mutation == "metric":
        p = run / "closed_episodes.restricted.csv"
        p.write_text(p.read_text().replace("measured_regret", "absent_regret"))
    if mutation == "extra_model":
        p = run / "release.json"
        r = json.loads(p.read_text())
        r["planned_models"].append("missing")
        p.write_text(json.dumps(r))
    if mutation == "clean":
        result = validate(run, atlas)
        assert result["verdict"] == "pass" and result["episode_metric_rows"] == 20
    else:
        with pytest.raises((ValueError, KeyError, FileNotFoundError)):
            validate(run, atlas)


def test_conditional_statistics_validate_inputs_and_keep_run_effects():
    from evidence_audit.conditional_inference import interval

    m, f = np.array([[1.0] * 20, [-1.0] * 20]), np.zeros((2, 20))
    conditional = interval(m, f, ["t"] * 20, draws=300)
    crossed = interval(m, f, ["t"] * 20, draws=300, method="crossed_run")
    assert conditional["ci95"] == [0, 0]
    assert crossed["ci95"][0] < -0.9 and crossed["ci95"][1] > 0.9
    with pytest.raises(ValueError):
        interval(m, f, ["t"])
    m[0, 0] = np.nan
    with pytest.raises(ValueError):
        interval(m, f, ["t"] * 20)


def test_atlas_self_hash_is_not_an_independent_anchor(synthetic_run):
    import hashlib

    from evidence_audit.verify_atlas import verify

    run, atlas, plan, episodes, *_ = synthetic_run
    e = next(iter(episodes.values()))
    item = dict(plan["episodes"][0], task_code=e.task_code, split="known_patient_task")
    (run / "selection.restricted.json").write_text(json.dumps({"stage_d": [item]}))
    pd.DataFrame(
        [
            dict(
                key=e.key,
                patient_cluster=e.patient_cluster,
                task_code=e.task_code,
                test_patient=False,
                test_task=False,
            )
        ]
    ).to_parquet(atlas / "episode_meta.parquet")
    files = {
        name: {"sha256": hashlib.sha256((atlas / name).read_bytes()).hexdigest()}
        for name in ("episode_meta.parquet", "episodes.privileged.json")
    }
    manifest = atlas / "manifest.json"
    manifest.write_text(json.dumps({"files": files}))
    anchor = hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert verify(atlas, run, anchor)["verdict"] == "pass"
    assert verify(atlas, run, "0" * 64)["verdict"] == "fail"
    del files["episodes.privileged.json"]["sha256"]
    manifest.write_text(json.dumps({"files": files}))
    assert (
        verify(atlas, run, hashlib.sha256(manifest.read_bytes()).hexdigest())["verdict"] == "fail"
    )


def test_failed_process_launch_releases_reservation(tmp_path, monkeypatch):
    from evidence_audit import guards

    monkeypatch.setattr(guards, "RESERVATION_PATH", tmp_path / "slot.lock")
    ledger = guards.Ledger(tmp_path / "launch.jsonl", "synthetic")
    with pytest.raises(FileNotFoundError):
        guards.run_job(
            ledger,
            job="absent",
            purpose="failure test",
            question="cleanup?",
            stopping_rule="one attempt",
            argv=[str(tmp_path / "no-executable")],
            expected_seconds=1,
        )
    with guards.reservation(purpose="after failed launch"):
        pass
    assert json.loads(ledger.path.read_text())["status"] == "failed"


def test_address_space_hard_limit_is_preserved(tmp_path):
    import resource

    from evidence_audit import guards

    before = resource.getrlimit(resource.RLIMIT_AS)
    with guards.supervise(
        guards.Ledger(tmp_path / "limit.jsonl", "fixture"),
        job="limit",
        purpose="preserve caller",
        question="hard limit?",
        stopping_rule="one context",
        expected_seconds=1,
        reserve=False,
    ):
        pass
    assert resource.getrlimit(resource.RLIMIT_AS) == before


def test_public_endpoints_and_figure_use_complete_manifest(tmp_path, monkeypatch):
    from evidence_audit.candidate_assets import main as assets
    from evidence_audit.endpoints_v2 import MODELS, TAG
    from evidence_audit.endpoints_v2 import main as endpoints
    from evidence_audit.recompute_contrasts import main as sensitivity

    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mplcache"))
    from evidence_audit.figures_paired import main as figure

    conditions = []
    for env, ep, n, policies in (
        ("babyai", 32, 160, ("expert", "benchmark", "random_valid")),
        ("crafter", 128, 128, ("random_valid", "benchmark")),
    ):
        prefix = "" if env == "babyai" else "crafter/"
        worlds = [
            dict(task=f"task{i // 32}" if env == "babyai" else "craft", seed=i) for i in range(n)
        ]
        specs = [
            (f"results_{model}__ep{ep}{TAG}{suffix}_{policy}", 0.4)
            for model in MODELS.values()
            for suffix in ("", "__rep1")
            for policy in policies
        ]
        specs += [
            (f"results_null-agent__ep{ep}{TAG}{suffix}_{policies[0]}", 0.2)
            for suffix in ([""] if env == "babyai" else ["", "__fr1", "__fr2", "__fr3", "__fr4"])
        ]
        # Full manuscript path, not only headline endpoints. All secondary
        # conditions must be present in the same trusted synthetic manifest.
        specs += [
            (f"results_null-agent__ep{ep}{TAG}_{policy}", 0.2)
            for policy in ("benchmark", "random_valid", "sticky")
            if policy != policies[0]
        ]
        if env == "babyai":
            specs += [
                ("results_null-agent__ep32__seedc20260921r0_expert", 0.2),
                ("results_null-agent__ep32__seedc20260921r0__vis0_expert", 0.2),
            ]
        for name, value in specs:
            rel = prefix + name
            directory = tmp_path / rel
            directory.mkdir(parents=True)
            for w in worlds:
                path = directory / f"t_run_{w['seed']:03d}.json"
                path.write_text(
                    json.dumps(
                        dict(
                            task=w["task"],
                            ha_episode_seed=w["seed"],
                            progression=value,
                            failed_candidates=[],
                            ha_expert_invocations=1,
                            ha_expert_exceptions=0,
                            fixture=True,
                        )
                    )
                )
                path.with_suffix(".csv").write_text("Action\nmove\n")
            conditions.append(dict(directory=rel, worlds=worlds, metadata={"fixture": True}))
    manifest = tmp_path / "frozen.json"
    manifest.write_text(
        json.dumps(
            dict(
                schema="public_panel_manifest_v1",
                design_source="synthetic predeclared identities, not empirical panels",
                conditions=conditions,
            )
        )
    )
    args = ["--root", str(tmp_path), "--panel-manifest", str(manifest)]
    assert endpoints(args + ["--out", str(tmp_path / "endpoints.json")]) == 0
    assert sensitivity(args + ["--out", str(tmp_path / "sensitivity.json")]) == 0
    assert figure(args + ["--out", str(tmp_path / "figure.pdf")]) == 0
    paper = tmp_path / "source_paper"
    paper.mkdir()
    (paper / "macros_paired.tex").write_text("synthetic stale manuscript; never empirical")
    candidate = tmp_path.parent / (tmp_path.name + "_candidate")
    assert (
        assets(
            args
            + [
                "--paper", str(paper), "--out-dir", str(candidate),
            ]
        )
        == 0
    )
    asset_lineage = json.loads((candidate / "lineage.json").read_text())
    candidate_receipt = json.loads((candidate / "candidate_receipt.json").read_text())
    assert candidate_receipt["status"] == "generated_not_manuscript_acceptance"
    assert len(candidate_receipt["seven_boundaries_unrounded"]) == 7
    assert any(not r["matches_source"] for r in candidate_receipt["assets"])
    assert (paper / "macros_paired.tex").read_text() == "synthetic stale manuscript; never empirical"
    macros = (candidate / "macros_paired.tex").read_text()
    for name, value in asset_lineage["unrounded_macro_values"].items():
        printed = ("%+.3f" if "Minus" in name else "%.3f") % value
        assert "\\newcommand{\\%s}{%s}" % (name, printed) in macros
    assert asset_lineage["validation"]["conditions"] == 33
    assert asset_lineage["validation"]["rows"] == 4800
    assert asset_lineage["unrounded_macro_values"]["BabyLlamaBenchLo"] == pytest.approx(0.4)
    assert asset_lineage["unrounded_macro_values"]["BabyNullExpertUnmodHi"] == pytest.approx(0.2)
    assert "babyai/expert_by_task" in asset_lineage["floors"]
    assert (
        asset_lineage["uncertainty_scope"]["general_run_population_coverage"] == "not established"
    )
    # Exercise the independent new-paper gate with the actual generator and
    # complete synthetic 33-condition/4,800-record panel, not a mocked success.
    import shutil

    from evidence_audit.manuscript_acceptance import ASSETS
    from evidence_audit.manuscript_acceptance import main as accept_paper

    for name in ASSETS:
        target = paper / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(candidate / name, target)
    (paper / "main.tex").write_text("\\input{macros_paired}\n")
    acceptance = tmp_path.parent / (tmp_path.name + "_paper_acceptance")
    assert accept_paper(args + ["--paper", str(paper), "--out-dir", str(acceptance)]) == 0
    assert json.loads((acceptance / "acceptance.json").read_text())["status"] == (
        "paired_assets_pass_not_full_manuscript_acceptance"
    )
    result = json.loads((tmp_path / "endpoints.json").read_text())
    assert len(result["endpoints"]) == 4
    assert {r["floor_replicates"] for r in result["endpoints"]} == {1, 5}
    assert all(r["difference"] == pytest.approx(0.2) for r in result["endpoints"])
    lineage = json.loads((tmp_path / "figure.lineage.json").read_text())
    assert all(r["model_replicates"] == 2 for r in lineage["panels"])
    # Coordinately change every condition's seed. Counts and joins still match,
    # but the design identities do not. Neither endpoint nor figure may be emitted.
    for condition in conditions:
        path = next((tmp_path / condition["directory"]).glob("*_run_000.json"))
        r = json.loads(path.read_text())
        r["ha_episode_seed"] = 99999
        path.write_text(json.dumps(r))
    for main, name in ((endpoints, "bad.json"), (figure, "bad.pdf")):
        with pytest.raises(PanelInvalid):
            main(args + ["--out", str(tmp_path / name)])
        assert not (tmp_path / name).exists()
