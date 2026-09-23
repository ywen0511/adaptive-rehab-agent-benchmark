"""Independent arithmetic and raw-to-table synthetic tests; no empirical acceptance."""

import csv
import json
import sqlite3

import numpy as np
import pytest

from evidence_audit import aggregate_acceptance as audit
from evidence_audit import harness_closed_validator as closed
from evidence_audit.tests.test_fixed_history_validator import csv_write, fixed_run  # noqa: F401
from evidence_audit.tests.test_local_acceptance import main_study, synthetic_run  # noqa: F401
from followup24.stage_c import patient_bootstrap, write_csv
from harness_attr.score import default_only_rollouts, kendall_tau, parser_rows


def add_synthetic_closed_panel(run, atlas):
    from harness_attr.study import CLOSED_CONDITIONS, build_first, committed
    from rehab_benchmark.environment import DoseEnvironment
    from rehab_benchmark.representations import canonical_hash

    episodes, _ = audit.load_atlas(atlas)
    e = next(iter(episodes.values()))
    item = dict(
        index=0,
        key=e.key,
        patient_cluster=e.patient_cluster,
        split="known_patient_task",
        env_seed=10,
    )
    (run / "episodes.restricted.json").write_text(json.dumps([item]))
    release = json.loads((run / "release.json").read_text())
    ctx = json.loads((run / "priors.restricted.json").read_text())["task/1"]
    (run / "steps").mkdir()
    ids = []
    for model in release["planned_models"]:
        for condition in CLOSED_CONDITIONS:
            rows = []
            path = run / "journals" / f"closed_{condition}_{model}.sqlite"
            with sqlite3.connect(path) as con:
                con.execute(
                    "create table calls (id text primary key, state text, request text, reply text, reserve integer, batch integer)"
                )
                con.execute("create table metadata (id integer primary key, body text)")
                con.execute("insert into metadata values (1, '{}')")
                for agent in audit.ix.AGENTS:
                    for view in audit.ix.VIEWS:
                        env = DoseEnvironment(e, item["env_seed"], "strict")
                        for t in range(len(e.gaps)):
                            rec = env.observe()
                            tool = (
                                audit.ix.tool_output(rec, ctx, e.initialization)
                                if agent == "m1_tool"
                                else None
                            )
                            req = build_first(
                                condition, agent, view, rec, ctx, tool, e.initialization
                            )
                            valid = model == "fixture-valid" or (
                                model == "fixture-mixed" and t % 2 == 0
                            )
                            raw = (
                                json.dumps({"normalized_dose": audit.ix.uniform_dose(rec)})
                                if valid
                                else "bad"
                            )
                            reply = dict(raw=raw, error=None, input_tokens=10, output_tokens=2)
                            c = committed(reply)
                            default = audit.default_units(
                                condition.rsplit("_", 1)[1], rec, e, item["env_seed"]
                            )
                            units = audit.ix.executed_units(rec, raw) if valid else default
                            _, _, _, info = env.step({"normalized_dose": units * e.dose_unit})
                            rid = f"c/{condition}/00/{agent}/{view}/{t:02d}"
                            if model == release["planned_models"][0]:
                                ids.append(rid)
                            rows.append(
                                dict(
                                    id=rid,
                                    condition=condition,
                                    episode_index=0,
                                    agent=agent,
                                    view=view,
                                    step=t,
                                    record_sha256=canonical_hash(rec),
                                    **c,
                                    taxonomy=audit.ix.taxonomy(rec, c) or "valid",
                                    executed_units=units,
                                    executed_source="model"
                                    if valid
                                    else "default_" + condition.rsplit("_", 1)[1],
                                    default_units=default,
                                    tool_recommended_dose=tool["recommended_normalized_dose_now"]
                                    if tool
                                    else None,
                                    outcome=info["outcome"],
                                    budget_before=info["budget_before"],
                                    budget_after=info["budget_after"],
                                )
                            )
                            con.execute(
                                "insert into calls values (?, 'response_saved', ?, ?, 100, 0)",
                                (rid, json.dumps(req), json.dumps(reply)),
                            )
            (run / "steps" / f"{condition}_{model}.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in rows)
            )
    plan = run / "closed_loop_plan.restricted.json"
    plan.write_text(json.dumps(dict(conditions=list(CLOSED_CONDITIONS), ids=ids)))
    release["stages"]["closed_loop"] = dict(request_plan_sha256=audit.fixed.digest(plan))
    (run / "release.json").write_text(json.dumps(release))


