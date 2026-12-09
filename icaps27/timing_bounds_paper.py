"""Rebuild the manuscript's timing bounds, rolling-calendar contrasts and comparison plots."""
from pathlib import Path
import json
import os

os.environ.setdefault("SOURCE_DATE_EPOCH", "0")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from icaps27.analysis import boot_index, summarize

ROOT = Path("reports")
GEN = Path("paper/generated")
FIG = Path("paper/figures")
TOL = 1e-9


def tex_rows(name, rows):
    (GEN / name).write_text("".join(" & ".join(row) + r" \\" + "\n" for row in rows))


def plot_visit_trajectories(source):
    traces = pd.read_csv(source / "extension153_traces.csv")
    fig, axes = plt.subplots(2, 2, figsize=(7, 3.45), layout="constrained", sharex=True)
    for col, (case, title) in enumerate(
        [
            ("test105", "A   Early review reaches the bound"),
            ("test182", "B   Early review lowers return"),
        ]
    ):
        case_rows = traces.query("case == @case")
        base = case_rows.query("policy == 'base'").set_index("visit")
        fixed = case_rows.query("policy == 'fixed'").set_index("visit")
        gain = (fixed.contribution_1e3 - base.contribution_1e3).sum()
        for row, field in enumerate(["dose_units", "budget_before"]):
            ax = axes[row, col]
            ax.axvspan(0.65, 2.35, color="#f4e2c1")
            for frame, label, color, marker, style in [
                (base, "Base alone", "#303e53", "o", "-"),
                (fixed, "Fixed reviews", "#08756c", "x", "--"),
            ]:
                ax.plot(
                    frame.index,
                    frame[field],
                    label=label,
                    color=color,
                    marker=marker,
                    markersize=3.6,
                    linestyle=style,
                    linewidth=1,
                )
            ax.set_xticks([1, 4, 8, 12, 16])
            ax.spines[["right", "top"]].set_visible(False)
        axes[0, col].set_title(title, fontsize=9, fontweight="bold", loc="left")
        axes[1, col].set(xlabel="Visit", title=f"Whole-episode gain {gain:+.3f}")
        axes[1, col].title.set_fontsize(8)
    axes[0, 0].set_ylabel("Dose (units)")
    axes[1, 0].set_ylabel("Units before visit")
    axes[0, 1].legend(frameon=False, loc="upper right", fontsize=7)
    fig.savefig(FIG / "timing_patient_paths.pdf")
    plt.close(fig)


def plot_rolling_comparison(roll):
    # Describe the two patient panels on the same absolute gain scale.
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.0), layout="constrained", sharey=True)
    for ax, (split, title) in zip(
        axes, [("development", "Development"), ("validation", "Validation")]
    ):
        opportunity = pd.read_csv(roll / f"{split}_opportunity.csv").opportunity
        positive = np.sort(opportunity[opportunity > TOL].to_numpy())
        for i, value in enumerate(positive, 1):
            ax.vlines(i, 0, value, linewidth=1.5, color="#08756c")
            ax.plot(i, value, "o", color="#08756c", markersize=4)
        ax.set_xticks(range(1, len(positive) + 1))
        ax.set_xlabel("Patients with positive gap, in order")
        ax.set_title(
            f"{title}: {len(positive)} of {len(opportunity)}",
            loc="left",
            weight="bold",
            fontsize=9,
        )
        ax.axhline(0.01, linestyle=":", linewidth=0.8, color="#8e5126")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Future-specific gain\nover best common pair")
    fig.savefig(FIG / "timing_rolling_gaps.pdf")
    plt.close(fig)


