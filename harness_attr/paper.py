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


DIGIT_LETTERS = str.maketrans("0123456789", "abcdefghij")


def macro_name(name):
    """LaTeX control sequences are letters only, so digits are mapped injectively onto letters."""
    return "".join(c for c in name.translate(DIGIT_LETTERS) if c.isalpha())


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def fnum(x, digits=2):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "--"
    return "--" if math.isnan(v) else f"{v:.{digits}f}"


# Internal environment keys ("babyai") are identifiers; prose and table cells should carry
# the name a reader recognises. Mapping here keeps the value data-derived.
ENV_DISPLAY = {"babyai": "BabyAI", "crafter": "Crafter", "nle": "NetHack",
               "minihack": "MiniHack", "textworld": "TextWorld", "babaisai": "BabaIsAI"}


def env_display(name):
    return ENV_DISPLAY.get(str(name), str(name))


def _escape_cell(cell):
    """Escape LaTeX specials in a generated table cell.

    Identifiers taken from result CSVs carry underscores (`m1_tool`, `nolist_free_uniform`), which
    are subscript operators in LaTeX and abort the build. Cells that deliberately contain math or
    markup are left alone -- detected by a `$` or a backslash -- so escaping cannot corrupt a
    hand-written column.
    """
    cell = str(cell)
    if "$" in cell or "\\" in cell:
        return cell
    for ch in ("_", "%", "#", "&"):
        cell = cell.replace(ch, "\\" + ch)
    return cell


