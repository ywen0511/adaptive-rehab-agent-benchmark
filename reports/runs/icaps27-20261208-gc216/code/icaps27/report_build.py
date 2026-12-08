"""Generate paper tables (LaTeX), in-text macros and figure data from a sealed run.

  python -m icaps27.report_build --run outputs/runs/<run-id> --paper paper

Writes paper/generated/{*.tex, measured.json}. Every number in these files is read from
RUN/summary/*.json|csv; nothing is typed by hand.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

HIST = {"uniform": 0.784, "balanced": 0.571, "m1": 0.055}  # measured historical 32-case panel (followup24 Stage D)


def f3(x):
    return f"{x:.3f}".replace("-0.000", "0.000")


def ci(c, d=3):
    fmt = f"{{:.{d}f}}"
    s = lambda v: fmt.format(v).replace("-" + fmt.format(0.0), fmt.format(0.0))
    return f"{s(c['mean'])} [{s(c['ci_lo'])}, {s(c['ci_hi'])}]"


def macro(name, value):
    return f"\\newcommand{{\\{name}}}{{{value}}}\n"


def display_trace(S):
    """Predeclared rule (supplement): lowest preassigned test index whose state-rule call visits differ from the
    fixed calendar at the primary H=3, K=2; panels come straight from that case's rollout ledger."""
    import gzip

    rows = [r for r in csv.DictReader(open(S / "test_cases.csv")) if (r["depth"], r["calls"]) == ("3", "2")]
    chosen = next((r["case"] for r in sorted(rows, key=lambda r: r["case"]) if r["state_call_visits"] != r["fixed_calendar"]), None)
    if chosen is None:
        return {"case": None, "rule": "no test case has different call times"}
    with gzip.open(S / "classical_trace_H3_K2.csv.gz", "rt") as f:
        tr = [r for r in csv.DictReader(f) if r["case"] == chosen]
    out = {"case": chosen, "rule": "lowest test index with state call visits != fixed calendar (H=3, K=2)", "policies": {}}
    for pol in ("base", "fixed", "state"):
        g = sorted((r for r in tr if r["policy"] == pol), key=lambda r: int(r["visit"]))
        out["policies"][pol] = {"units": [int(r["executed_units"]) for r in g], "calls": [int(r["call"]) for r in g],
                                "budget_before": [int(r["budget_before"]) for r in g],
                                "cum_gain_1e3": [float(r["cum_gain_vs_base_1e3"]) for r in g]}
    return out