def main():
    source = ROOT / "icaps27_replanning_extension"
    cells = pd.read_csv(source / "extension153_cells.csv")
    p1, p2 = [
        cells.query("depth == @depth and calls == 2").set_index("case").sort_index()
        for depth in (1, 2)
    ]
    pairs = pd.read_csv(source / "extension153_pairs.csv.gz")
    assert p1.index.equals(p2.index) and len(p1) == 153
    assert (pairs.groupby("case").size() == 120).all() and not pairs.duplicated(
        ["case", "first", "second"]
    ).any()
    best = pairs.groupby("case").gain.max().reindex(p1.index)
    gap = p1.reviewer_ceiling - best
    assert gap.abs().max() < TOL
    idx = boot_index(len(p1))

    def summary(x):
        return summarize(x.to_numpy(), idx)

    fixed = p1.base_regret - p1.fixed_gain
    oracle = p1.base_regret - p1.reviewer_ceiling
    direct = p2.base_regret
    delta = oracle - direct
    clock = json.loads(
        (ROOT / "icaps27_replanning_followup/timing_summary.json").read_text()
    )["methods"]
    tex_rows(
        "timing_deployment.tex",
        [
            [
                "$P_1$, fixed $P_8$ visits",
                f"{fixed.mean():.5f}",
                f"{clock['fixed_P1_P8']['median_ms']:.2f}",
            ],
            ["$P_1$, best $P_8$ timing", f"{oracle.mean():.5f}", r"\textemdash"],
            [
                "Direct $P_2$",
                f"{direct.mean():.5f}",
                f"{clock['direct_P2']['median_ms']:.2f}",
            ],
        ],
    )
    roll = ROOT / "icaps27_appointment_updates"
    g = (
        pd.read_csv(roll / "validation_policies.csv")
        .groupby("case")
        .intake_gain.mean()
        .reindex(p1.index)
    )
    h = (
        pd.read_csv(roll / "validation_opportunity.csv")
        .set_index("case")
        .reindex(p1.index)
    )
    assert not g.isna().any() and not h.common.isna().any()
    tex_rows(
        "timing_futures.tex",
        [
            ["Intake rule", f"{g.mean():.5f}", r"\textemdash"],
            [
                "Best common pair",
                f"{h.common.mean():.5f}",
                f"{(h.common-g).mean():.5f}",
            ],
            [
                "Best pair per future",
                f"{h.future_specific.mean():.5f}",
                f"{h.opportunity.mean():.5f}",
            ],
        ],
    )
    audit = {
        "patients": len(delta),
        "fixed_gain": p1.fixed_gain.mean(),
        "exact_two_gain": best.mean(),
        "at_most_two_gain": p1.reviewer_ceiling.mean(),
        "largest_discrepancy": gap.abs().max(),
        "exact_minus_fixed": summary(best - p1.fixed_gain),
        "direct_minus_best_return": summary(delta),
        "direct_wins": int((delta > TOL).sum()),
        "ties": int((delta.abs() <= TOL).sum()),
        "direct_losses": int((delta < -TOL).sum()),
        "common_minus_intake": summary(h.common - g),
        "separate_minus_common": summary(h.future_specific - h.common),
    }
    (GEN / "timing_bounds.json").write_text(json.dumps(audit, indent=2) + "\n")
    tex_rows(
        "timing_exact.tex",
        [
            ["Fixed visits 1 and 2", f"{p1.fixed_gain.mean():.6f}"],
            ["Best pair, exactly two", f"{best.mean():.6f}"],
            ["Best timing, up to two", f"{p1.reviewer_ceiling.mean():.6f}"],
        ],
    )
    # Visualize the actual patient differences; identical pairs are explicitly counted.
    plt.rcParams.update(
        {"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42}
    )
    fig, axes = plt.subplots(
        1,
        2,
        figsize=(7.0, 2.25),
        layout="constrained",
        gridspec_kw={"width_ratios": [1.2, 1]},
    )
    ax, b = axes
    vals = np.sort(delta[delta.abs() > TOL])
    ax.bar(
        range(len(vals)),
        vals,
        color=["#a95025" if v < 0 else "#08756c" for v in vals],
        width=0.78,
    )
    ax.axhline(0, color="#203848", lw=0.7)
    ax.set(
        xticks=[],
        xlabel="13 patients with different returns, in order",
        ylabel="Direct $P_2$ minus best review",
    )
    ax.text(
        0.03,
        0.93,
        "140 other patients tied",
        transform=ax.transAxes,
        va="top",
        fontsize=8,
    )
    ax.set_title(
        "A   Patient-level return difference", loc="left", weight="bold", fontsize=9
    )
    bins = [
        (-0.15, "Fixed $P_8$ calls", fixed, "#677d86"),
        (0.85, "Best $P_8$ timing", oracle, "#203848"),
        (1.85, "Direct $P_2$", direct, "#08756c"),
    ]
    for y, label, values, color in bins:
        s = summary(values)
        b.errorbar(
            s["mean"],
            y,
            xerr=[[s["mean"] - s["ci_lo"]], [s["ci_hi"] - s["mean"]]],
            fmt="o",
            color=color,
            ms=4,
            capsize=2,
        )
    b.set(
        yticks=[r[0] for r in bins],
        yticklabels=[r[1] for r in bins],
        xlabel="Mean regret",
        ylim=(2.35, -0.65),
        xlim=(0, None),
    )
    b.set_title("B   How close each policy gets", loc="left", weight="bold", fontsize=9)
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.tick_params(length=2)
    fig.savefig(FIG / "timing_oracle_comparison.pdf")
    plt.close(fig)
    plot_visit_trajectories(source)
    plot_rolling_comparison(roll)


if __name__ == "__main__":
    main()