def test_all_scopes_against_historical_exporter_on_synthetic_data(fixed_run):  # noqa: F811
    from harness_attr.score import analyse

    run, atlas, *_ = fixed_run
    add_synthetic_closed_panel(run, atlas)
    report = run.parent / "full_report"
    # ONLY synthetic fixtures: historical analyse overwrites source CSV exports.
    analyse(run, atlas, report)
    result, traces = audit.validate(run, atlas, report, "all")
    assert result["raw_acceptance"]["closed"]["episode_metric_rows"] == 60
    assert len(result["checked_tables"]) == 9
    assert len(traces) == 24
    (run.parent / "aggregate_synthetic_acceptance.json").write_text(json.dumps(result, indent=2))
    summary = json.loads((report / "analysis_summary.json").read_text())
    assert summary["ranking_recovery_raw_min"] is None
    summary["rank_flips"] += 1
    (report / "analysis_summary.json").write_text(json.dumps(summary))
    with pytest.raises(ValueError, match="JSON metric mismatch"):
        audit.validate(run, atlas, report, "all")


def save_tables(report, tables):
    report.mkdir(exist_ok=True)
    for name, rows in tables.items():
        write_csv(report / (name + ".csv"), rows)


@pytest.fixture
def fixed_report(fixed_run):  # noqa: F811
    run, atlas, summary, ranking = fixed_run
    report = run.parent / "report"
    receipt, rows = audit.fixed.reconstruct(run, atlas)
    fsum = audit.fixed.summarize(rows)
    invariant, inversion = audit.fixed_tables(fsum)
    parser = [r for m in receipt["models"] for r in parser_rows(run, atlas, m)]
    # Historical export implementation is used only to construct synthetic evidence.
    _, shifts = audit.parser_tables(run, atlas)
    save_tables(
        report,
        dict(
            parser_sensitivity=parser,
            parser_shift=shifts,
            attributable_invariance=invariant,
            rank_inversion=inversion,
        ),
    )
    (report / "fixed_history_summary.csv").write_bytes(summary.read_bytes())
    (report / "ranking_recovery.csv").write_bytes(ranking.read_bytes())
    return run, atlas, report


@pytest.fixture
def closed_report(main_study):  # noqa: F811
    run, atlas = main_study
    report = run.parent / "report"
    _, rows = closed.reconstruct(run, atlas)
    summary, ranks, flips, _ = audit.closed_tables(rows)
    floor = default_only_rollouts(run, atlas)
    floors = [
        dict(
            policy=p,
            mean_regret=float(np.mean([r["regret"] for r in floor if r["policy"] == p])),
            episodes=sum(r["policy"] == p for r in floor),
        )
        for p in sorted(audit.POLICIES)
    ]
    save_tables(
        report,
        dict(
            closed_loop_summary=summary,
            rank_stability=ranks,
            rank_flips=flips,
            harness_floor=floors,
        ),
    )
    return run, atlas, report


def test_fixed_complete_parsers_and_invariance(fixed_report):
    run, atlas, report = fixed_report
    before = {
        p: p.read_bytes() for root in (run, atlas, report) for p in root.rglob("*") if p.is_file()
    }
    receipt, traces = audit.validate(run, atlas, report, "fixed")
    assert not traces
    assert receipt["checked_tables"]["parser_sensitivity"]["rows"] == 72
    assert (
        receipt["diagnostics"]["rank_inversion_interpretation"]
        == "arithmetic_only_not_observed_reachability"
    )
    parser, shifts = audit.parser_tables(run, atlas)
    assert any(r["valid_rate_delta"] == 1 for r in shifts)
    assert any(r["model_attributable_regret"] is None for r in parser)
    assert any(r["harness_floor_regret"] is None for r in parser)
    assert all(p.read_bytes() == body for p, body in before.items())


