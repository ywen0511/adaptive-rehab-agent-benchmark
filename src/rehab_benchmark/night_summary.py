"""Auditable descriptive summaries of saved night evidence; no new simulated data."""

import json
import uuid

import pandas as pd

from .artifacts import file_inventory, write_json
from .data import ROOT, sha256
from .night_resources import require_supervisor


def run():
    require_supervisor()
    sources = {
        kind: sorted((ROOT / "outputs/runs").glob(f"*_night_{kind}_*/manifest.json"))[-1].parent
        for kind in ("atlas", "priors", "language", "decomposition")
    }
    for source in sources.values():
        manifest = json.loads((source / "manifest.json").read_text())
        if manifest["status"] != "complete_local_unpublished" or manifest[
            "files"
        ] != file_inventory(source):
            raise ValueError("Cannot summarize an incomplete/corrupt source")
    a = pd.DataFrame(json.loads((sources["atlas"] / "results.json").read_text()))
    d = pd.DataFrame(json.loads((sources["decomposition"] / "results.json").read_text()))
    eligible = pd.read_parquet(sources["atlas"] / "eligible_metadata.parquet")
    selected = pd.read_parquet(sources["atlas"] / "selected_metadata.parquet")
    keys = ["task", "visits_bin", "median_gap_bin", "parameter_index_bin"]
    all_cells = eligible.groupby(keys).size().rename("eligible")
    selected_cells = selected.groupby(keys).size().rename("selected")
    coverage = pd.concat([all_cells, selected_cells], axis=1).fillna(0).reset_index()
    prior = pd.read_csv(sources["priors"] / "summary.csv")
    predictions = pd.read_csv(sources["priors"] / "prediction.csv")
    contrasts = pd.read_csv(sources["priors"] / "contrasts.csv")
    population = pd.read_csv(sources["priors"] / "episode_metrics.csv")
    from .environment import Episode
    from .model import Parameters
    from .night_atlas import schedules
    from .night_decomposition import decompose

    prior_plan = json.loads((sources["priors"] / "episode_plan.json").read_text())
    balanced_regret = {}
    for raw in prior_plan:
        e = Episode(**{**raw, "parameters": Parameters(**raw["parameters"])})
        balanced_regret[e.key] = decompose(raw, schedules(e))["balanced_front_regret"]
    strong = contrasts.copy()
    strong["balanced_front_regret"] = strong.episode_id.map(balanced_regret)
    strong["posterior_minus_balanced_front"] = strong.balanced_front_regret - strong.remaining_gap
    combined = prior.merge(predictions, on="condition", validate="one_to_one")
    q = [0.0, 0.25, 0.5, 0.75, 0.9, 0.95, 1.0]
    result = {
        "source_runs": {
            k: {
                "path": p.relative_to(ROOT).as_posix(),
                "manifest_sha256": sha256(p / "manifest.json"),
            }
            for k, p in sources.items()
        },
        "coverage": {
            "selected_patients": int(selected.uid.nunique()),
            "selected_episodes": len(selected),
            "occupied_eligible_cross_strata": len(coverage),
            "uncovered_occupied_strata": int((coverage.selected == 0).sum()),
            "possible_cross_strata": 20 * 3 * 2 * 2,
            "empty_cross_strata": 240 - len(coverage),
            "per_task_selected_counts": selected.groupby("task").size().tolist(),
            "eligible_visits_quantiles": eligible.visits.quantile(q).to_dict(),
            "selected_visits_quantiles": selected.visits.quantile(q).to_dict(),
        },
        "atlas_related_case_descriptives_not_independent_samples": {
            "n": len(a),
            "above_001": int((a.headroom > 0.01).sum()),
            "above_005": int((a.headroom > 0.05).sum()),
            "headroom_quantiles": a.headroom.quantile(q).to_dict(),
            "direct_share_quantiles": a.oracle_direct_share.quantile(q).to_dict(),
            "by_grid": a.groupby("grid")
            .headroom.agg(["size", "mean", "median", "max"])
            .to_dict(orient="index"),
            "tiny_denominator": int((a.headroom <= 1e-10).sum()),
            "balanced_front_worse_than_uniform_cases": int((d.balanced_front_gain < -1e-12).sum()),
            "balanced_front_regret_quantiles": d.balanced_front_regret.quantile(q).to_dict(),
            "balanced_front_above_001": int((d.balanced_front_regret > 0.01).sum()),
            "balanced_front_regret_max_by_grid": d.groupby("grid")
            .balanced_front_regret.max()
            .to_dict(),
        },
        "prior": {
            "conditions": len(prior),
            "positive_feedback_conditions": int((prior.feedback_unknown > 1e-10).sum()),
            "negative_feedback_conditions": int((prior.feedback_unknown < -1e-10).sum()),
            "zero_feedback_conditions": int((prior.feedback_unknown.abs() <= 1e-10).sum()),
            "prediction_improves_but_no_decision_gain": combined[
                (combined.posterior_weight_mean_rmse < combined.fixed_weight_mean_rmse)
                & (combined.feedback_unknown <= 1e-10)
            ].condition.tolist(),
            "failed_requests": int(population.invalid.sum()),
            "fallbacks": int(population.fallbacks.sum()),
            "exceptions": int(population.exceptions.sum()),
            "transitions": int(population.transitions.sum()),
            "uncertainty_unit": "four paired noise seeds conditional on three fixed synthetic profiles/schedules",
        },
    }
    path = ROOT / f"reports/night_20260911/evidence_{uuid.uuid4().hex[:12]}"
    path.mkdir()
    write_json(path / "summary.json", result)
    coverage.to_csv(path / "coverage_strata.csv", index=False)
    strong.to_csv(path / "exploratory_strong_baseline_per_world_seed.csv", index=False)
    strong.groupby("condition")[
        ["headroom", "balanced_front_regret", "remaining_gap", "posterior_minus_balanced_front"]
    ].mean().reset_index().to_csv(path / "exploratory_strong_baseline_summary.csv", index=False)
    contrasts.groupby(["condition", "seed"])[
        ["feedback_unknown", "feedback_known", "headroom", "remaining_gap"]
    ].mean().reset_index().to_csv(path / "prior_seed_means.csv", index=False)
    write_json(
        path / "manifest.json",
        {
            "status": "complete_local_unpublished",
            "source_runs": result["source_runs"],
            "files": file_inventory(path),
        },
    )
    print(path)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
