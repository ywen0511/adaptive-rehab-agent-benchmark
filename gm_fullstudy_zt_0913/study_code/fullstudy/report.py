"""Compile reports/FINAL_REPORT.md from saved study artifacts (no recomputation of results)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .common import STUDY, utc_now

FMT = "{:.5f}"


def ci(r):
    if r is None or r.get("ci95") is None:
        return "n/a"
    return f"{FMT.format(r['mean'])} [{FMT.format(r['ci95'][0])}, {FMT.format(r['ci95'][1])}]"


def pilot_section(pilot_run):
    a = json.loads((Path(pilot_run) / "analysis/analysis.json").read_text())
    m = json.loads((Path(pilot_run) / "manifest.json").read_text())
    P, C = a["stage_P"], a["stage_C"]
    lines = ["## Tier S: synthetic representation pilot (Qwen3-8B, local)", "",
             f"Run `{Path(pilot_run).name}`; attempts {m['attempts']} (cap 1,112); gates {json.dumps(m['gates'])}.", "",
             "| Arm | first-attempt failure rate | horizon-scaled conditional loss | tie-aware optimal rate |",
             "| --- | ---: | ---: | ---: |"]
    for arm, v in P["arms"].items():
        lines.append(f"| {arm} | {v['first_attempt_failure_rate']:.3f} | {v['mean_horizon_scaled_conditional_loss_fallback_inclusive']:.4f} | {v['optimal_action_rate_tie_aware']:.3f} |")
    lines += ["", "| Contrast (stratified paired bootstrap, 2,000 draws) | failure rate | conditional loss | executed-action disagreement |",
              "| --- | --- | --- | ---: |"]
    for k, v in P["contrasts"].items():
        lines.append(f"| {k} | {ci(v['failure_rate'])} | {ci(v['conditional_loss_fallback_inclusive'])} | {v['executed_action_disagreement_rate']:.3f} |")
    lines += ["", f"Repeat-call agreement: {json.dumps(a['stage_P_repeat_instability'])}", "",
              f"Closed loop L0 - J0 expected utility: {ci(C['L0_minus_J0_expected_utility'])}; direction {C['direction_consistency']}; "
              f"failures {C['failures']}.", "",
              "| Policy | mean expected utility | regret to oracle |", "| --- | ---: | --- |"]
    for pid, v in C["policies"].items():
        lines.append(f"| {pid} | {v['mean_expected_utility']:.5f} | {ci(v['mean_regret_to_oracle'])} |")
    lines += ["", f"Headroom: {json.dumps(C['headroom'])}", "",
              "Information-loss difference-in-differences: " + "; ".join(
                  f"{k}: {ci(v)}" for k, v in a["information_loss_did"].items() if isinstance(v, dict)),
              "", f"Protocol screening: `{a['screening']['verdict']}` with rules {json.dumps(a['screening']['rules'])}.", ""]
    return lines


def tier_a_section(analysis_run):
    d = Path(analysis_run)
    cells = pd.read_csv(d / "summary_cells.csv")
    pooled = cells[cells.seed.astype(str) == "pooled"]
    con = pd.read_csv(d / "contrasts.csv")
    lines = ["## Tier A: patient-atlas benchmark", "", f"Analysis run `{d.name}`.", ""]
    for cond in sorted(pooled.condition.unique()):
        lines += [f"### Condition `{cond}`: pooled over seeds", "",
                  "| split | policy | repr | episodes | expected utility | regret | normalized (n defined) | LLM 1st-attempt invalid | repair ok | fallback | tokens in/call |",
                  "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        sub = pooled[pooled.condition == cond].sort_values(["split", "regret"])
        for _, r in sub.iterrows():
            def f(x, p=5):
                return "" if pd.isna(x) else f"{x:.{p}f}"
            lines.append(f"| {r.split} | {r.policy_id} | {r.representation} | {int(r.n_episodes)} | {f(r.expected_utility)} | {f(r.regret, 6)} | "
                         f"{f(r.normalized_score, 3)} ({int(r.normalized_score_n_defined)}) | {f(r.get('llm_first_attempt_invalid_rate'), 3)} | "
                         f"{f(r.get('llm_repair_success_rate'), 3)} | {f(r.get('llm_fallback_rate'), 3)} | {f(r.get('mean_input_tokens_per_call'), 0)} |")
        lines.append("")
        rep = con[(con.condition == cond) & con.contrast.str.contains("language - vector") & (con.metric == "regret")]
        if len(rep):
            lines += ["Language minus vector regret (patient-cluster paired bootstrap, seeds averaged within episode):", "",
                      "| split | contrast | mean [95% CI] | clusters | episodes |", "| --- | --- | --- | ---: | ---: |"]
            for _, r in rep.iterrows():
                ci95 = json.loads(r.ci95) if isinstance(r.ci95, str) and r.ci95.startswith("[") else None
                val = f"{r['mean']:.6f}" + (f" [{ci95[0]:.6f}, {ci95[1]:.6f}]" if ci95 else "")
                lines.append(f"| {r.split} | {r.contrast} | {val} | {r.n_clusters} | {r.n_units} |")
            lines.append("")
    cross = d / "cross_condition.csv"
    if cross.exists() and cross.stat().st_size > 5:
        x = pd.read_csv(cross)
        if len(x):
            lines += ["### Sensitivities (paired)", "", "| contrast | mean [95% CI] | clusters |", "| --- | --- | ---: |"]
            for _, r in x.iterrows():
                ci95 = json.loads(r.ci95) if isinstance(r.ci95, str) and r.ci95.startswith("[") else None
                lines.append(f"| {r.contrast} | {r['mean']:.6f}" + (f" [{ci95[0]:.6f}, {ci95[1]:.6f}]" if ci95 else "") + f" | {r.n_clusters} |")
            lines.append("")
    return lines


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--pilot-run", type=Path, required=True)
    p.add_argument("--analysis-run", type=Path, default=None)
    p.add_argument("--rl-selection", type=Path, default=None)
    p.add_argument("--predictive-runs", type=Path, nargs="*", default=[])
    p.add_argument("--atlas-run", type=Path, required=True)
    args = p.parse_args(argv)
    atlas = json.loads((args.atlas_run / "summary.json").read_text())
    lines = ["# GM full study of adaptive-rehab-agent-benchmark: final report", "", f"Generated {utc_now()}.", "",
             "Scope and authority: see `PLAN.md` (operator-authorized execution on GM A100 GPUs; owner execution-policy "
             "guard not used; no upload to owner repositories). Model: local Qwen/Qwen3-8B, non-thinking, greedy.",
             "Results are model-conditional simulations on an all-data fitted simulator: not clinical efficacy, causal "
             "dose response or real-patient generalization.", "",
             "## Tier A design facts", "",
             f"Episodes {atlas['n_episodes']}; evaluation splits {atlas['eval_split_counts']}; test tasks {atlas['test_tasks']}; "
             f"validation {atlas['validation_episodes']}; headroom oracle-uniform quantiles {atlas['headroom_oracle_minus_uniform']}; "
             f"oracle-balanced_front {atlas['headroom_oracle_minus_balanced_front']}.", ""]
    lines += pilot_section(args.pilot_run)
    if args.rl_selection and args.rl_selection.exists():
        lines += ["## vector_rl selection", "", "```json", args.rl_selection.read_text(), "```", ""]
    if args.analysis_run:
        lines += tier_a_section(args.analysis_run)
    for run in args.predictive_runs:
        m = pd.read_csv(run / "metrics.csv")
        lines += [f"## Predictive track `{run.name}` (test split)", "",
                  "| model | seed | mode | RMSE | MAE | proper score | coverage95 |", "| --- | --- | --- | ---: | ---: | ---: | ---: |"]
        for _, r in m[m.split == "test"].iterrows():
            lines.append(f"| {r.model} | {r.seed} | {r['mode']} | {r.rmse:.4f} | {r.mae:.4f} | {r.proper_score:.4f} | {r.coverage95:.3f} |")
        ref = pd.read_csv(run / "reference_main_model_comparison_summary.copy.csv")
        lines += ["", "Copied Stage-34 reference (test, median over seeds):", "", "| model | mode | RMSE | MAE |", "| --- | --- | ---: | ---: |"]
        for _, r in ref[ref.split == "test"].iterrows():
            lines.append(f"| {r.model} | {r['mode']} | {r.rmse_median:.4f} | {r.mae_median:.4f} |")
        lines.append("")
    plan = (STUDY / "PLAN.md").read_text()
    dev = plan.split("## Deviation log (append-only)")[1].split("## 3. Outputs")[0] if "## Deviation log" in plan else ""
    lines += ["## Deviations and incidents", dev.strip(), ""]
    out = STUDY / "reports"
    out.mkdir(exist_ok=True)
    (out / "FINAL_REPORT.md").write_text("\n".join(lines) + "\n")
    print("REPORT_WRITTEN", out / "FINAL_REPORT.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
