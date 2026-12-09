"""Write measured extension tables, macros and figures for the ICAPS 2027 manuscript.

Inputs (nothing typed by hand):
  reports/icaps27_replanning_extension/  CPU validation (patient_bootstrap.csv, *_cells.csv, mechanism.json,
                                          calendar_heatmaps.csv, *_traces.csv, latency_environment.json)
  reports/runs/<RUN_ID>/                 sealed GPU reduction (gpu_results.json, gpu_episodes.csv, gpu_common.csv)
Outputs: paper/generated/ext_*.tex, paper/generated/ext_measured.json, paper/figures/ext_*.pdf

Usage: python -m icaps27.extension_paper --report reports/runs/<RUN_ID>
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from icaps27.analysis import boot_index, summarize

CPU = Path("reports/icaps27_replanning_extension")
GEN = Path("paper/generated")
FIG = Path("paper/figures")
TOL = 1e-9  # in 1e-3 reps/s units, i.e. 1e-12 reps/s, the frozen equality tolerance
PANELS = (("original32", "Original 32"), ("extension153", "New 153"))
MODELS = (("Qwen/Qwen3-8B", "Qwen"), ("meta-llama/Llama-3.1-8B-Instruct", "Llama"))
INK, TEAL, AMBER, GRAY, BLUE, PLUM = "#22343e", "#086675", "#aa572e", "#62727a", "#496887", "#7d4f86"


def f3(x):
    return f"{x:.3f}".replace("-0.000", "0.000")


def ci(s, lo="ci_low", hi="ci_high"):
    return f"[{f3(s[lo])},\\,{f3(s[hi])}]"


def style(ax, axis="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color="#e1e6e7", lw=0.7)
    ax.tick_params(length=2.5)


def write_common_panels(lines):
    """Separate counts and values so both tables fit a single supplement column."""
    split = [line.removesuffix(r"\\").split("&") for line in lines]
    for filename, cols in (("counts", [0, 1, 2, 3, 4, 5]), ("values", [0, 1, 6, 7, 8])):
        rows = [" & ".join(fields[c].strip() for c in cols) + r" \\" for fields in split]
        (GEN / f"ext_common_{filename}.tex").write_text("\n".join(rows) + "\n")


def main(report):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42, "axes.labelcolor": INK,
                         "axes.edgecolor": "#aab5b8", "xtick.color": INK, "ytick.color": INK})
    boot = pd.read_csv(CPU / "patient_bootstrap.csv")
    mech = json.loads((CPU / "mechanism.json").read_text())
    cells = {p: pd.read_csv(CPU / f"{p}_cells.csv") for p, _ in PANELS}
    heat = pd.read_csv(CPU / "calendar_heatmaps.csv")
    gres = json.loads((report / "gpu_results.json").read_text())
    geps = pd.read_csv(report / "gpu_episodes.csv")
    gcom = pd.read_csv(report / "gpu_common.csv")
    macros, measured = {}, {}

    def B(panel, depth, calls, metric):
        r = boot[(boot.panel == panel) & (boot.depth == depth) & (boot.calls == calls) & (boot.metric == metric)]
        assert len(r) == 1, (panel, depth, calls, metric)
        return r.iloc[0].to_dict()

    # ---------- Table: H=1, K=2 validation, the two panels side by side
    rows = [("free_ceiling", "$C_2$, any change"), ("reviewer_ceiling", "$C^D_2$, $P_8$ change"),
            ("fixed_gain", "Calendar, visits 1--2"), ("intake_gain", "Intake calendar"),
            ("state_gain", "State trigger"), ("random_exact_gain", "Random (exact)"),
            ("timing_gap", "$C^D_2-{}$calendar"), ("state_minus_fixed", "State${}-{}$calendar"),
            ("state_minus_random", "State${}-{}$random")]
    lines = []
    for metric, label in rows:
        cellsx = [f"{f3(B(p, 1, 2, metric)['mean'])} {ci(B(p, 1, 2, metric))}" for p, _ in PANELS]
        lines.append(f"{label} & " + " & ".join(cellsx) + r"\\")
        if metric == "random_exact_gain":
            lines.append(r"\midrule")
    (GEN / "ext_validation.tex").write_text("\n".join(lines) + "\n")

    # ---------- Table: depth and quota grid on both panels (means)
    lines = []
    for depth in (1, 2, 3, 5):
        for calls in ((1, 2, 4) if depth != 2 else (2,)):
            vals = []
            for p, _ in PANELS:
                for metric in ("free_ceiling", "reviewer_ceiling", "fixed_gain", "state_gain"):
                    vals.append(f3(B(p, depth, calls, metric)["mean"]))
            reg = [f3(B(p, depth, calls, "base_regret")["mean"]) for p, _ in PANELS]
            lead = f"$P_{depth}$" + ("$^\\dagger$" if depth == 2 else "") if calls == (2 if depth == 2 else 1) else ""
            lines.append(f"{lead} & {calls} & {reg[0]} & " + " & ".join(vals[:4]) + f" & {reg[1]} & " + " & ".join(vals[4:]) + r"\\")
        if depth != 5:
            lines.append(r"\addlinespace")
    (GEN / "ext_depthgrid.tex").write_text("\n".join(lines) + "\n")

    # ---------- Mechanism numbers
    for p, _ in PANELS:
        for g in ("all", "positive", "zero"):
            m = mech[p][g]
            measured[f"mech/{p}/{g}"] = m
    e, o = mech["extension153"], mech["original32"]
    c153, c32 = cells["extension153"], cells["original32"]
    k12 = c153[(c153.depth == 1) & (c153.calls == 2)].set_index("case")
    o12 = c32[(c32.depth == 1) & (c32.calls == 2)].set_index("case")
    harmed = k12[k12.reviewer_ceiling - k12.fixed_gain > TOL]
    macros.update({
        "ExtN": "153", "OrigN": "32", "DevN": "298",
        "ExtPositive": str(e["positive"]["n"]), "ExtZero": str(e["zero"]["n"]),
        "OrigPositive": str(o["positive"]["n"]),
        "ExtHitsAll": str(e["all"]["hits"]), "ExtHitsPositive": str(e["positive"]["hits"]),
        "ExtHitsZero": str(e["zero"]["hits"]), "ExtHarmed": str(e["all"]["harmed"]),
        "OrigHitsAll": str(o["all"]["hits"]), "OrigHitsPositive": str(o["positive"]["hits"]),
        "ExtUniqueBest": str(e["positive"]["unique_best"]),
        "ExtTiedBest": str(e["positive"]["n"] - e["positive"]["unique_best"]),
        "ExtSkipFirst": f3(e["positive"]["loss_skipping_first"]["mean"]),
        "ExtDelaySecond": f3(e["positive"]["loss_delaying_second"]["mean"]),
        "OrigSkipFirst": f3(o["positive"]["loss_skipping_first"]["mean"]),
        "OrigDelaySecond": f3(o["positive"]["loss_delaying_second"]["mean"]),
        "ExtGapMax": f3(e["all"]["gap"]["max"]),
        "ExtHarmLosses": " and ".join(f3(v) for v in sorted(-harmed.fixed_gain)),
    })
    for p, tag in (("extension153", "Ext"), ("original32", "Orig")):
        for metric, name in (("free_ceiling", "Free"), ("reviewer_ceiling", "Rev"), ("fixed_gain", "Fixed"),
                             ("state_gain", "State"), ("random_exact_gain", "Random"), ("timing_gap", "Gap"),
                             ("state_minus_fixed", "StateMinusFixed"), ("state_minus_random", "StateMinusRandom"),
                             ("base_regret", "Regret")):
            s = B(p, 1, 2, metric)
            macros[f"{tag}{name}"] = f3(s["mean"])
            macros[f"{tag}{name}CI"] = ci(s)
        for depth, dn in ((2, "Two"), (3, "Three"), (5, "Five")):
            macros[f"{tag}Free{dn}"] = f3(B(p, depth, 2, "free_ceiling")["mean"])
            macros[f"{tag}Rev{dn}"] = f3(B(p, depth, 2, "reviewer_ceiling")["mean"])
            macros[f"{tag}Regret{dn}"] = f3(B(p, depth, 2, "base_regret")["mean"])
            pos = cells[p][(cells[p].depth == depth) & (cells[p].calls == 2)]
            macros[f"{tag}RevPositive{dn}"] = str(int((pos.reviewer_ceiling > TOL).sum()))
    macros["ExtRecovered"] = f"{100 * B('extension153', 1, 2, 'fixed_gain')['mean'] / B('extension153', 1, 2, 'reviewer_ceiling')['mean']:.1f}"
    macros["ExtFixedOfFree"] = f"{100 * B('extension153', 1, 2, 'fixed_gain')['mean'] / B('extension153', 1, 2, 'free_ceiling')['mean']:.1f}"
    lat = json.loads((CPU / "latency_environment.json").read_text())
    for r in lat["cells"]:
        if (r["depth"], r["method"]) in ((1, "base"), (1, "state"), (16, "base")):
            macros[{(1, "base"): "ExtLatBase", (1, "state"): "ExtLatState", (16, "base"): "ExtLatFull"}[(r["depth"], r["method"])]] = f"{r['median_ms']:.2f}"

    # ---------- GPU closed loop and common-state results
    idx = boot_index(153)
    cases = sorted(k12.index)
    gl = []
    for model, mtag in MODELS:
        for arm, atag in (("json_fixed", "Fixed"), ("json_state", "State")):
            s = gres[model][arm]
            d = gres[model][arm + "_minus_P8"]
            g = geps[(geps.model == model) & (geps.arm == arm)].set_index("case").loc[cases, "gain"]
            p8 = k12.loc[cases, "fixed_gain" if arm == "json_fixed" else "state_gain"]
            free = k12.loc[cases, "free_ceiling"]
            pos = free > TOL
            macros[f"Ext{mtag}{atag}"] = f3(s["mean"])
            macros[f"Ext{mtag}{atag}CI"] = f"[{f3(s['ci_lo'])}, {f3(s['ci_hi'])}]"
            macros[f"Ext{mtag}{atag}MinusPEight"] = f3(d["mean"])
            macros[f"Ext{mtag}{atag}MinusPEightCI"] = f"[{f3(d['ci_lo'])}, {f3(d['ci_hi'])}]"
            counts = dict(pos=int((g > TOL).sum()), zero=int((g.abs() <= TOL).sum()), neg=int((g < -TOL).sum()),
                          above_p8=int((g - p8 > TOL).sum()), below_p8=int((g - p8 < -TOL).sum()),
                          above_free=int((g - free > TOL).sum()))
            sub = {}
            for name, mask in (("positive", pos), ("zero", ~pos)):
                gi = g[mask].to_numpy()
                sub[name] = dict(n=int(mask.sum()), mean=float(gi.mean()) if len(gi) else None)
            macros.update({f"Ext{mtag}{atag}Pos": str(counts["pos"]), f"Ext{mtag}{atag}Neg": str(counts["neg"]),
                           f"Ext{mtag}{atag}Zero": str(counts["zero"]), f"Ext{mtag}{atag}AboveFree": str(counts["above_free"])})
            gl.append(dict(model=mtag, arm=atag, gain=s, minus_p8=d, counts=counts, subgroups=sub))
            lines_label = f"{mtag} & {'Calendar' if atag == 'Fixed' else 'State'}"
        sm = gres[model]["state_minus_fixed"]
        macros[f"Ext{mtag}StateMinusFixed"] = f3(sm["mean"])
        macros[f"Ext{mtag}StateMinusFixedCI"] = f"[{f3(sm['ci_lo'])}, {f3(sm['ci_hi'])}]"
    for arm, atag in (("json_fixed", "Fixed"), ("json_state", "State")):
        s = gres["Qwen_minus_Llama_" + arm]
        macros[f"ExtQwenMinusLlama{atag}"] = f3(s["mean"])
        macros[f"ExtQwenMinusLlama{atag}CI"] = f"[{f3(s['ci_lo'])}, {f3(s['ci_hi'])}]"
    measured["closed_loop"] = gl

    lines = []
    p8 = {"Fixed": B("extension153", 1, 2, "fixed_gain"), "State": B("extension153", 1, 2, "state_gain")}
    for atag, alabel in (("Fixed", "Cal."), ("State", "State")):
        s = p8[atag]
        lines.append(f"$P_8$ & {alabel} & {f3(s['mean'])} {ci(s)} & \\\\")
        for r in gl:
            if r["arm"] == atag:
                c = r["counts"]
                lines.append(f"{r['model']} & {alabel} & {f3(r['gain']['mean'])} [{f3(r['gain']['ci_lo'])},\\,{f3(r['gain']['ci_hi'])}]"
                             f" & {f3(r['minus_p8']['mean'])} [{f3(r['minus_p8']['ci_lo'])},\\,{f3(r['minus_p8']['ci_hi'])}]"
                             " \\\\")
        if atag == "Fixed":
            lines.append(r"\midrule")
    (GEN / "ext_closedloop.tex").write_text("\n".join(lines) + "\n")

    # Common-state: deduplicated union of fixed and state visits on the H=1 base path.
    uniq = gcom.drop_duplicates(subset=["case", "visit", "model", "query"])
    measured["common_unique_histories"] = int(len(uniq) / 4)
    macros["ExtCommonStates"] = str(measured["common_unique_histories"])
    lines, cs = [], {}
    for model, mtag in MODELS:
        for q in ("advised", "unaided"):
            u = uniq[(uniq["model"] == model) & (uniq["query"] == q)]
            better, harm = int(u.better.sum()), int(u.harm.sum())
            keep = len(u) - better - harm
            per = u.groupby("case").delta.sum().reindex(cases, fill_value=0.0)
            s = summarize(per.to_numpy(), idx)
            rec, dam = float(u.recovery.sum() / 153), float(u.damage.sum() / 153)
            cs[f"{mtag}/{q}"] = dict(states=len(u), changed=int(u.changed.sum()), better=better, equal=keep, worse=harm,
                                     signed_per_patient=s, recovery_per_patient=rec, damage_per_patient=dam)
            tag = f"ExtCS{mtag}{q.capitalize()}"
            macros.update({f"{tag}Changed": str(int(u.changed.sum())), f"{tag}Better": str(better), f"{tag}Worse": str(harm),
                           f"{tag}Signed": f3(s["mean"]), f"{tag}Recovery": f3(rec), f"{tag}Damage": f3(dam)})
            lines.append(f"{mtag if q == 'advised' else ''} & {q.capitalize()} & {int(u.changed.sum())} & {better} & {keep} & {harm}"
                         f" & {f3(rec)} & {f3(dam)} & {f3(s['mean'])} [{f3(s['ci_lo'])}, {f3(s['ci_hi'])}] \\\\")
    measured["common_state"] = cs
    (GEN / "ext_common.tex").write_text("\n".join(lines) + "\n")
    write_common_panels(lines)


    (GEN / "ext_numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in sorted(macros.items())))
    measured["macros"] = macros
    (GEN / "ext_measured.json").write_text(json.dumps(measured, indent=1, default=float))

    # ---------- Figure: ceilings and realized policies, panels kept separate; depth panel
    fig, axes = plt.subplots(1, 3, figsize=(7, 2.3), gridspec_kw={"width_ratios": [1, 1, 1.05]})
    fig.subplots_adjust(left=.075, right=.985, bottom=.17, top=.8, wspace=.42)
    spec = [("free_ceiling", "Ceiling, any change", "#c9d3d6", None), ("reviewer_ceiling", "Ceiling, $P_8$ change", GRAY, None),
            ("fixed_gain", "Fixed calendar 1--2", TEAL, None), ("state_gain", "State trigger", AMBER, None),
            ("random_exact_gain", "Random (exact)", BLUE, None)]
    for ax, (p, plabel), letter in zip(axes[:2], PANELS, "AB"):
        style(ax)
        for i, (metric, label, color, _) in enumerate(spec):
            s = B(p, 1, 2, metric)
            ax.bar(i, s["mean"], width=.72, color=color, label=label)
            ax.errorbar(i, s["mean"], yerr=[[s["mean"] - s["ci_low"]], [s["ci_high"] - s["mean"]]], color=INK, lw=.8, capsize=2)
        ax.set(xticks=[], ylim=(0, .47), ylabel="Gain over $P_1$ ($10^{-3}$ reps/s)" if letter == "A" else "")
        ax.set_title(f"{letter}   {plabel} ($H$=1, $K$=2)", loc="left", fontsize=8.4, weight="bold")
    axes[0].legend(frameon=False, fontsize=6.6, ncol=5, loc="upper left", bbox_to_anchor=(0, 1.36), handlelength=1.2, columnspacing=.9)
    ax = axes[2]
    style(ax)
    depths = [1, 2, 3, 5]
    for metric, label, color, marker, ls in (("free_ceiling", "Ceiling, any", GRAY, "o", "-"),
                                             ("reviewer_ceiling", "Ceiling, $P_8$", INK, "s", ":"),
                                             ("fixed_gain", "Calendar", TEAL, "^", "--")):
        off = {"free_ceiling": -.08, "reviewer_ceiling": 0, "fixed_gain": .08}[metric]
        ax.plot([h + off for h in depths], [B("extension153", h, 2, metric)["mean"] for h in depths], color=color, marker=marker, ls=ls,
                lw=1.3, ms=3.8, mfc="white" if metric == "reviewer_ceiling" else color, label=label)
    ax.set(xticks=depths, xlabel="Base lookahead $H$ (markers offset)", ylim=(-.01, .27))
    ax.legend(frameon=False, fontsize=6.6)
    ax.set_title("C   New 153, $K$=2, by depth", loc="left", fontsize=8.4, weight="bold")
    fig.savefig(FIG / "ext_validation.pdf")
    plt.close(fig)

    # ---------- Figure: all 120 two-visit calendars, per panel (opportunity-positive patients)
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.75))
    fig.subplots_adjust(left=.06, right=.9, bottom=.14, top=.86, wspace=.18)
    vmax = heat[heat.group == "positive"].mean_gain.max()
    for ax, (p, plabel), letter in zip(axes, PANELS, "AB"):
        h = heat[(heat.panel == p) & (heat.group == "positive")]
        M = np.full((16, 16), np.nan)
        for r in h.itertuples():
            M[r.second - 1, r.first - 1] = r.mean_gain
        im = ax.imshow(M, origin="lower", cmap="viridis", vmin=0, vmax=vmax, aspect="auto")
        best = h.loc[h.mean_gain.idxmax()]
        ax.plot(best["first"] - 1, best["second"] - 1, marker="o", mfc="none", mec="white", ms=7, mew=1.2)
        ax.set(xticks=[0, 3, 7, 11, 15], xticklabels=[1, 4, 8, 12, 16], yticks=[0, 3, 7, 11, 15], yticklabels=[1, 4, 8, 12, 16],
               xlabel="First call visit", ylabel="Second call visit" if letter == "A" else "")
        n = mech[p]["positive"]["n"]
        ax.set_title(f"{letter}   {plabel}: {n} patients with opportunity", loc="left", fontsize=8.4, weight="bold")
        ax.spines[["top", "right"]].set_visible(False)
    cax = fig.add_axes([.915, .14, .015, .72])
    fig.colorbar(im, cax=cax).set_label("Mean gain, $10^{-3}$ reps/s", fontsize=7)
    fig.savefig(FIG / "ext_calendars.pdf")
    plt.close(fig)

    # ---------- Figure: reviewer substitution on the H=1 base
    fig, (left, right) = plt.subplots(1, 2, figsize=(7, 2.2), gridspec_kw={"width_ratios": [1.05, 1]})
    fig.subplots_adjust(left=.16, right=.98, top=.76, bottom=.22, wspace=.62)
    style(left, "x")
    order = [("Qwen/advised", "Qwen, advised"), ("Qwen/unaided", "Qwen, unaided"),
             ("Llama/advised", "Llama, advised"), ("Llama/unaided", "Llama, unaided")]
    for i, (k, lab) in enumerate(order):
        p = cs[k]
        lft = 0
        for j, part in enumerate(("better", "equal", "worse")):
            v = 100 * p[part] / p["states"]
            left.barh(i, v, left=lft, height=.5, color=[TEAL, "#dce4e6", AMBER][j])
            if v >= 8:
                left.text(lft + v / 2, i, f"{p[part]}", ha="center", va="center", fontsize=6.6, color="white" if j != 1 else INK)
            lft += v
    left.set(yticks=range(len(order)), yticklabels=[l for _, l in order], xlim=(0, 100),
             xlabel=f"Share of {cs['Qwen/advised']['states']} common $P_1$ visits (%)")
    left.invert_yaxis()
    left.set_title("A   Same visits, base advice given or not", loc="left", fontsize=8.4, weight="bold")
    fig.legend([plt.Rectangle((0, 0), 1, 1, fc=c) for c in (TEAL, "#dce4e6", AMBER)], ["Better", "Equal", "Worse"],
               loc="upper left", bbox_to_anchor=(.16, 1.0), ncol=3, fontsize=7, frameon=False)
    style(right, "x")
    bars = [("$P_8$, calendar", p8["Fixed"]["mean"], p8["Fixed"]["ci_low"], p8["Fixed"]["ci_high"], TEAL),
            ("$P_8$, state", p8["State"]["mean"], p8["State"]["ci_low"], p8["State"]["ci_high"], TEAL)]
    for r in gl:
        bars.append((f"{r['model']}, {'calendar' if r['arm'] == 'Fixed' else 'state'}", r["gain"]["mean"], r["gain"]["ci_lo"],
                     r["gain"]["ci_hi"], AMBER if r["gain"]["mean"] < 0 else PLUM))
    for i, (lab, m, lo, hi, c) in enumerate(bars):
        right.barh(i, m, height=.5, color=c)
        right.errorbar(m, i, xerr=[[m - lo], [hi - m]], color=INK, lw=.8, capsize=2)
    right.axvline(0, color=GRAY, lw=.7)
    right.set(yticks=range(len(bars)), yticklabels=[b[0] for b in bars], xlabel="Paired episode gain over $P_1$, two calls")
    right.invert_yaxis()
    right.set_title("B   Own paths, New 153", loc="left", fontsize=8.4, weight="bold")
    fig.savefig(FIG / "ext_reviewers.pdf")
    plt.close(fig)
    print(json.dumps(macros, indent=0)[:4000])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    main(ap.parse_args().report)