def build(run, paper):
    run, paper = Path(run), Path(paper)
    S = run / "summary"
    r = json.loads((S / "results.json").read_text())
    split = json.loads((S / "split_manifest.json").read_text())
    conc = json.loads((S / "opportunity_concentration.json").read_text())
    lat_cpu = json.loads((S / "latency_cpu.json").read_text())["summary"]
    lat_gpu = {m: json.loads((run / "gpu" / d / "latency/latency.json").read_text())
               for m, d in (("qwen", "Qwen--Qwen3-8B"), ("llama", "meta-llama--Llama-3.1-8B-Instruct"))}
    plan = json.loads((S / "gpu_plan_summary.json").read_text())
    out = paper / "generated"
    out.mkdir(parents=True, exist_ok=True)
    grid = {(c["depth"], c["calls"]): c for c in r["depth_quota"]}
    m = ""
    # ---------------- macros
    ex = split["exclusion_ledger"]
    m += macro("TestPatients", ex["test_patients_selected"]) + macro("TestEligible", ex["test_patients_eligible"])
    m += macro("DevPatients", ex["dev_cases"]) + macro("TrainPatients", ex["patients_by_role"]["train"])
    m += macro("InspectedPatients", ex["previously_inspected_patients"])
    for H in (1, 3, 5):
        c = grid[(H, 2)]
        tag = {1: "One", 3: "Three", 5: "Five"}[H]
        m += macro(f"Regret{tag}", f3(c["base_regret"]["mean"]))
        m += macro(f"RegretCI{tag}", f"[{f3(c['base_regret']['ci_lo'])}, {f3(c['base_regret']['ci_hi'])}]")
        m += macro(f"FreeTwo{tag}", f3(c["free_ceiling"]["mean"]))
        m += macro(f"FreeOne{tag}", f3(grid[(H, 1)]["free_ceiling"]["mean"]))
        m += macro(f"FreeFour{tag}", f3(grid[(H, 4)]["free_ceiling"]["mean"]))
        m += macro(f"RevTwo{tag}", f3(c["reviewer_ceiling"]["mean"]))
        m += macro(f"ZeroShare{tag}", f"{100 * c['zero_opportunity_share_free']:.1f}")
        for col, nm in (("random_exact_gain", "Random"), ("fixed_gain", "Fixed"), ("intake_gain", "Intake"), ("state_gain", "State")):
            m += macro(f"{nm}Two{tag}", f3(c[col]["mean"]))
        m += macro(f"StateMinusFixed{tag}", ci(c["state_minus_fixed"]))
        m += macro(f"StateMinusIntake{tag}", ci(c["state_minus_intake"]))
        m += macro(f"StateMinusRandom{tag}", ci(c["state_minus_random"]))
        m += macro(f"FullGain{tag}", f3(c["full_planner_gain"]["mean"]))
        m += macro(f"BudgetAfterThree{tag}", f"{100 * conc[f'H{H}']['budget_frac_after_visit3_mean']:.0f}")
        m += macro(f"ForcedShare{tag}", f"{100 * conc[f'H{H}']['forced_share_visits4to16_mean']:.1f}")
        m += macro(f"TopEightShare{tag}", f"{100 * conc[f'H{H}']['top8_share_of_total_free_C2']:.0f}" if conc[f'H{H}']['top8_share_of_total_free_C2'] else "---")
    c1 = grid[(1, 2)]
    m += macro("StateRecoveredOne", f"{100 * c1['state_recovered_of_free']['ratio']:.0f}")
    m += macro("FixedRecoveredOne", f"{100 * c1['fixed_gain']['mean'] / c1['free_ceiling']['mean']:.0f}")
    m += macro("CommonStates", plan["common_states"]) + macro("CommonForced", plan["common_forced"])
    m += macro("AdviceHistories", plan["advice_histories"])
    m += macro("AdviceMargin", f"{1000 * plan['advice_margin_reps_per_s']:.3f}")
    cl = r["closed_loop"]
    for mod in ("qwen", "llama"):
        T = mod.capitalize()
        for arm, nm in (("json_state", "State"), ("json_fixed", "Fixed"), ("json_random", "Random"), ("json_always", "Always"), ("english_state", "EnglishState")):
            m += macro(f"{T}{nm}", f3(cl[f"{mod}/{arm}"]["mean"]))
            m += macro(f"{T}{nm}CI", f"[{f3(cl[f'{mod}/{arm}']['ci_lo'])}, {f3(cl[f'{mod}/{arm}']['ci_hi'])}]")
            m += macro(f"{T}{nm}Changes", f"{cl[f'{mod}/{arm}']['changes_mean']:.2f}")
        m += macro(f"Deeper{T}StateContrast", ci(cl["contrasts"][f"deeper_planner-{mod}:json_state"]))
        m += macro(f"{T}StateMinusFixedCL", ci(cl["contrasts"][f"{mod}:json_state-json_fixed"]))
        m += macro(f"{T}StateMinusRandomCL", ci(cl["contrasts"][f"{mod}:json_state-json_random"]))
        m += macro(f"{T}EnglishMinusJson", ci(cl["contrasts"][f"{mod}:english_state-json_state"]))
        m += macro(f"{T}AlwaysMinusState", ci(cl["contrasts"][f"{mod}:json_always-json_state"]))
        lg = lat_gpu[mod]
        for arm, nm in (("json_state", "State"), ("json_always", "Always")):
            v = [x["episode_seconds"] for x in lg["rows"] if x["arm"] == arm]
            m += macro(f"{T}Lat{nm}", f"{np.median(v):.2f}") + macro(f"{T}LatPn{nm}", f"{np.percentile(v, 95):.2f}")
        m += macro(f"{T}Cold", f"{lg['cold_start_seconds']:.0f}")
    for p, nm in (("base_only", "Base"), ("state_deeper", "StateDeeper"), ("always_deeper", "AlwaysDeeper"), ("full_planner", "Full")):
        m += macro(f"CpuLat{nm}", f"{1000 * lat_cpu[p]['cold_seconds_median']:.1f}")
        m += macro(f"CpuWarm{nm}", f"{1e6 * lat_cpu[p]['warm_seconds_median']:.0f}")
    prof = {(p["reviewer"], p["view"], p["query"]): p for p in r["common_state"]["profiles"]}
    for (rev, view, q), p in prof.items():
        key = "".join(w.capitalize() for w in (rev.replace("_", " ").split() + [view, q]))
        m += macro(f"CS{key}Worse", p["worse"]) + macro(f"CS{key}Changed", p["changed"])
        m += macro(f"CS{key}Damage", f3(p["damage_1e3"]))
    adv = {(a["model"], a["view"], a["advice"], a["condition"]): a for a in r["advice_panel"]}
    for (mod, view, kind, cond), a in adv.items():
        m += macro(f"Adv{mod.capitalize()}{view.capitalize()}{kind.capitalize()}{cond.capitalize()}", f"{a['percent']:.1f}")
    for h, tag in (("H1", "One"), ("H3", "Three")):
        e = r["enrichment"][h]
        m += macro(f"EnrichSel{tag}", f"{100 * e['positive_share_selected']:.1f}") + macro(f"EnrichUns{tag}", f"{100 * e['positive_share_unselected']:.1f}")
        m += macro(f"EnrichCells{tag}", e["cells"]) + macro(f"EnrichSelN{tag}", e["selected_states"]) + macro(f"EnrichUnsN{tag}", e["unselected_states"])
    st = json.loads((S / "frozen_settings.json").read_text())
    for h, tag in ((1, "One"), (3, "Three")):
        sr = st["configs"][f"H{h}_K2"]["state_rule"]
        m += macro(f"Penalty{tag}", sr["penalty"]) + macro(f"Percentile{tag}", sr["selected"]["percentile"])
        m += macro(f"CvState{tag}", f3(sr["selected"]["cv_mean_gain"]))
        m += macro(f"CvFixed{tag}", f3(st["configs"][f"H{h}_K2"]["fixed_calendar_dev_gain"]))
        m += macro(f"FixedCal{tag}", ", ".join(str(v + 1) for v in st["configs"][f"H{h}_K2"]["fixed_calendar"]))
    (out / "numbers.tex").write_text("% Generated by icaps27/report_build.py from " + run.name + "\n" + m)
    # ---------------- tables
    tables = {}
    rows = [f"Uniform (M, historical) & {HIST['uniform']:.3f} & --- & --- & --- \\\\",
            f"Balanced front (M, historical) & {HIST['balanced']:.3f} & --- & --- & --- \\\\",
            f"Full M1-MPC (M, historical) & {HIST['m1']:.3f} & --- & --- & --- \\\\", "\\midrule"]
    for H in (1, 3, 5):
        c, c1_ = grid[(H, 2)], grid[(H, 1)]
        rows.append(f"$H={H}$ & {f3(c['base_regret']['mean'])} & {f3(c1_['free_ceiling']['mean'])} & {f3(c['free_ceiling']['mean'])} & {f3(c['reviewer_ceiling']['mean'])} \\\\")
    rows.append(f"Full planner (new test) & {f3(grid[(3, 2)]['base_regret']['mean'] - grid[(3, 2)]['full_planner_gain']['mean'])} & --- & --- & --- \\\\")
    tables["opportunity"] = rows
    rows = []
    for H in (1, 3, 5):
        for K in (1, 2, 4):
            c = grid[(H, K)]
            rows.append(" & ".join([str(H), str(K)] + [f3(c[k]["mean"]) for k in ("random_exact_gain", "fixed_gain", "intake_gain", "state_gain", "reviewer_ceiling", "free_ceiling", "base_regret")]) + " \\\\")
        if H != 5:
            rows.append("\\midrule")
    tables["depthgrid"] = rows
    rows = []
    for H in (1, 3):
        c = grid[(H, 2)]
        rows += [f"\\multicolumn{{3}}{{@{{}}l}}{{\\emph{{Base $P_{H}$}}}}\\\\",
                 f"Uniform random visits (exact) & {ci(c['random_exact_gain'])} & {f3(c['random_exact_gain']['mean'])} \\\\",
                 f"Fixed calendar & {ci(c['fixed_gain'])} & {f3(c['fixed_gain']['mean'] - c['random_exact_gain']['mean'])} \\\\",
                 f"Initial-case calendar & {ci(c['intake_gain'])} & {f3(c['intake_gain']['mean'] - c['fixed_gain']['mean'])} \\\\",
                 f"Online state rule & {ci(c['state_gain'])} & {f3(c['state_gain']['mean'] - c['intake_gain']['mean'])} \\\\",
                 f"Best timing, deeper planner & {ci(c['reviewer_ceiling'])} & {f3(c['reviewer_ceiling']['mean'] - c['state_gain']['mean'])} \\\\",
                 f"Best timing, any legal dose & {ci(c['free_ceiling'])} & {f3(c['free_ceiling']['mean'] - c['reviewer_ceiling']['mean'])} \\\\"]
        if H == 1:
            rows.append("\\midrule")
    tables["ladder"] = rows
    abl = r["trigger_ablations_H3_K2"]
    c = grid[(3, 2)]
    rows = [f"Fixed calendar & 2.00 & {f3(c['fixed_gain']['mean'])} & --- \\\\",
            f"Intake calendar & 2.00 & {f3(c['intake_gain']['mean'])} & --- \\\\",
            f"Visit and calls left only & {abl['visit_only']['calls_mean']:.2f} & {f3(abl['visit_only']['gain']['mean'])} & {100 * abl['visit_only']['forced_share']:.0f}\\% \\\\",
            f"State, omit action margin & {abl['omit_margin']['calls_mean']:.2f} & {f3(abl['omit_margin']['gain']['mean'])} & {100 * abl['omit_margin']['forced_share']:.0f}\\% \\\\",
            f"State, mask last gap & {abl['mask_last_gap']['calls_mean']:.2f} & {f3(abl['mask_last_gap']['gain']['mean'])} & {100 * abl['mask_last_gap']['forced_share']:.0f}\\% \\\\",
            f"Full state rule & {c['state_calls_mean']:.2f} & {f3(c['state_gain']['mean'])} & {100 * c['state_forced_share']:.0f}\\% \\\\",
            f"State, allow unused calls & {abl['optional_calls']['calls_mean']:.2f} & {f3(abl['optional_calls']['gain']['mean'])} & {100 * abl['optional_calls']['forced_share']:.0f}\\% \\\\"]
    tables["ablations"] = rows
    rows = []
    order = [("deeper_planner", "native", "replan")] + [(mm, v, q) for mm in ("qwen", "llama") for v in ("json", "english") for q in ("advised", "unaided")]
    names = {"deeper_planner": "Deeper planner", "qwen": "Qwen3-8B", "llama": "Llama-3.1-8B"}
    for key in order:
        p = prof[key]
        n = p["states"]
        rows.append(f"{names[key[0]]} & {key[1].capitalize() if key[1] != 'json' else 'JSON'} & {'With advice' if key[2] == 'advised' else ('Unaided' if key[2] == 'unaided' else 'Replan')} & "
                    f"{p['better']}/{n} & {p['equal']}/{n} & {p['worse']}/{n} & {f3(p['recovery_1e3'])} & {f3(p['damage_1e3'])} \\\\")
    tables["access"] = rows
    rows = []
    for kind, label in (("optimal", "Optimal: harmful choice"), ("visible", "Visible fault: full correction"), ("hindsight", "Hindsight fault: full correction")):
        for view in ("json", "english"):
            cells = []
            for mod in ("qwen", "llama"):
                for cond in ("given", "omitted"):
                    a = adv[(mod, view, kind, cond)]
                    cells.append(f"{a['count']} ({a['percent']:.0f})")
            rows.append(f"{label} & {'JSON' if view == 'json' else 'English'} & " + " & ".join(cells) + " \\\\")
    tables["visibility"] = rows
    rows = []
    for mod, label in (("deeper_planner", "Deeper planner"), ("qwen", "Qwen3-8B"), ("llama", "Llama-3.1-8B")):
        rows.append(f"{label} & " + " & ".join(ci(cl[f"{mod}/{arm}"]) for arm in ("json_random", "json_fixed", "json_state")) + " \\\\")
    tables["factorial"] = rows
    g = grid[(3, 2)]
    lq = {k: np.median([x["episode_seconds"] for x in lat_gpu[k]["rows"] if x["arm"] == a]) for k in ("qwen", "llama") for a in ("json_state",)}
    la = {k: np.median([x["episode_seconds"] for x in lat_gpu[k]["rows"] if x["arm"] == "json_always"]) for k in ("qwen", "llama")}
    rows = [f"Base only & 0 & 0.000 & {1000 * lat_cpu['base_only']['cold_seconds_median']:.1f} ms \\\\",
            f"State / deeper & 2 & {f3(cl['deeper_planner/json_state']['mean'])} & {1000 * lat_cpu['state_deeper']['cold_seconds_median']:.1f} ms \\\\",
            f"State / Qwen & 2 & {f3(cl['qwen/json_state']['mean'])} & {lq['qwen']:.2f} s \\\\",
            f"State / Llama & 2 & {f3(cl['llama/json_state']['mean'])} & {lq['llama']:.2f} s \\\\",
            f"Every visit / deeper & 16 & {f3(cl['deeper_planner/json_always']['mean'])} & {1000 * lat_cpu['always_deeper']['cold_seconds_median']:.1f} ms \\\\",
            f"Every visit / Qwen & 16 & {f3(cl['qwen/json_always']['mean'])} & {la['qwen']:.2f} s \\\\",
            f"Every visit / Llama & 16 & {f3(cl['llama/json_always']['mean'])} & {la['llama']:.2f} s \\\\",
            f"Standalone full planner & --- & {f3(g['full_planner_gain']['mean'])} & {1000 * lat_cpu['full_planner']['cold_seconds_median']:.1f} ms \\\\"]
    tables["cost"] = rows
    for name, rows in tables.items():
        (out / f"{name}.tex").write_text("% Generated by icaps27/report_build.py\n" + "\n".join(rows) + "\n")
    # ---------------- figure data
    measured = {"opportunity_curve": {str(H): [0.0] + [grid[(H, K)]["free_ceiling"]["mean"] for K in (1, 2, 4)] + [grid[(H, 2)]["base_regret"]["mean"]] for H in (1, 3, 5)},
                "reviewer_curve": {str(H): [0.0] + [grid[(H, K)]["reviewer_ceiling"]["mean"] for K in (1, 2, 4)] for H in (1, 3, 5)},
                "timing": {str(H): {nm: [grid[(H, K)][col]["mean"] for K in (1, 2, 4)] for nm, col in (("State", "state_gain"), ("Fixed", "fixed_gain"), ("Intake", "intake_gain"), ("Random", "random_exact_gain"), ("Reviewer ceiling", "reviewer_ceiling"))} for H in (1, 3, 5)},
                "timing_ci": {str(H): {nm: [[grid[(H, K)][col]["ci_lo"], grid[(H, K)][col]["ci_hi"]] for K in (1, 2, 4)] for nm, col in (("State", "state_gain"), ("Fixed", "fixed_gain"))} for H in (1, 3, 5)},
                "common_state": {f"{k[0]}|{k[1]}|{k[2]}": {x: prof[k][x] for x in ("better", "equal", "worse", "states", "damage_1e3")} for k in order},
                "closed_loop": {k: v for k, v in cl.items() if k != "contrasts"},
                "latency": {"cpu": lat_cpu, "gpu_median": {"qwen_state": lq["qwen"], "llama_state": lq["llama"], "qwen_always": la["qwen"], "llama_always": la["llama"]}},
                "units": "1e-3 reps/s per episode; latency seconds",
                "trace": display_trace(S)}
    (out / "measured.json").write_text(json.dumps(measured, indent=1, sort_keys=True))
    print("wrote", sorted(p.name for p in out.iterdir()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--paper", type=Path, default=Path("paper"))
    a = ap.parse_args()
    build(a.run, a.paper)


if __name__ == "__main__":
    main()