def test_closed_complete_rank_undefined_and_default_trace(closed_report):
    run, atlas, report = closed_report
    result, _ = audit.validate(run, atlas, report, "closed")
    assert result["checked_tables"]["closed_loop_summary"]["rows"] == 20
    assert len(result["diagnostics"]["rank_coverage"]) == 40
    result, traces = audit.validate(run, atlas, report, "defaults")
    assert result["checked_tables"]["harness_floor"]["rows"] == 6
    assert len(traces) == 18
    assert sum(
        r["conditional_regret"] for r in traces if r["policy"] == "privileged_oracle"
    ) == pytest.approx(0, abs=1e-12)
    out = run.parent / "cli_result"
    assert (
        audit.main(
            [
                "--run-dir",
                str(run),
                "--atlas-run",
                str(atlas),
                "--report-dir",
                str(report),
                "--out-dir",
                str(out),
                "--scope",
                "defaults",
            ]
        )
        == 0
    )
    assert (out / "baseline_trace.restricted.jsonl").is_file()
    assert json.loads((out / "acceptance.json").read_text())["restricted_trace_sha256"]
    with pytest.raises(FileExistsError):
        audit.main(
            [
                "--run-dir",
                str(run),
                "--atlas-run",
                str(atlas),
                "--report-dir",
                str(report),
                "--out-dir",
                str(out),
                "--scope",
                "defaults",
            ]
        )


@pytest.mark.parametrize(
    "name,field",
    [
        ("parser_sensitivity", "valid_rate"),
        ("parser_shift", "measured_delta"),
        ("attributable_invariance", "defaults"),
        ("rank_inversion", "critical_default_loss"),
    ],
)
def test_fixed_semantic_table_mutation(fixed_report, name, field):
    run, atlas, report = fixed_report
    path = report / (name + ".csv")
    rows = list(csv.DictReader(path.open()))
    assert "note" not in rows[0]
    rows[0][field] = float(rows[0][field]) + 1
    csv_write(path, rows)
    # Re-hashing corrupted inputs cannot make semantic validation pass.
    assert audit.fixed.digest(path)
    with pytest.raises(ValueError, match="metric mismatch"):
        audit.validate(run, atlas, report, "fixed")


@pytest.mark.parametrize(
    "name,mutation",
    [
        ("closed_loop_summary", "mean"),
        ("closed_loop_summary", "ci"),
        ("closed_loop_summary", "missing"),
        ("closed_loop_summary", "duplicate"),
        ("closed_loop_summary", "nan"),
        ("rank_stability", "replace_undefined"),
        ("rank_flips", "label"),
        ("harness_floor", "mean"),
    ],
)
def test_closed_semantic_table_mutation(closed_report, name, mutation):
    run, atlas, report = closed_report
    path = report / (name + ".csv")
    rows = list(csv.DictReader(path.open()))
    if mutation == "mean":
        field = "mean_regret" if name == "harness_floor" else "measured_regret"
        rows[0][field] = float(rows[0][field]) + 0.1
    elif mutation == "ci":
        rows[0]["ci95_lo"] = float(rows[0]["ci95_lo"]) - 0.1
    elif mutation == "missing":
        rows.pop()
    elif mutation == "duplicate":
        rows.append(rows[0])
    elif mutation == "nan":
        rows[0]["measured_regret"] = "nan"
    elif mutation == "replace_undefined":
        rows[0]["kendall_tau_measured_regret"] = "0"
    else:
        rows[0]["note"] = "everything passed"
    csv_write(path, rows)
    with pytest.raises(ValueError):
        audit.validate(run, atlas, report, "defaults" if name == "harness_floor" else "closed")


