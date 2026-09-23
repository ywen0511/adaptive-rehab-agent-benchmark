"""Synthetic raw evidence, not an acceptance of the historical nine-model results."""

import csv
import hashlib
import json
import sqlite3
from dataclasses import asdict

import pandas as pd
import pytest

from evidence_audit.fixed_history_validator import main, ranking_recovery, summarize, validate
from followup24 import interface as ix
from harness_attr.score import fixed_rows, fixed_summary
from harness_attr.study import FIXED_CONDITIONS, REPAIR_MODES, build_first, committed
from rehab_benchmark.environment import Episode
from rehab_benchmark.model import Parameters


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def csv_write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def fixed_run(tmp_path):
    run, atlas = tmp_path / "run", tmp_path / "atlas"
    run.mkdir()
    atlas.mkdir()
    (run / "journals").mkdir()
    e = Episode(
        "fixture-eval-4a921",
        "fixture-patient",
        1,
        Parameters(1, 2, 0.3, 4, 0.1, 0.05),
        (0.0, 1.0, 3.0, 2.0),
        (0, 1, 2),
        0.5,
        4,
        zero_is_research_action=True,
        history_length=4,
    )
    ctx = dict(
        label="task/1",
        candidate_keys=["train-only"],
        candidates=[asdict(Parameters(1.2, 1.6, 0.2, 3, 0.1, 0.05))],
        candidate_probabilities=[1.0],
        gap_values=[1.0, 3.0],
        gap_probabilities=[0.5, 0.5],
    )
    meta = [
        dict(
            key=e.key,
            patient_cluster=e.patient_cluster,
            eval_split="known_patient_task",
            task_code=1,
        ),
        dict(key="train-only", patient_cluster="train-patient", pool="train", validation=False),
    ]
    pd.DataFrame(meta).to_parquet(atlas / "episode_meta.parquet")
    write(atlas / "episodes.privileged.json", {"episodes": [asdict(e)]})
    write(run / "priors.restricted.json", {"task/1": ctx})
    seed = ix.env_seed("stage_c", e.key)
    records, requests, ids = [], {}, []
    for index, rec in enumerate(ix.uniform_records(e, seed, visits=(1, 3))):
        tool = ix.tool_output(rec, ctx, e.initialization)
        records.append(
            dict(
                index=index,
                key=e.key,
                patient_cluster=e.patient_cluster,
                split="known_patient_task",
                task_code=1,
                env_seed=seed,
                visit=rec.visit,
                prior_label=ctx["label"],
                record=ix.record_to_json(rec),
                tool=tool,
            )
        )
        for condition in FIXED_CONDITIONS:
            for agent in ix.AGENTS:
                for view in ix.VIEWS:
                    rid = f"f/{condition}/{index:02d}/{agent}/{view}/first"
                    requests[rid] = build_first(
                        condition,
                        agent,
                        view,
                        rec,
                        ctx,
                        tool if agent == "m1_tool" else None,
                        e.initialization,
                    )
                    ids += [rid] + [rid.rsplit("/", 1)[0] + "/repair_" + m for m in REPAIR_MODES]
    write(run / "records.restricted.json", records)
    plan = dict(
        stage="fixed_history", conditions=list(FIXED_CONDITIONS), ids=ids, requests=requests
    )
    write(run / "fixed_history_plan.restricted.json", plan)
    sha = hashlib.sha256((run / "fixed_history_plan.restricted.json").read_bytes()).hexdigest()
    models = ["fixture-valid", "fixture-mixed", "fixture-invalid"]
    release = dict(
        planned_models=models,
        models={m: dict(revision="synthetic", manifest_sha256="0" * 64) for m in models},
        stages={"fixed_history": {"request_plan_sha256": sha}},
    )
    write(run / "release.json", release)
    for model in models:
        with sqlite3.connect(run / "journals" / f"fixed_{model}.sqlite") as con:
            con.execute(
                "create table calls (id text primary key, state text, request text, reply text, reserve integer, batch integer)"
            )
            con.execute("create table metadata (id integer primary key, body text)")
            identity = dict(model_id=model, stage="fixed_history", **release["models"][model])
            con.execute(
                "insert into metadata values (1, ?)",
                (json.dumps(dict(identity=identity, plan_ids=ids, plan_sha256=sha)),),
            )
            for rid, req in requests.items():
                _, condition, index, agent, view, _ = rid.split("/")
                rec = ix.record_from_json(records[int(index)]["record"])
                invalid = model == "fixture-invalid" or (model == "fixture-mixed" and index == "00")
                raw = "bad" if invalid else json.dumps({"normalized_dose": ix.uniform_dose(rec)})
                error = None
                if invalid and agent == "direct" and view == "json":
                    raw = '```json\n{"normalized_dose": 0.0}\n```'
                elif invalid and agent == "direct" and view == "english":
                    raw = "<think>unfinished synthetic reasoning"
                elif invalid and agent == "m1_tool" and view == "english":
                    raw, error = None, "synthetic_service_error"
                reply = dict(
                    raw=raw, error=error, input_tokens=10, output_tokens=2, finish_reason="stop"
                )
                con.execute(
                    "insert into calls values (?, 'response_saved', ?, ?, 100, 0)",
                    (rid, json.dumps(req), json.dumps(reply)),
                )
                if invalid and "enum" not in condition:
                    for mode in REPAIR_MODES:
                        rep = dict(
                            reply,
                            error=None,
                            raw=json.dumps({"normalized_dose": ix.uniform_dose(rec)})
                            if mode == "generic"
                            else "still bad",
                        )
                        first = committed(reply)
                        repair_req = ix.repair_request(
                            req,
                            first["raw"],
                            first["error"] or ix.classify(rec, first["raw"]),
                            rec,
                            mode,
                        )
                        repair_id = rid.rsplit("/", 1)[0] + "/repair_" + mode
                        con.execute(
                            "insert into calls values (?, 'response_saved', ?, ?, 100, 1)",
                            (repair_id, json.dumps(repair_req), json.dumps(rep)),
                        )
    rows = [row for m in models for row in fixed_rows(run, atlas, m)[0]]
    csv_write(run / "fixed_records.restricted.csv", rows)
    summary = tmp_path / "summary.csv"
    csv_write(summary, fixed_summary(rows))
    ranking = tmp_path / "ranking.csv"
    clean_rows = [
        {k: None if isinstance(v, float) and pd.isna(v) else v for k, v in r.items()} for r in rows
    ]
    csv_write(ranking, ranking_recovery(summarize(clean_rows)))
    return run, atlas, summary, ranking


