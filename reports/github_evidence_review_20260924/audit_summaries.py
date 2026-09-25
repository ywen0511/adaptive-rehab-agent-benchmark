"""Read-only, receipt-bound cross-branch summary audit; no raw-study acceptance."""

import argparse
import csv
import json
import math
import statistics
from collections import Counter
from pathlib import Path

from audit_received import sha


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", type=Path, required=True)
    ap.add_argument("--evidence", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    r = a.code / "reports/harness_attr/harness_attr_20260916T034836Z"
    b = a.evidence / "payload/bundle_root"
    receipt = b / "receipts"
    aggregate = json.loads((receipt / "aggregate_acceptance.json").read_text())
    fixed = json.loads((receipt / "fixed_acceptance.json").read_text())
    bound = []
    for name, meta in {**aggregate["checked_tables"], **fixed["aggregate_checks"]}.items():
        p = r / (name + (".json" if name == "analysis_summary" else ".csv"))
        actual = sha(p)
        if actual != meta["sha256"]:
            raise ValueError("Summary hash mismatch: " + name)
        if "rows" in meta and len(rows(p)) != meta["rows"]:
            raise ValueError("Summary count mismatch: " + name)
        bound.append(
            dict(path=p.relative_to(a.code).as_posix(), sha256=actual, rows=meta.get("rows"))
        )
    closed = rows(r / "closed_loop_summary.csv")
    keys = [(x["model_id"], x["condition"], x["agent"], x["view"]) for x in closed]
    if len(set(keys)) != 180 or any(x["episodes"] != "32" or x["patients"] != "32" for x in closed):
        raise ValueError("Unexpected closed summary coverage")
    selected = {
        (x["model_id"], x["condition"]): x
        for x in closed
        if x["agent"] == "direct" and x["view"] == "json"
    }
    fig = json.loads((receipt / "figure_candidate_receipt.json").read_text())
    mapping = ["uniform", "balanced", "random", "minimum"]
    count = 0
    for series in fig["plotted_series"]:
        for pol, plotted in zip(mapping, series["y"]):
            expected = 1000 * float(
                selected[series["model_id"], "nolist_free_" + pol]["measured_regret"]
            )
            if abs(expected - plotted) > 1e-9:
                raise ValueError("CSV-to-figure coordinate mismatch")
            count += 1
    rank = rows(r / "rank_stability.csv")
    defaults = [
        x
        for x in rank
        if all(x[k].startswith("nolist_free_") for k in ("condition_a", "condition_b"))
    ]
    direct = [x for x in defaults if x["agent"] == "direct" and x["view"] == "json"]
    means = {}
    for label, rr in [
        ("direct_json_six_default_pairs", direct),
        ("all_four_agent_view_cells_24_pairs_exploratory", defaults),
    ]:
        means[label] = {"rows": len(rr)}
        for k in ["kendall_tau_measured_regret", "kendall_tau_model_attributable"]:
            vals = [float(x[k]) for x in rr]
            if not all(math.isfinite(v) for v in vals):
                raise ValueError("Unexpected undefined rank statistic")
            means[label][k] = statistics.mean(vals)
    frows = rows(r / "fixed_history_summary.csv")
    floor_rows = [
        x
        for x in frows
        if x["agent"] == "direct"
        and x["view"] == "json"
        and x["protocol"] == "no_repair"
        and x["default"] == "uniform"
    ]
    survey = rows(r / "harness_survey.csv")
    completion = a.code / "reports/research_completion/completion_20260921T035501Z"
    flips = rows(completion / "rank_flip_observed.csv")
    agreement = rows(completion / "selection_and_rank_agreement.csv")
    corrected = dict(
        scope="Existing code-branch result arithmetic only; not independent raw or bootstrap regeneration",
        flip_rows=len(flips),
        observed=sum(int(x["observed_flip"]) for x in flips),
        qualified=sum(int(x["uncertainty_qualified_flip"]) for x in flips),
        agreement_cells=len(agreement),
        difference_excludes_zero=sum(int(x["difference_excludes_zero"]) for x in agreement),
        negative_difference_points=sum(float(x["difference_point"]) < 0 for x in agreement),
        source_sha256={
            n: sha(completion / n)
            for n in [
                "rank_flip_observed.csv",
                "selection_and_rank_agreement.csv",
                "rank_flip_summary.json",
            ]
        },
    )
    result = dict(
        schema="cross_branch_summary_review_v1",
        status="summary_bindings_and_selected_arithmetic_pass",
        receipt_bound_summary_files=bound,
        figure_coordinates_checked=count,
        source_csv_in_evidence_only_branch=False,
        source_csv_available_in_pinned_code_branch=True,
        rank_stability=means,
        rank_statistic="historical tau-a-like sign product, not corrected tau-b",
        identity_table_rows=len(floor_rows),
        identity_table_default_column="unconditional all-state floor, NOT failure-conditioned mixture term",
        corrected_result_arithmetic=corrected,
        survey=dict(
            rows=len(survey),
            missing_commits=[x["harness"] for x in survey if not x["commit"]],
            abbreviated_commits={x["harness"]: x["commit"] for x in survey if x["commit"]},
            invalid_rate_labels=dict(Counter(x["reports_invalid_rate"] for x in survey)),
            floor_labels=dict(Counter(x["reports_no_model_floor"] for x in survey)),
            cannot_occur=[x["harness"] for x in survey if x["fallback_class"] == "cannot occur"],
            artifact_scoring=[
                x["harness"] for x in survey if x["fallback_class"] == "score as unresolved"
            ],
            source_sha256=sha(r / "harness_survey.csv"),
            fresh_external_source_audit=False,
        ),
        limitation="Does not validate raw selection, original outputs, bootstrap calibration, source-survey claims or historical runtime provenance.",
    )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(
        json.dumps(
            {
                k: result[k]
                for k in [
                    "status",
                    "figure_coordinates_checked",
                    "rank_stability",
                    "corrected_result_arithmetic",
                    "survey",
                ]
            }
        )
    )


if __name__ == "__main__":
    main()