def test_cluster_bootstrap_is_episode_weighted_and_matches_historical_seed():
    rows = [
        dict(patient_cluster=p, measured_regret=v)
        for p, v in [("a", 1), ("a", 3), ("a", 5), ("b", 9), ("c", 15)]
    ]
    actual = audit.bootstrap(rows, "synthetic")
    expected = patient_bootstrap(
        [r["measured_regret"] for r in rows], [r["patient_cluster"] for r in rows], "synthetic"
    )
    assert actual == pytest.approx(expected, abs=1e-12)
    assert actual[0] == pytest.approx(6.6)
    assert actual[0] != pytest.approx((3 + 9 + 15) / 3)
    assert actual[1] < actual[0] < actual[2]


def episode_row(model, index, total, valid, steps):
    return dict(
        model_id=model,
        condition="synthetic",
        agent="direct",
        view="json",
        episode_index=index,
        patient_cluster=f"patient-{index}",
        measured_regret=total,
        model_steps=valid,
        steps=steps,
        valid_rate=valid / steps,
        mean_loss_per_model_step=total / valid if valid else None,
        regret_from_model_steps=total if valid else 0,
        regret_from_default_steps=0 if valid else total,
        tool_copy_steps=0,
        input_tokens=1,
        output_tokens=2,
        mean_reasoning_chars=0,
    )


def test_closed_unequal_horizons_not_pooled_steps_and_rank_reversal():
    rows = [
        episode_row("a", 0, 2, 1, 2),
        episode_row("a", 1, 4, 4, 8),
        episode_row("b", 0, 4, 4, 4),
        episode_row("b", 1, 4, 4, 4),
        episode_row("none", 0, 0, 0, 3),
    ]
    summary, ranks, flips, _ = audit.closed_tables(rows)
    a = next(r for r in summary if r["model_id"] == "a")
    assert a["valid_rate"] == 0.5
    assert a["mean_loss_per_model_step"] == 1.5  # mean of episode conditional means
    assert a["mean_loss_per_model_step"] != 6 / 5  # not pooled valid steps
    assert a["input_tokens"] == 2 and a["output_tokens"] == 4
    assert len(flips) == 1 and flips[0]["model_a"] == "a"
    assert ranks[0]["models"] == 2 and ranks[0]["kendall_tau_measured_regret"] == -1


def test_rank_ties_and_zero_coverage_are_not_fabricated_rankings():
    a, b = dict(a=1, b=1, c=2), dict(a=2, b=1, c=0)
    assert audit.tau(a, b) == pytest.approx(-2 / 3)
    assert audit.tau(a, b) == kendall_tau(a, b)
    assert audit.tau({}, b) is None
    assert audit.tau({"a": 1}, b) is None


def test_cli_missing_inputs_preserves_failure_and_source_collision_refused(tmp_path):
    args = [
        "--run-dir",
        str(tmp_path / "missing"),
        "--atlas-run",
        str(tmp_path / "atlas"),
        "--report-dir",
        str(tmp_path / "report"),
        "--out-dir",
        str(tmp_path / "out"),
    ]
    assert audit.main(args) == 1
    assert json.loads((tmp_path / "out/acceptance.json").read_text())["verdict"] == "fail"
    args[-1] = str(tmp_path / "missing/unsafe")
    with pytest.raises(ValueError, match="outside source"):
        audit.main(args)


def test_default_panel_leakage_is_not_accepted(closed_report):
    run, atlas, _ = closed_report
    priors = json.loads((run / "priors.restricted.json").read_text())
    priors["task/1"]["candidate_keys"] = ["fixture-eval-4a921"]
    (run / "priors.restricted.json").write_text(json.dumps(priors))
    with pytest.raises(ValueError, match="truth"):
        audit.default_rollouts(run, atlas)