def test_complete_synthetic_first_repair_and_zero_valid_cells(fixed_run):
    run, atlas, summary, ranking = fixed_run
    before = {p: p.read_bytes() for p in run.rglob("*") if p.is_file()}
    result = validate(run, atlas, summary, ranking)
    assert result["exported_metric_rows"] == 864
    assert result["models"]["fixture-invalid"]["first_valid"] == 0
    assert result["models"]["fixture-invalid"]["conditional_repairs"] == 32
    assert result["models"]["fixture-invalid"]["repairs_valid"] == 16
    assert result["aggregate_checks"]["fixed_history_summary"]["rows"] == 432
    assert all(p.read_bytes() == data for p, data in before.items())
    # Retain a structured software-only acceptance receipt in pytest staging.
    write(run.parent / "synthetic_acceptance.json", result)


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_first",
        "missing_repair",
        "extra_repair",
        "uncertain",
        "request",
        "repair_request",
        "reply_tokens",
        "reply_stop",
        "journal_model",
        "record",
        "seed",
        "tool",
        "prior_leak",
        "plan_hash",
        "plan_rehashed",
        "extra_model",
        "metric_nan",
        "metric_value",
        "metric_missing",
        "metric_duplicate",
        "metric_failure_drop",
        "summary",
        "ranking",
    ],
)
def test_corrupt_or_rehashed_evidence_fails_closed(fixed_run, mutation):
    run, atlas, summary, ranking = fixed_run
    journal = run / "journals/fixed_fixture-mixed.sqlite"
    rid = "f/nolist_free/00/direct/json/first"
    repid = rid.rsplit("/", 1)[0] + "/repair_generic"
    with sqlite3.connect(journal) as con:
        if mutation in {"missing_first", "missing_repair"}:
            con.execute(
                "delete from calls where id=?", (rid if mutation == "missing_first" else repid,)
            )
        if mutation == "uncertain":
            con.execute("update calls set state='dispatched', reply=null where id=?", (rid,))
        if mutation == "extra_repair":
            con.execute(
                "insert into calls select 'f/list_enum/00/direct/json/repair_generic', state, request, reply, reserve, batch from calls where id=?",
                (repid,),
            )
        if mutation in {"request", "repair_request"}:
            con.execute(
                "update calls set request='{}' where id=?",
                (rid if mutation == "request" else repid,),
            )
        if mutation in {"reply_tokens", "reply_stop"}:
            r = json.loads(con.execute("select reply from calls where id=?", (rid,)).fetchone()[0])
            r.update(
                {"input_tokens": None} if mutation == "reply_tokens" else {"stop": "unknown_usage"}
            )
            con.execute("update calls set reply=? where id=?", (json.dumps(r), rid))
        if mutation == "journal_model":
            md = json.loads(con.execute("select body from metadata").fetchone()[0])
            md["identity"]["model_id"] = "wrong-model"
            con.execute("update metadata set body=?", (json.dumps(md),))
    if mutation in {"record", "seed", "tool"}:
        p = run / "records.restricted.json"
        rs = json.loads(p.read_text())
        if mutation == "record":
            rs[0]["record"]["elapsed_days"] += 1
        elif mutation == "seed":
            rs[0]["env_seed"] += 1
        else:
            rs[0]["tool"]["recommended_normalized_dose_now"] += 0.5
        write(p, rs)
    if mutation == "prior_leak":
        p = run / "priors.restricted.json"
        v = json.loads(p.read_text())
        v["task/1"]["candidate_keys"] = ["fixture-eval-4a921"]
        write(p, v)
    if mutation.startswith("plan_"):
        p = run / "fixed_history_plan.restricted.json"
        v = json.loads(p.read_text())
        v["requests"][rid] = {"hidden": "new invented plan"}
        write(p, v)
        if mutation == "plan_rehashed":
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            p = run / "release.json"
            rel = json.loads(p.read_text())
            rel["stages"]["fixed_history"]["request_plan_sha256"] = sha
            write(p, rel)
            for j in (run / "journals").glob("*.sqlite"):
                with sqlite3.connect(j) as con:
                    md = json.loads(con.execute("select body from metadata").fetchone()[0])
                    md["plan_sha256"] = sha
                    con.execute("update metadata set body=?", (json.dumps(md),))
    if mutation == "extra_model":
        p = run / "release.json"
        v = json.loads(p.read_text())
        v["planned_models"].append("absent")
        write(p, v)
    if mutation.startswith("metric") or mutation in {"summary", "ranking"}:
        p = (
            summary
            if mutation == "summary"
            else ranking
            if mutation == "ranking"
            else run / "fixed_records.restricted.csv"
        )
        with p.open() as f:
            rs = list(csv.DictReader(f))
        if mutation == "metric_nan":
            rs[0]["executed_conditional_regret"] = "nan"
        elif mutation == "metric_duplicate":
            rs.append(dict(rs[0]))
        elif mutation == "metric_failure_drop":
            rs = [r for r in rs if r["first_valid"] == "1"]
        elif mutation == "metric_missing":
            rs.pop()
        elif mutation == "summary":
            rs[0]["valid_rate"] = "0.123"
        elif mutation == "ranking":
            rs[0]["note"] = "fabricated"
        else:
            rs[0]["executed_conditional_regret"] = "10"
        csv_write(p, rs)
    with pytest.raises((ValueError, KeyError, RuntimeError, sqlite3.Error, TypeError)):
        validate(run, atlas, summary, ranking)


