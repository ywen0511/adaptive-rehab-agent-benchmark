"""Measured figures for the ICAPS 2027 draft. Reads paper/generated/measured.json (icaps27/report_build.py).

No literal result values appear in this file; every plotted number comes from the sealed run.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
D = json.loads((OUT.parent / "generated" / "measured.json").read_text())
INK, TEAL, AMBER, GRAY, BLUE = "#22343e", "#086675", "#aa572e", "#62727a", "#496887"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42,
                     "axes.labelcolor": INK, "axes.edgecolor": "#aab5b8", "xtick.color": INK, "ytick.color": INK})


def style(ax, axis="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color="#e1e6e7", lw=.7)
    ax.tick_params(length=2.5)


# ---- Opportunity: free and reviewer ceilings by K for each base depth; two-call timing at H=1 and H=3
fig, (curve, bars) = plt.subplots(1, 2, figsize=(7, 2.1), gridspec_kw={"width_ratios": [1.1, 1]})
fig.subplots_adjust(left=.08, right=.97, bottom=.24, top=.8, wspace=.62)
style(curve)
pos = np.arange(5)
for H, c, m in (("1", AMBER, "o"), ("3", TEAL, "s"), ("5", BLUE, "^")):
    curve.plot(pos, D["opportunity_curve"][H], color=c, marker=m, lw=1.5, ms=3.6, label=f"Free, $H={H}$")
    curve.plot(pos[:4], D["reviewer_curve"][H], color=c, marker=m, lw=1, ms=3, ls=":", mfc="white")
curve.set(xticks=pos, xticklabels=["0", "1", "2", "4", "16"], xlabel="Allowed changes K", ylabel="Gain over base")
curve.legend(frameon=False, fontsize=6.8, loc="upper left")
curve.set_title("A   Ceilings (dotted: deeper reviewer)", loc="left", weight="bold", fontsize=8.6)
style(bars, "x")
labels = ["Random visits", "Fixed calendar", "Intake calendar", "State trigger", "Reviewer ceiling"]
keys = ["Random", "Fixed", "Intake", "State", "Reviewer ceiling"]
y = np.arange(len(labels))
for off, H, c in ((-.18, "1", AMBER), (.18, "3", TEAL)):
    vals = [D["timing"][H][k][1] for k in keys]
    bars.barh(y + off, vals, height=.34, color=c, label=f"$P_{H}$ base")
    for yy, v in zip(y + off, vals):
        bars.text(v + .004, yy, f"{v:.3f}", va="center", fontsize=6.2, color=INK)
bars.set(yticks=y, yticklabels=labels, xlabel="Gain over base, K = 2", xlim=(0, .33))
bars.invert_yaxis()
bars.legend(frameon=False, fontsize=6.6, loc="upper right", bbox_to_anchor=(1.0, 1.32), ncol=2)
bars.set_title("B   Two calls, deeper reviewer", loc="left", weight="bold", fontsize=8.6)
fig.text(.08, .965, "MEASURED, 32 HELD-OUT PATIENTS", ha="left", fontsize=6.8, color=TEAL, weight="bold")
fig.savefig(OUT / "replanning_opportunity.pdf")
plt.close(fig)

# ---- Timing across quotas at H=1 (the only depth with reviewer opportunity) with patient-bootstrap intervals
fig, ax = plt.subplots(figsize=(3.4, 2.1))
fig.subplots_adjust(left=.17, right=.97, top=.78, bottom=.23)
style(ax)
for name, c, m, ls in (("State", TEAL, "o", "-"), ("Fixed", BLUE, "s", "--"), ("Random", GRAY, "^", ":")):
    s = D["timing"]["1"][name]
    ax.plot([1, 2, 4], s, label=name, marker=m, color=c, ls=ls, lw=1.4, ms=3.6)
    if name in D["timing_ci"]["1"]:
        lo, hi = zip(*D["timing_ci"]["1"][name])
        ax.fill_between([1, 2, 4], lo, hi, color=c, alpha=.12, lw=0)
ax.set(xticks=[1, 2, 4], xlabel="Calls per 16-visit episode", ylabel="Episode gain, $P_1$ base")
ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.27))
fig.savefig(OUT / "replanning_timing.pdf")
plt.close(fig)

# ---- Reviewers: common states (A) and own paths (B)
fig, (fixed, closed) = plt.subplots(1, 2, figsize=(7, 2.15), gridspec_kw={"width_ratios": [1.15, 1]})
fig.subplots_adjust(left=.14, right=.98, top=.76, bottom=.22, wspace=.72)
order = [("deeper_planner|native|replan", "Deeper planner"), ("qwen|json|advised", "Qwen, advised"),
         ("qwen|json|unaided", "Qwen, unaided"), ("llama|json|advised", "Llama, advised"), ("llama|json|unaided", "Llama, unaided")]
style(fixed, "x")
for i, (k, lab) in enumerate(order):
    p = D["common_state"][k]
    left = 0
    for j, part in enumerate(("better", "equal", "worse")):
        v = 100 * p[part] / p["states"]
        fixed.barh(i, v, left=left, height=.5, color=[TEAL, "#dce4e6", AMBER][j])
        if v >= 9:
            fixed.text(left + v / 2, i, f"{p[part]}", ha="center", va="center", fontsize=6.8, color="white" if j != 1 else INK)
        left += v
fixed.set(yticks=range(len(order)), yticklabels=[l for _, l in order], xlim=(0, 100), xlabel="Share of 64 common visits (%)")
fixed.invert_yaxis()
fixed.set_title("A   Same visits (JSON)", loc="left", fontsize=8.6, weight="bold")
style(closed, "x")
arms = [("deeper_planner/json_state", "Deeper, state"), ("qwen/json_state", "Qwen, state"), ("llama/json_random", "Llama, random"),
        ("llama/json_fixed", "Llama, fixed"), ("llama/json_state", "Llama, state")]
for i, (k, lab) in enumerate(arms):
    c = D["closed_loop"][k]
    closed.barh(i, c["mean"], height=.5, color=TEAL if c["mean"] >= 0 else AMBER)
    closed.errorbar(c["mean"], i, xerr=[[c["mean"] - c["ci_lo"]], [c["ci_hi"] - c["mean"]]], color=INK, lw=.8, capsize=2)
closed.axvline(0, color=GRAY, lw=.7)
lo = min(D["closed_loop"][k]["ci_lo"] for k, _ in arms)
closed.set(yticks=range(len(arms)), yticklabels=[l for _, l in arms], xlabel="Paired episode gain, two calls", xlim=(lo * 1.1, -lo * .15))
closed.invert_yaxis()
closed.set_title("B   Own paths ($P_3$, K = 2)", loc="left", fontsize=8.6, weight="bold")
fig.legend([plt.Rectangle((0, 0), 1, 1, fc=c) for c in (TEAL, "#dce4e6", AMBER)], ["Better", "Equal", "Worse"],
           loc="upper left", bbox_to_anchor=(.14, 1.0), ncol=3, fontsize=7, frameon=False)
fig.savefig(OUT / "replanning_reviewers.pdf")
plt.close(fig)

# ---- Return versus measured per-episode latency (CPU cold planner; GPU warm engine, batch 1)
cl, lat = D["closed_loop"], D["latency"]
cpu = {k: v["cold_seconds_median"] for k, v in lat["cpu"].items()}
pts = [(cpu["base_only"], 0.0, "Base", TEAL, "o"), (cpu["state_deeper"], cl["deeper_planner/json_state"]["mean"], "", TEAL, "o"),
       (cpu["always_deeper"], cl["deeper_planner/json_always"]["mean"], "", GRAY, "s"),
       (cpu["full_planner"], 0.0, "", TEAL, "o"),
       (lat["gpu_median"]["qwen_state"], cl["qwen/json_state"]["mean"], "Qwen, 2", AMBER, "D"),
       (lat["gpu_median"]["qwen_always"], cl["qwen/json_always"]["mean"], "Qwen, 16", AMBER, "D"),
       (lat["gpu_median"]["llama_state"], cl["llama/json_state"]["mean"], "Llama, 2", AMBER, "D"),
       (lat["gpu_median"]["llama_always"], cl["llama/json_always"]["mean"], "Llama, 16", AMBER, "D")]
fig, ax = plt.subplots(figsize=(3.38, 2.5))
fig.subplots_adjust(left=.19, right=.97, bottom=.2, top=.95)
style(ax)
offsets = {"Base": (-6, -12), "Qwen, 2": (-14, 6), "Qwen, 16": (-22, 6), "Llama, 2": (5, -3), "Llama, 16": (-40, -2)}
for sec, gain, name, color, marker in pts:
    ax.plot(sec, gain, marker=marker, ms=3.8, mfc=color, mec=color)
    if name:
        ax.annotate(name, (sec, gain), xytext=offsets[name], textcoords="offset points", fontsize=6.6, color=INK)
ax.annotate("deeper 2 / 16, full planner", (cpu["full_planner"], 0.0), xytext=(-8, 6), textcoords="offset points", fontsize=6.6, color=INK)
ax.set_xscale("log")
ax.set(xlabel="Median seconds per episode (log scale)", ylabel="Paired episode gain")
fig.savefig(OUT / "replanning_latency.pdf")
plt.close(fig)

# ---- Held-out display trace chosen by the predeclared rule
tr = D["trace"]
if tr.get("case"):
    fig, axes = plt.subplots(1, 3, figsize=(7, 2.1))
    fig.subplots_adjust(left=.07, right=.98, bottom=.22, top=.8, wspace=.32)
    visits = np.arange(1, 17)
    for name, c, ls in (("base", GRAY, "-"), ("fixed", BLUE, "--"), ("state", TEAL, ":")):
        p = tr["policies"][name]
        axes[0].step(visits, p["units"], where="mid", color=c, ls=ls, lw=1.3, label=name.capitalize())
        calls = [v for v, k in zip(visits, p["calls"]) if k]
        axes[0].plot(calls, [p["units"][v - 1] for v in calls], "v", color=c, ms=4)
        axes[1].plot(visits, p["budget_before"], color=c, ls=ls, lw=1.3)
        axes[2].plot(visits, p["cum_gain_1e3"], color=c, ls=ls, lw=1.3)
    for ax, t, yl in zip(axes, ("A   Executed dose units", "B   Budget before visit", "C   Cumulative gain vs base"),
                         ("Units", "Units left", "1e-3 reps/s")):
        style(ax)
        ax.set_title(t, loc="left", fontsize=8.4, weight="bold")
        ax.set(xlabel="Visit", ylabel=yl, xticks=[1, 4, 8, 12, 16])
    axes[0].legend(frameon=False, fontsize=6.8)
    fig.text(.07, .965, f"HELD-OUT CASE {tr['case']}, $P_3$, K = 2 (selected by the predeclared rule)", ha="left", fontsize=6.8, color=TEAL, weight="bold")
    fig.savefig(OUT / "measured_trace.pdf")
    plt.close(fig)
