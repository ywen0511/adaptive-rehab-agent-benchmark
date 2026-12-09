"""Build the lead results figure from measured validation data and paired CPU timings."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path("reports/icaps27_replanning_extension")
FOLLOW = Path("reports/icaps27_replanning_followup")
OUT = Path("paper/figures/replanning_decision.pdf")


def main():
    plt.rcParams.update({"font.size": 8, "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.1, 2.36), width_ratios=(1.22, 1.05, 0.99))
    fig.subplots_adjust(left=0.14, right=0.98, bottom=0.22, top=0.80, wspace=0.88)
    navy, teal, amber, grey = "#203848", "#08756c", "#a95025", "#67808a"
    data = pd.read_csv(ROOT / "patient_bootstrap.csv")
    stats = data[(data.panel == "extension153") & (data.depth == 1) & (data.calls == 2)].set_index(
        "metric"
    )
    matched = json.loads(Path("reports/icaps27_trigger_sensitivity/summary.json").read_text())["observed"]["exact"]
    stats.loc["matched", ["mean", "ci_low", "ci_high"]] = [matched["mean"], matched["ci_lo"], matched["ci_hi"]]
    labels = [
        ("reviewer_ceiling", "P8 ceiling", navy),
        ("fixed_gain", "Visits 1 + 2", teal),
        ("matched", "P8 target", "#4f5586"),
        ("state_gain", "Any-action target", amber),
        ("random_exact_gain", "Random", grey),
    ]
    for i, (metric, label, color) in enumerate(labels):
        row = stats.loc[metric]
        a.errorbar(
            row["mean"],
            i,
            xerr=[[row["mean"] - row.ci_low], [row.ci_high - row["mean"]]],
            fmt="o",
            ms=4,
            capsize=2,
            color=color,
        )
    a.set(
        yticks=range(len(labels)),
        yticklabels=[x[1] for x in labels],
        xticks=[0, 0.1, 0.2, 0.3],
        xlabel="Gain over one-visit base",
        ylim=(len(labels)-0.35, -0.65),
        xlim=(-0.01, 0.32),
    )
    a.set_title("A   Two calls", loc="left", weight="bold", fontsize=9)
    pairs = pd.read_csv(ROOT / "extension153_pairs.csv.gz")
    cells = pd.read_csv(ROOT / "extension153_cells.csv")
    positive = cells[(cells.depth == 1) & (cells.calls == 2) & (cells.reviewer_ceiling > 1e-9)]
    p = pairs[pairs.case.isin(positive.case)]
    restrictions = [
        ("Any pair", p),
        ("Delay call 2", p[(p["first"] == 1) & (p.second > 2)]),
        ("Skip visit 1", p[p["first"] > 1]),
    ]
    for i, (name, subset) in enumerate(restrictions):
        gain = subset.groupby("case").gain.max()
        assert len(gain) == len(positive) == 54
        v = gain.mean()
        b.barh(i, v, color=(navy, amber, grey)[i], height=0.4)
        b.text(max(v, 0) + 0.019, i, f"{abs(v):.2f}", va="center", fontsize=7)
    b.set(
        yticks=range(3),
        yticklabels=[r[0] for r in restrictions],
        xticks=[0, 0.3, 0.6],
        xlabel="Best attainable gain",
        xlim=(0, 0.84),
        ylim=(2.65, -0.65),
    )
    b.set_title("B   Timing opportunity", loc="left", weight="bold", fontsize=9)
    measures = json.loads((FOLLOW / "timing_summary.json").read_text())["methods"]
    for name, label, color, pos in (
        ("fixed_P1_P8", "Two P8 calls", amber, (-3, 7)),
        ("direct_P2", "Direct P2", teal, (3, 7)),
    ):
        v = measures[name]
        c.scatter(v["median_ms"], v["mean_regret"], s=32, color=color)
        c.annotate(
            label,
            (v["median_ms"], v["mean_regret"]),
            xytext=pos,
            textcoords="offset points",
            ha="right" if pos[0] < 0 else "left",
            fontsize=7,
            color=color,
        )
    c.set(
        xlim=(1.9, 5.7),
        ylim=(0, 0.145),
        xticks=[2, 3, 4, 5],
        yticks=[0, 0.05, 0.10],
        xlabel="Median ms per episode",
        ylabel="Mean regret",
    )
    c.set_title("C   Deployment cost", loc="left", weight="bold", fontsize=9)
    for ax in (a, b, c):
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(length=2, pad=2)
        ax.grid(axis="x", alpha=0.16)
        ax.set_axisbelow(True)
    fig.savefig(OUT, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    main()