def test_cli_retains_failure_and_refuses_overwrite(tmp_path):
    out = tmp_path / "receipt.json"
    args = [
        "--run-dir",
        str(tmp_path / "missing"),
        "--atlas-run",
        str(tmp_path / "atlas"),
        "--out",
        str(out),
    ]
    assert main(args) == 1
    assert json.loads(out.read_text())["verdict"] == "fail"
    with pytest.raises(FileExistsError):
        main(args)


def test_equal_valid_rates_do_not_guarantee_observed_rank_invariance():
    from evidence_audit.fixed_history_validator import observed_default_reversals

    # Two histories: A is invalid only on the second, B only on the first.
    # Both have v=.5 and valid-action loss zero. Both defaults have the SAME
    # unconditional floor mean 1, but losses (2,0) versus (0,2).
    # Thus actual measured scores flip despite equal valid rates.
    rows = []
    for default in ("uniform", "minimum", "random", "balanced"):
        for model in ("a", "b"):
            value = float((model == "a") == (default in ("minimum", "balanced")))
            rows.append(
                dict(
                    model_id=model,
                    default=default,
                    condition="nolist_free",
                    protocol="no_repair",
                    agent="direct",
                    view="json",
                    measured_regret=value,
                    valid_rate=0.5,
                    harness_floor_regret=1.0,
                )
            )
    result = observed_default_reversals(rows)
    assert result[0]["pair_default_comparisons"] == 6
    assert result[0]["reversals_exceeding_1e_9"] == 4


def test_ranking_is_tie_aware_descriptive_and_reports_excluded_models():
    rows = []
    for i, model in enumerate(("a", "b", "c")):
        for default in ("uniform", "minimum", "random", "balanced"):
            for condition in ("list_enum", "nolist_free"):
                rows.append(
                    dict(
                        model_id=model,
                        condition=condition,
                        protocol="no_repair",
                        default=default,
                        agent="direct",
                        view="json",
                        measured_regret=i if condition == "list_enum" else 2 - i,
                        model_attributable_regret=i,
                    )
                )
    out = ranking_recovery(rows)
    assert len(out) == 4
    assert all(
        r["models"] == 3
        and r["kendall_tau_raw_measured"] == -1
        and r["kendall_tau_model_attributable"] == 1
        for r in out
    )