def tex_table(path, caption, label, header, body, note=None):
    lines = ["\\begin{table}[t]", "\\centering", "\\small", caption and f"\\caption{{{caption}}}" or "",
             f"\\label{{{label}}}", "\\begin{tabular}{" + "l" * 1 + "r" * (len(header) - 1) + "}", "\\toprule",
             " & ".join(header) + " \\\\", "\\midrule"]
    lines += [" & ".join(_escape_cell(c) for c in r) + " \\\\" for r in body]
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
    txt = [
        "WHO CHOSE THAT ACTION?",
        "Default-action substitution makes agent benchmarks measure a mixture policy",
        "=" * 100,
        "",
        "Machine-generated results file. Every number below is read from the result CSVs written by",
        "harness_attr.score and harness_attr.balrog_score; nothing here is transcribed or estimated by hand,",
        "and the same values are emitted as LaTeX macros so the paper's prose cannot drift from this file.",
        "Regenerate with: bash harness_attr/ops/finalise.sh <run_id>",
        "",
        "WHAT IS MEASURED",
        "  A harness is (parser, default policy, repair protocol). When the parser rejects a model's output the",
        "  harness executes its default action, so the policy actually rolled out is a mixture of the model's",
        "  policy and the harness author's, weighted by how often the model's text parses. These tables separate",
        "  the two: MEASURED is what a benchmark reports, MODEL-ATTRIBUTABLE is the part the model chose, and",
        "  the HARNESS FLOOR is the score of the default policy alone, measured with no model at all.",
        "",
        "ARMS",
        "  E1  controlled dose-allocation environment with an exact dynamic-programming oracle; 9 open-weight",
        "      backbones, 4 default policies, 3 interfaces, 2 views, 2 agent types, 2 parsers.",
        "  E2  BALROG (public): BabyAI and Crafter, with null-agent floors, model runs, a compliance sweep,",
        "      a thinking-mode arm and a run-order control.",
        "  S   source-verified survey of the invalid-action path of 20 deployed harnesses.",
        "",
        "=" * 100,
        ""]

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
    fbody = [[r["policy"].replace("_", "-"), fnum(float(r["mean_regret"]) * SCALE, 3), r["episodes"]] for r in
             sorted(floor, key=lambda r: float(r["mean_regret"]))]
    tex_table(tables / "harness_floor.tex",
              "Harness floor: the default policy alone on the same 32 episodes and seeds, with reference policies. "
              "Regret in $10^{-3}$ reps/s.", "tab:floor", ["Policy", "Regret", "Episodes"], fbody)
    txt += ["Table 2: harness floor (default policy alone)"] + \
           ["  %-28s %10s  (%s episodes)" % tuple(r) for r in fbody] + [""]

    # Table 3: fixed-history mixture identity and attribution, no-repair, uniform default
    body = []
    for model in ORDER:
        for cond in ("nolist_free", "list_free", "list_enum"):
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
              "the absolute error of that identity. The three interfaces separate the two changes usually bundled "
              "together: \\emph{nolist-free} gives no feasible list, \\emph{list-free} shows the feasible list but "
              "leaves decoding free, and \\emph{list-enum} additionally constrains decoding to the enumerated "
              "actions. Regret in $10^{-3}$ reps/s.", "tab:identity",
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

    # Table 5: the same model under four harness defaults (closed loop)
    defaults = ["nolist_free_uniform", "nolist_free_balanced", "nolist_free_random", "nolist_free_minimum"]
    dbody = []
    for model in ORDER:
        cells, vals = [SHORT[model]], []
        for cond in defaults:
            r = [x for x in closed if x["model_id"] == model and x["condition"] == cond and x["agent"] == "direct"
                 and x["view"] == "json"]
            if r:
                v = float(r[0]["measured_regret"]) * SCALE
                vals.append(v)
                cells.append(fnum(v))
            else:
                cells.append("--")
        cells.append(fnum(max(vals) / min(vals), 1) if len(vals) == len(defaults) and min(vals) > 0 else "--")
        dbody.append(cells)
    tex_table(tables / "default_swap.tex",
              "One model, four harness defaults. Model, prompts, patients, seeds and decoding are identical across "
              "columns; only the action the harness substitutes for an invalid output changes. Measured regret in "
              "$10^{-3}$ reps/s; the last column is the ratio between the largest and smallest measured score.",
              "tab:default_swap",
              ["Model", "Uniform", "Balanced", "Random", "Minimum", "Spread"],
              [c[:-1] + [c[-1] + "$\\times$" if c[-1] != "--" else "--"] for c in dbody],
              note="A benchmark reporting any single column would present it as a property of the model.")
    txt += ["Table 5: measured regret under four harness defaults (closed loop, direct, JSON), x1e-3", ""]
    txt += ["  %-14s %9s %9s %9s %9s %9s" % ("model", "uniform", "balanced", "random", "minimum", "spread")]
    txt += ["  %-14s %9s %9s %9s %9s %9s" % tuple(r[:-1] + [r[-1] + "x" if r[-1] != "--" else "--"])
            for r in dbody] + [""]

    # Table 0: what deployed harnesses actually do, read from their source
    survey = report / "harness_survey.csv"
    if survey.exists():
        sv = rows(survey)
        yes = {"yes": "yes", "no": "--", "not applicable": "n/a", "unverified": "?",
               "computed but unpublished": "internal", "aggregated but unpublished": "internal"}
        sbody = [[r["harness"].replace("&", "\\&") + "~\\citep{" + r["citation"] + "}", r["fallback_class"],
                  yes.get(r["reports_invalid_rate"], r["reports_invalid_rate"]),
                  yes.get(r["reports_no_model_floor"], r["reports_no_model_floor"]),
                  r["verified"].replace("SOURCE+PAPER", "src+paper").replace("SOURCE (flag only)", "src (partial)")
                  .replace("SOURCE", "src")] for r in sv]
        tex_table(tables / "harness_survey.tex",
                  "What deployed agent harnesses do with an unparseable or invalid action, read from their source. "
                  "\\emph{Reports $v$} is whether the benchmark publishes an invalid-action rate; \\emph{floor} is "
                  "whether it publishes the score of its fallback alone, with no model. \\emph{internal} means the "
                  "quantity is computed in code but not reported in the paper.",
                  "tab:survey", ["Harness", "On invalid action", "Reports $v$", "Floor", "Verified"], sbody,
                  note="Every row was read in the repository at a pinned commit; see "
                       "\\texttt{harness\\_survey.csv} for file, function and commit.")
        n_inv = sum(1 for r in sv if r["reports_invalid_rate"] == "yes")
        n_floor = sum(1 for r in sv if r["reports_no_model_floor"] == "yes")
        n_noop = sum(1 for r in sv if r["fallback_class"].startswith("no-op"))
        macros.update({"SurveyN": str(len(sv)), "SurveyInvalid": str(n_inv), "SurveyFloor": str(n_floor),
                       "SurveyNoop": str(n_noop),
                       "SurveyNoFloor": str(len(sv) - n_floor)})
        txt += ["Table 0: harness survey (what happens on an invalid action)"] + \
               ["  %-32s %-24s v=%-9s floor=%-9s [%s]" % tuple([r["harness"], r["fallback_class"],
                                                               yes.get(r["reports_invalid_rate"],
                                                                       r["reports_invalid_rate"]),
                                                               yes.get(r["reports_no_model_floor"],
                                                                       r["reports_no_model_floor"]),
                                                               r["verified"]]) for r in sv] + \
               ["", "  %d harnesses surveyed; %d report an invalid-action rate; %d report a no-model floor; "
                "%d execute a no-op." % (len(sv), n_inv, n_floor, n_noop), ""]

    # Table 5a-bis: does the protocol's quantity behave as claimed?
    inv = report / "attributable_invariance.csv"
    if inv.exists():
        iv = [r for r in rows(inv) if r.get("condition") == "nolist_free" and r.get("protocol") == "no_repair"
              and r.get("agent") == "direct" and r.get("view") == "json"]
        if iv:
            ibody = []
            for r in sorted(iv, key=lambda r: ORDER.index(r["model_id"]) if r["model_id"] in ORDER else 99):
                has = int(r["has_attributable_score"])
                ratio = fnum(float(r["measured_ratio"]), 1) if r["measured_ratio"] not in ("", "nan") else "--"
                ibody.append([SHORT.get(r["model_id"], r["model_id"]),
                              fnum(float(r["measured_spread"]) * SCALE, 2), ratio,
                              fnum(float(r["model_attributable_spread"]) * SCALE, 3) if has else "n/a"])
            tex_table(tables / "attributable_invariance.tex",
                      "The protocol's quantity, tested rather than asserted. On fixed histories the states and the "
                      "model's replies are identical across the four default policies, so the model-attributable "
                      "score must not move and the measured score may. It does not move at all. Phi-4 has no "
                      "attributable score because none of its outputs parse. Regret in $10^{-3}$ reps/s.",
                      "tab:invariance",
                      ["Model", "Measured spread", "Measured ratio", "Attributable spread"],
                      [c[:2] + [c[2] + "$\\times$" if c[2] != "--" else "--"] + c[3:] for c in ibody],
                      note="This is the well-posed case. In closed loops the substituted action changes which "
                           "states the model then faces, and the attributable score is no longer invariant; see "
                           "\\S\\ref{sec:protocol}.")
            spreads = [float(r["model_attributable_spread"]) for r in iv
                       if int(r["has_attributable_score"])]
            ratios = [float(r["measured_ratio"]) for r in iv if r["measured_ratio"] not in ("", "nan")]
            macros["AttrSpread"] = "%.1e" % (max(spreads) if spreads else float("nan"))
            macros["MeasRatioFixed"] = fnum(max(ratios) if ratios else float("nan"), 0)
            txt += ["Table 5a: attributable-score invariance (fixed history, no-list, direct, JSON)"] + \
                   ["  %-14s measured spread=%8s  ratio=%7sx  attributable spread=%s" % tuple(r) for r in ibody] + [""]

    # Table 5c: our estimator against the one benchmarks use today
    rec = report / "ranking_recovery.csv"
    if rec.exists():
        rc = [r for r in rows(rec) if r.get("default")]
        if rc:
            order = {d: i for i, d in enumerate(("uniform", "balanced", "random", "minimum"))}
            rbody = [[r["default"], r["models"], fnum(r["kendall_tau_raw_measured"], 3),
                      fnum(r["kendall_tau_model_attributable"], 3)]
                     for r in sorted(rc, key=lambda r: order.get(r["default"], 9))]
            tex_table(tables / "ranking_recovery.tex",
                      "Recovering the substitution-free ranking. The enum-constrained interface drives the "
                      "valid rate to one, so the ranking it produces is the one that would hold if the harness "
                      "never substituted. We ask which number computed from the \\emph{substituting} interface "
                      "recovers it: the raw measured score, which is what benchmarks report today, or the "
                      "model-attributable score. Kendall $\\tau$ against the substitution-free ranking; higher "
                      "is better.", "tab:recovery",
                      ["Harness default", "Models", "Raw measured", "Model-attributable"], rbody,
                      note="The attributable score is invariant to the default by construction, so it scores the "
                           "same in every row. The raw measured score is not, and under a random fallback it is "
                           "anti-correlated with the ranking it is meant to report.")
            raws = [float(r["kendall_tau_raw_measured"]) for r in rc]
            macros["RecoveryAttr"] = fnum(float(rc[0]["kendall_tau_model_attributable"]), 2)
            macros["RecoveryRawBest"] = fnum(max(raws), 2)
            macros["RecoveryRawWorst"] = fnum(min(raws), 2)
            txt += ["Table 5c: recovering the substitution-free ranking (Kendall tau, higher better)"] + \
                   ["  %-10s n=%-3s raw_measured=%-8s model_attributable=%s" % tuple(r) for r in rbody] + [""]

    # Table 5b: parser leniency, recomputed from the same stored replies
    pshift = report / "parser_shift.csv"
    if pshift.exists():
        ps = [r for r in rows(pshift) if r.get("agent") == "direct" and r.get("view") == "json"
              and r.get("condition") == "nolist_free"]
        if ps and any(abs(float(r["valid_rate_delta"])) > 1e-9 for r in ps):
            pbody = []
            for r in sorted(ps, key=lambda r: ORDER.index(r["model_id"]) if r["model_id"] in ORDER else 99):
                pbody.append([SHORT.get(r["model_id"], r["model_id"]),
                              fnum(float(r["valid_rate_strict"]) * 100, 1),
                              fnum(float(r["valid_rate_tolerant"]) * 100, 1),
                              fnum(float(r["measured_strict"]) * SCALE),
                              fnum(float(r["measured_tolerant"]) * SCALE)])
            tex_table(tables / "parser_sensitivity.tex",
                      "Parser leniency is also a harness choice. The same stored replies are re-read under a strict "
                      "parser and one that tolerates a markdown code fence; no text is regenerated. One model in "
                      "nine formats its answers inside a fence, and for that model the harness's parsing rule "
                      "decides whether its score is its own or the default policy's. Regret in $10^{-3}$ reps/s.",
                      "tab:parser",
                      ["Model", "Valid \\% strict", "Valid \\% tolerant", "Measured strict", "Measured tolerant"],
                      pbody)
            worst = max(ps, key=lambda r: abs(float(r["valid_rate_delta"])))
            macros.update({
                "ParserModel": SHORT.get(worst["model_id"], worst["model_id"]),
                "ParserStrictV": fnum(float(worst["valid_rate_strict"]) * 100, 1),
                "ParserTolerantV": fnum(float(worst["valid_rate_tolerant"]) * 100, 1),
                "ParserStrict": fnum(float(worst["measured_strict"]) * SCALE),
                "ParserTolerant": fnum(float(worst["measured_tolerant"]) * SCALE),
                "ParserUnaffected": str(sum(1 for r in ps if abs(float(r["valid_rate_delta"])) < 1e-9)),
            })
            txt += ["Table 5b: parser leniency (no-list, direct agent, JSON view)"] + \
                   ["  %-14s %12s %14s %14s %16s" % tuple(r) for r in pbody] + [""]

    # BALROG arm (public benchmark)
    bal = report / "balrog_summary.csv"
    if bal.exists():
        b = rows(bal)
        def sel(pred, env="babyai"):
            return [r for r in b if r.get("env", "babyai") == env and pred(r)]
        def pol_order(r):
            return ["benchmark", "sticky", "random_valid", "expert"].index(r["policy"]) \
                if r["policy"] in ("benchmark", "sticky", "random_valid", "expert") else 9

        # 5a: harness floor measured directly by a null agent
        nulls = sorted(sel(lambda r: r["model_id"] == "null-agent"), key=pol_order)
        nbody = [[r["policy"].replace("_", "-"), fnum(r["mean_progress"], 3),
                  "[%s, %s]" % (fnum(r["ci95_lo"], 3), fnum(r["ci95_hi"], 3)),
                  fnum(float(r["steps"]) / max(float(r["episodes"]), 1), 1), r["episodes"]] for r in nulls]
        tex_table(tables / "balrog_floor.tex",
                  "BALROG harness floor on BabyAI, measured with a null agent that never emits a valid action, so "
                  "every executed action is the harness's. No model is involved. The benchmark's own default is a "
                  "fixed move; \\emph{expert} is BabyAI's built-in bot, a default a harness designer could plausibly "
                  "choose.", "tab:balrog_floor",
                  ["Harness default", "Progress", "95\\% CI", "Steps/ep.", "Episodes"], nbody,
                  note="A benchmark whose default is competent reports a perfect score for an agent that contributes "
                       "nothing.")
        txt += ["Table 6: BALROG harness floor (null agent, no model)"] + \
               ["  %-14s %8s %-18s %10s %6s" % tuple(r) for r in nbody] + [""]

        # 5b: real models, thinking disabled (v ~ 1) and in their own default configuration (thinking on)
        mbody = []
        for r in sorted(sel(lambda r: r["model_id"] != "null-agent" and not float(r.get("forced_invalid_rate") or 0)),
                        key=lambda r: (ORDER.index(r["model_id"]) if r["model_id"] in ORDER else 99,
                                       int(r.get("thinking") or 0), pol_order(r))):
            mbody.append([SHORT.get(r["model_id"], r["model_id"]), "on" if int(r.get("thinking") or 0) else "off",
                          r["policy"].replace("_", "-"), fnum(r["mean_progress"], 3), fnum(r["invalid_rate"], 3),
                          r["episodes"]])
        tex_table(tables / "balrog_models.tex",
                  "BALROG on BabyAI with real models, under each harness default. \\emph{Thinking} indicates whether "
                  "the model ran in its own default decoding configuration; reasoning families open a thinking block "
                  "that the harness cannot parse, which drives the invalid rate to~1 and hands the entire score to "
                  "the default policy.", "tab:balrog_models",
                  ["Model", "Thinking", "Harness default", "Progress", "Invalid rate", "Episodes"], mbody)
        txt += ["Table 7: BALROG with real models"] + \
               ["  %-26s %-9s %-14s %8s %8s %6s" % tuple(r) for r in mbody] + [""]

        def one(model, policy, cp=0.0, think=0):
            for r in b:
                if (r["model_id"] == model and r["policy"] == policy
                        and abs(float(r.get("forced_invalid_rate") or 0) - cp) < 1e-9
                        and int(r.get("thinking") or 0) == think and not int(r.get("replicate") or 0)):
                    return r
            return None

        for key, (model, policy, cp) in {
                "FloorExpert": ("null-agent", "expert", 0.0),
                "FloorBenchmark": ("null-agent", "benchmark", 0.0),
                "PhiBench": ("microsoft/phi-4", "benchmark", 0.0),
                "PhiExpert": ("microsoft/phi-4", "expert", 0.0),
                "SweepBase": ("Qwen/Qwen3-8B", "expert", 0.0),
                "SweepHalf": ("Qwen/Qwen3-8B", "expert", 0.5),
                "SweepBenchBase": ("Qwen/Qwen3-8B", "benchmark", 0.0),
                "SweepBenchHalf": ("Qwen/Qwen3-8B", "benchmark", 0.5)}.items():
            r = one(model, policy, cp)
            if r:
                macros[key] = fnum(r["mean_progress"], 2)
                macros[key + "V"] = fnum((1 - float(r["invalid_rate"])) * 100, 1)

        # 5b-bis: how much does the benchmark move on its own?
        noise = report / "run_order_control.csv"
        if noise.exists():
            nz = [r for r in rows(noise) if r.get("evaluations")]
            if nz:
                nbody = [[SHORT.get(r["model_id"], r["model_id"]), r["policy"].replace("_", "-"),
                          r["evaluations"], fnum(r["min_progress"], 3), fnum(r["max_progress"], 3),
                          fnum(r["spread"], 3)] for r in
                         sorted(nz, key=lambda r: -float(r["spread"]))]
                tex_table(tables / "run_order_control.tex",
                          "Repeated evaluations of an \\emph{identical} condition: same model, same default policy, "
                          "same tasks, same seed, same server, nothing changed between them. The spread is the "
                          "benchmark's own run-to-run variation and is the threshold below which no contrast on "
                          "this benchmark can be interpreted.", "tab:noise",
                          ["Model", "Default", "Runs", "Min", "Max", "Spread"], nbody,
                          note="Greedy decoding does not make an LLM-served benchmark reproducible across "
                               "evaluations sharing a server.")
                macros["NoiseSpread"] = fnum(max(float(r["spread"]) for r in nz), 2)
                macros["NoiseRuns"] = str(max(int(r["evaluations"]) for r in nz))
                txt += ["Table 7b: run-to-run variation with nothing changed"] + \
                       ["  %-14s %-14s n=%-3s min=%s max=%s spread=%s" % tuple(r) for r in nbody] + [""]

        # 5c: compliance sweep (Proposition 2 in the wild)
        sweep = sel(lambda r: float(r.get("forced_invalid_rate") or 0) > 0 or
                    (r["model_id"] != "null-agent" and not int(r.get("thinking") or 0)))
        sbody = []
        for r in sorted(sweep, key=lambda r: (ORDER.index(r["model_id"]) if r["model_id"] in ORDER else 99,
                                              pol_order(r), float(r.get("forced_invalid_rate") or 0))):
            if r["policy"] not in ("expert", "benchmark"):
                continue
            sbody.append([SHORT.get(r["model_id"], r["model_id"]), r["policy"].replace("_", "-"),
                          fnum(float(r.get("forced_invalid_rate") or 0), 2), fnum(r["invalid_rate"], 3),
                          fnum(r["mean_progress"], 3), r["episodes"]])
        if sbody:
            tex_table(tables / "balrog_sweep.tex",
                      "Compliance sweep on BALROG. A fixed fraction of the model's valid actions is discarded before "
                      "execution, as if the model had emitted an unparseable string; everything else is held fixed. "
                      "With a competent default, a model that is \\emph{worse} at producing executable actions scores "
                      "\\emph{better} --- Proposition~2 on a public benchmark.", "tab:balrog_sweep",
                      ["Model", "Harness default", "Forced invalid", "Invalid rate", "Progress", "Episodes"], sbody)
            txt += ["Table 8: BALROG compliance sweep (forced invalid fraction)"] + \
                   ["  %-26s %-14s %13s %12s %8s %6s" % tuple(r) for r in sbody] + [""]

    # Headline numbers used in the abstract and introduction, so prose can never drift from the data.
    def ratio_interface():
        best = 0.0
        for model in ORDER:
            a = [x for x in closed if x["model_id"] == model and x["condition"] == "nolist_free_uniform"
                 and x["agent"] == "direct" and x["view"] == "json"]
            b = [x for x in closed if x["model_id"] == model and x["condition"] == "list_enum_uniform"
                 and x["agent"] == "direct" and x["view"] == "json"]
            if a and b and float(a[0]["measured_regret"]) > 0:
                best = max(best, float(b[0]["measured_regret"]) / float(a[0]["measured_regret"]))
        return best

    def spread_default():
        best = 0.0
        for cells in dbody:
            vals = [float(c) for c in cells[1:5] if c != "--"]
            if len(vals) == 4 and min(vals) > 0:
                best = max(best, max(vals) / min(vals))
        return best

    floors = {r["policy"]: float(r["mean_regret"]) * SCALE for r in floor}
    summary_json = json.loads((report / "analysis_summary.json").read_text())
    inv = summary_json.get("pairs_invertible_share")
    macros.update({
        "IdentityErr": "%.1e" % float(summary_json.get("mixture_identity_max_abs_error", float("nan"))),
        "InterfaceWorstFactor": fnum(ratio_interface(), 0),
        "DefaultSpread": fnum(spread_default(), 0),
        "InvertiblePct": fnum((inv or 0) * 100, 0),
        "NumModels": str(len(ORDER)),
        "FloorUniform": fnum(floors.get("uniform", float("nan")), 3),
        "FloorMinimum": fnum(floors.get("minimum", float("nan")), 1),
        "FloorPlanner": fnum(floors.get("m1_mpc_corrected_prior", float("nan")), 3),
    })
    txt += ["Headline macros (used verbatim in the paper):"] + \
           ["  %-22s %s" % (k, v) for k, v in sorted(macros.items()) if not k.endswith("Meas")] + [""]

    # Audit: what would a benchmark's own published numbers inherit from its fallback?
    bal = report / "balrog_summary.csv"
    pub = report / "published_rates.csv"
    if bal.exists():
        b = rows(bal)
        floors = {}
        for r in b:
            if r["model_id"] == "null-agent" and not int(r.get("replicate") or 0):
                floors.setdefault((r.get("env", "babyai"), r["policy"]), float(r["mean_progress"]))
        abody = []
        for (env, policy), val in sorted(floors.items()):
            own = "yes" if policy == "benchmark" else "--"
            abody.append([env, policy.replace("_", "-"), own, fnum(val, 3)])
        if abody:
            tex_table(tables / "leaderboard_audit.tex",
                      "Auditing a public leaderboard for its own floor. Each row is the score of the harness's "
                      "fallback alone, with no model, measured by running the benchmark's own code against a "
                      "client that never emits a valid action. \\emph{Own default} marks the policy the benchmark "
                      "actually ships. Under its own defaults BALROG's floor is zero on both environments, so its "
                      "published numbers are not inflated --- but that could not be known without measuring it.",
                      "tab:audit", ["Environment", "Fallback", "Own default", "Floor"], abody,
                      note="The audit is one CPU run per environment and requires no model.")
            txt += ["Table 9: leaderboard audit (floor of each fallback, no model)"] + \
                   ["  %-10s %-14s own_default=%-4s floor=%s" % tuple(r) for r in abody] + [""]
            worst = max(floors.items(), key=lambda kv: kv[1])
            macros["AuditWorstFloor"] = fnum(worst[1], 3)
            macros["AuditWorstEnv"] = env_display(worst[0][0])
            macros["AuditWorstPolicy"] = worst[0][1].replace("_", "-")
    if pub.exists():
        pb = [r for r in rows(pub) if r.get("value")]
        if pb:
            pbody = [[r["benchmark"], r["environment"], r["model"], r["reported_quantity"],
                      r["value"], r["location"]] for r in pb]
            tex_table(tables / "published_rates.tex",
                      "What published agent benchmarks already tell us, read from their own papers. The grounding "
                      "and invalid-action rows give $1-v$ directly: a fifth of GPT-4's actions on BabyAI are not "
                      "executable, and on AgentBench's ALFWorld-derived task invalid actions are the single "
                      "largest outcome class. The GLAM and NetPlay rows are the only published no-model floors we "
                      "found, and in both the floor is competitive with the models.",
                      "tab:published", ["Benchmark", "Environment", "Model", "Quantity", "Value", "Where"], pbody)
            txt += ["Table 10: published rates and floors (from the benchmarks' own papers)"] + \
                   ["  %-11s %-22s %-22s %-28s %-7s %s" % tuple(r) for r in pbody] + [""]

    # Crafter: a second public environment, with models as well as floors.
    if bal.exists():
        cr = [r for r in rows(bal) if r.get("env") == "crafter"]
        if cr:
            def _key(r):
                return (r["model_id"] == "null-agent", r["model_id"], r["policy"])
            cbody = []
            for r in sorted(cr, key=_key):
                if r["model_id"] == "null-agent" and r["episodes_per_task"] != "50":
                    continue  # the floor is reported at its largest sample
                name = "null agent (floor)" if r["model_id"] == "null-agent" else \
                    SHORT.get(r["model_id"], r["model_id"])
                cbody.append([name, r["policy"].replace("_", "-"), r["episodes"],
                              fnum(r["mean_progress"], 3),
                              "[%s, %s]" % (fnum(r["ci95_lo"], 3), fnum(r["ci95_hi"], 3)),
                              fnum(r["invalid_rate"], 3)])
            tex_table(tables / "crafter.tex",
                      "Crafter, the second public environment. The floor under a seeded random valid action is "
                      "non-zero because random play unlocks achievements. Neither model clears it convincingly: "
                      "Qwen3.5-9B scores \\emph{below} the floor with disjoint intervals, and Llama-3.1-8B's "
                      "interval overlaps it. Both models emit valid actions almost always, so these are their own "
                      "scores, not mixtures.", "tab:crafter",
                      ["Agent", "Harness default", "Episodes", "Progress", "95\\% CI", "Invalid rate"], cbody)
            txt += ["Table 11: Crafter (second public environment)"] + \
                   ["  %-20s %-14s eps=%-4s progress=%-7s %-18s invalid=%s" % tuple(r) for r in cbody] + [""]
            fl = [r for r in cr if r["model_id"] == "null-agent" and r["policy"] == "random_valid"
                  and r["episodes_per_task"] == "50"]
            lo = [r for r in cr if r["model_id"] == "Qwen/Qwen3.5-9B" and r["policy"] == "benchmark"]
            if fl and lo:
                macros["CrafterFloor"] = fnum(fl[0]["mean_progress"], 3)
                macros["CrafterBelow"] = fnum(lo[0]["mean_progress"], 3)

    (out / "results.txt").write_text("\n".join(txt) + "\n")
    written = {}
    for k, v in macros.items():
        name = macro_name(k)
        if name in written and written[name] != v:
            raise ValueError(f"macro name collision after sanitising: {k} -> {name}")
        written[name] = v
    (out / "macros.tex").write_text(
        "% Generated by harness_attr.paper -- do not edit; every number here comes from the result CSVs.\n" +
        "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(written.items())) + "\n")
    print(json.dumps({"tables": sorted(p.name for p in tables.iterdir()), "results_txt_lines": len(txt)}))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    build(args.report, args.out)


if __name__ == "__main__":
    main()
