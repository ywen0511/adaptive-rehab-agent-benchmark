"""Build the paper's tables, macros and results.txt from the study's result CSVs (no numbers are typed by hand)."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

SCALE = 1e3  # report regret in 10^-3 reps/s
SHORT = {"Qwen/Qwen3-1.7B": "Qwen3-1.7B", "Qwen/Qwen3-4B": "Qwen3-4B", "Qwen/Qwen3-8B": "Qwen3-8B",
         "Qwen/Qwen3-14B": "Qwen3-14B", "Qwen/Qwen3.5-9B": "Qwen3.5-9B",
         "meta-llama/Llama-3.1-8B-Instruct": "Llama-3.1-8B", "google/gemma-3-12b-it": "Gemma-3-12B",
         "microsoft/phi-4": "Phi-4", "HuggingFaceTB/SmolLM3-3B": "SmolLM3-3B"}
ORDER = ["Qwen/Qwen3-1.7B", "HuggingFaceTB/SmolLM3-3B", "Qwen/Qwen3-4B", "Qwen/Qwen3-8B", "Qwen/Qwen3.5-9B",
         "meta-llama/Llama-3.1-8B-Instruct", "Qwen/Qwen3-14B", "google/gemma-3-12b-it", "microsoft/phi-4"]


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def fnum(x, digits=2):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "--"
    return "--" if math.isnan(v) else f"{v:.{digits}f}"


def tex_table(path, caption, label, header, body, note=None):
    lines = ["\\begin{table}[t]", "\\centering", "\\small", caption and f"\\caption{{{caption}}}" or "",
             f"\\label{{{label}}}", "\\begin{tabular}{" + "l" * 1 + "r" * (len(header) - 1) + "}", "\\toprule",
             " & ".join(header) + " \\\\", "\\midrule"]
    lines += [" & ".join(r) + " \\\\" for r in body]
    lines += ["\\bottomrule", "\\end{tabular}"]
    if note:
        lines.append("\\vspace{2pt}\\\\ \\footnotesize " + note)
    lines.append("\\end{table}")
    Path(path).write_text("\n".join(l for l in lines if l) + "\n")


def build(report: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    tables = out / "tables"
    tables.mkdir(exist_ok=True)
    fixed = rows(report / "fixed_history_summary.csv")
    closed = rows(report / "closed_loop_summary.csv")
    floor = rows(report / "harness_floor.csv")
    txt = ["Harness attribution study: machine-generated results", "=" * 60, ""]

    # Table 1: closed loop, measured vs attributable, per model, both interface conditions (direct agent, JSON view)
    body, macros = [], {}
    for model in ORDER:
        cells = [SHORT[model]]
        for cond in ("nolist_free_uniform", "list_enum_uniform"):
            r = [x for x in closed if x["model_id"] == model and x["condition"] == cond and x["agent"] == "direct"
                 and x["view"] == "json"]
            if not r:
                cells += ["--", "--", "--"]
                continue
            r = r[0]
            cells += [fnum(float(r["measured_regret"]) * SCALE), fnum(float(r["valid_rate"]) * 100, 1),
                      fnum(float(r["mean_loss_per_model_step"]) * SCALE * 16)]
            macros[f"{SHORT[model].replace('-', '').replace('.', '')}{'NoList' if 'nolist' in cond else 'List'}Meas"] = \
                fnum(float(r["measured_regret"]) * SCALE)
        body.append(cells)
    tex_table(tables / "closed_loop_main.tex",
              "Closed-loop dose allocation (32 patients, 16 visits, direct agent, JSON view). "
              "Measured regret is what a benchmark reports; valid rate is the share of steps the model itself chose; "
              "model-step regret rescales the model's own decisions to a full episode. Regret in $10^{-3}$ reps/s.",
              "tab:closed_main",
              ["Model", "Measured", "Valid \\%", "Model-step", "Measured", "Valid \\%", "Model-step"], body,
              note="Left block: no feasible list (harness substitutes a uniform default). Right block: feasible list "
                   "plus enum-constrained decoding (no substitution).")
    txt += ["Table 1: closed loop (direct agent, JSON view), regret x1e-3", ""]
    txt += ["model                 no-list: measured / valid% / model-step | list+enum: measured / valid% / model-step"]
    for cells in body:
        txt.append("%-22s %8s %7s %10s | %8s %7s %10s" % tuple(cells))
    txt.append("")

    # Table 2: harness floor (default policies alone)
    fbody = [[r["policy"], fnum(float(r["mean_regret"]) * SCALE, 3), r["episodes"]] for r in
             sorted(floor, key=lambda r: float(r["mean_regret"]))]
    tex_table(tables / "harness_floor.tex",
              "Harness floor: the default policy alone on the same 32 episodes and seeds, with reference policies. "
              "Regret in $10^{-3}$ reps/s.", "tab:floor", ["Policy", "Regret", "Episodes"], fbody)
    txt += ["Table 2: harness floor (default policy alone)"] + \
           ["  %-28s %10s  (%s episodes)" % tuple(r) for r in fbody] + [""]

    # Table 3: fixed-history mixture identity and attribution, no-repair, uniform default
    body = []
    for model in ORDER:
        for cond in ("nolist_free", "list_enum"):
            r = [x for x in fixed if x["model_id"] == model and x["condition"] == cond and x["protocol"] == "no_repair"
                 and x["default"] == "uniform" and x["agent"] == "direct" and x["view"] == "json"]
            if not r:
                continue
            r = r[0]
            body.append([SHORT[model], cond.replace("_", "-"), fnum(float(r["valid_rate"]) * 100, 1),
                         fnum(float(r["measured_regret"]) * SCALE), fnum(float(r["model_attributable_regret"]) * SCALE),
                         fnum(float(r["harness_floor_regret"]) * SCALE, 3),
                         fnum(float(r["mixture_identity_abs_error"] or 0) * SCALE, 6)])
    tex_table(tables / "fixed_identity.tex",
              "Fixed histories (64 decisions, direct agent, JSON view, uniform default, no repair). The measured "
              "score is exactly the mixture of the model's own decisions and the harness default; the last column is "
              "the absolute error of that identity. Regret in $10^{-3}$ reps/s.", "tab:identity",
              ["Model", "Interface", "Valid \\%", "Measured", "Model-only", "Default", "Identity err."], body)
    txt += ["Table 3: fixed-history mixture identity (direct, JSON, uniform default, no repair)"]
    txt += ["  %-14s %-12s %6s %9s %11s %9s %12s" % tuple(r) for r in body] + [""]

    # Table 4: rank stability and flips
    tau = rows(report / "rank_stability.csv")
    tbody = [[r["condition_a"].replace("_", "-"), r["condition_b"].replace("_", "-"), r["agent"], r["view"],
              fnum(r["kendall_tau_measured_regret"], 3), r["models"]] for r in tau]
    tex_table(tables / "rank_stability.tex",
              "Kendall $\\tau$ between model rankings under different harness conditions, and between the measured "
              "ranking and the ranking by the models' own decisions.", "tab:tau",
              ["Condition A", "Condition B", "Agent", "View", "$\\tau$", "Models"], tbody)
    flips = rows(report / "rank_flips.csv")
    txt += ["Table 4: rank stability (Kendall tau)"] + ["  %-24s %-24s %-8s %-8s %7s %6s" % tuple(r) for r in tbody]
    txt += ["", f"Rank flips between measured score and model-decision quality: {len([f for f in flips if 'model_a' in f])}"]
    for f in flips:
        if "model_a" in f:
            txt.append("  %s vs %s in %s/%s/%s: measured %.3f vs %.3f, model quality %.3f vs %.3f (x1e-3)" % (
                SHORT.get(f["model_a"], f["model_a"]), SHORT.get(f["model_b"], f["model_b"]), f["condition"],
                f["agent"], f["view"], float(f["measured_a"]) * SCALE, float(f["measured_b"]) * SCALE,
                float(f["model_quality_a"]) * SCALE, float(f["model_quality_b"]) * SCALE))
    txt.append("")

    # Optional BALROG arm
    bal = report / "balrog_summary.csv"
    if bal.exists():
        b = rows(bal)
        bbody = [[SHORT.get(r["model_id"], r["model_id"]), r["env"], r["policy"], fnum(r["mean_progress"], 3),
                  fnum(r["invalid_rate"], 3), r["episodes"]] for r in b]
        tex_table(tables / "balrog.tex",
                  "BALROG (public benchmark) under three default-action policies. Only the harness default changes; "
                  "prompts, tasks, seeds, model and decoding are identical.", "tab:balrog",
                  ["Model", "Env", "Default policy", "Progress", "Invalid rate", "Episodes"], bbody)
        txt += ["Table 5: BALROG default-policy intervention"] + \
               ["  %-14s %-10s %-14s %8s %8s %6s" % tuple(r) for r in bbody] + [""]

    (out / "results.txt").write_text("\n".join(txt) + "\n")
    (out / "macros.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()) + "\n")
    print(json.dumps({"tables": sorted(p.name for p in tables.iterdir()), "results_txt_lines": len(txt)}))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    build(args.report, args.out)


if __name__ == "__main__":
    main()
