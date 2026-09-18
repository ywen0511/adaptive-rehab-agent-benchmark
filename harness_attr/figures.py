"""Figures for the paper, drawn only from the result CSVs.

Every value plotted here is read from a file written by harness_attr.score or harness_attr.balrog_score. No number
is entered by hand, so a figure cannot drift from the tables that share its source.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Colourblind-safe; the floor is deliberately the one warm colour so it reads as the reference line everywhere.
FLOOR = "#B8452F"
MODEL = "#2D6E8E"
ALT = "#6C8E2D"
GREY = "#5A5A5A"
SHORT = {"Qwen/Qwen3-1.7B": "Qwen3-1.7B", "Qwen/Qwen3-4B": "Qwen3-4B", "Qwen/Qwen3-8B": "Qwen3-8B",
         "Qwen/Qwen3-14B": "Qwen3-14B", "Qwen/Qwen3.5-9B": "Qwen3.5-9B",
         "meta-llama/Llama-3.1-8B-Instruct": "Llama-3.1-8B", "google/gemma-3-12b-it": "Gemma-3-12B",
         "microsoft/phi-4": "Phi-4", "HuggingFaceTB/SmolLM3-3B": "SmolLM3-3B", "null-agent": "null agent"}


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#BBBBBB")
    ax.spines["bottom"].set_color("#BBBBBB")
    ax.tick_params(colors=GREY, labelsize=8)
    ax.yaxis.grid(True, color="#E8E8E8", linewidth=0.8)
    ax.set_axisbelow(True)


def fig_floor_vs_models(report: Path, out: Path):
    """The headline: on both public environments the no-model floor is at or above every model we ran."""
    b = rows(report / "balrog_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5))
    for ax, (env, eptask, default, title) in zip(axes, [
            ("babyai", "40", "expert", "BabyAI  (200 episodes, expert default)"),
            ("crafter", None, "random_valid", "Crafter  (random-valid default)")]):
        sel = [r for r in b if r.get("env") == env and not int(r.get("thinking") or 0)
               and not float(r.get("forced_invalid_rate") or 0) and not int(r.get("replicate") or 0)]
        floor = [r for r in sel if r["model_id"] == "null-agent" and r["policy"] == default]
        if env == "babyai":
            floor = [r for r in floor if r["episodes_per_task"] == eptask]
            models = [r for r in sel if r["model_id"] != "null-agent" and r["policy"] == "benchmark"
                      and r["episodes_per_task"] == eptask]
        else:
            floor = sorted(floor, key=lambda r: -int(r["episodes"]))[:1]
            models = [r for r in sel if r["model_id"] != "null-agent" and r["policy"] == "benchmark"]
        models = sorted(models, key=lambda r: float(r["mean_progress"]))
        names = [SHORT.get(r["model_id"], r["model_id"]) for r in models]
        vals = [float(r["mean_progress"]) for r in models]
        lo = [max(0.0, v - float(r["ci95_lo"])) for v, r in zip(vals, models)]
        hi = [max(0.0, float(r["ci95_hi"]) - v) for v, r in zip(vals, models)]
        ax.barh(range(len(vals)), vals, color=MODEL, height=0.62,
                xerr=[lo, hi], error_kw=dict(ecolor=GREY, elinewidth=1, capsize=2))
        ax.set_yticks(range(len(vals)))
        ax.set_yticklabels(names)
        if floor:
            f = float(floor[0]["mean_progress"])
            ax.axvline(f, color=FLOOR, linewidth=2)
            ax.axvspan(float(floor[0]["ci95_lo"]), float(floor[0]["ci95_hi"]), color=FLOOR, alpha=0.15, lw=0)
            # Anchored to the axes corner rather than to the line, so it can never sit on a bar or the title.
            ax.text(0.98, 0.04, "harness floor (no model): %.2f" % f, transform=ax.transAxes, color=FLOOR,
                    fontsize=8, va="bottom", ha="right")
        style(ax)
        ax.set_title(title, fontsize=9, color="#222222", loc="left", pad=8)
        ax.set_xlabel("mean progression", fontsize=8, color=GREY)
        ax.set_ylim(-0.9, len(vals) - 0.3)
    fig.tight_layout()
    fig.savefig(out / "fig_floor_vs_models.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_compliance_sweep(report: Path, out: Path):
    """Proposition 2 in the wild: degrading format compliance raises the score, but only under a strong default."""
    b = rows(report / "balrog_summary.csv")
    fig, ax = plt.subplots(figsize=(4.6, 3.3))
    for policy, colour, marker, label in [("expert", FLOOR, "o", "expert default"),
                                          ("benchmark", MODEL, "s", "benchmark default")]:
        pts = {}
        for r in b:
            if (r.get("env") == "babyai" and r["policy"] == policy and not int(r.get("thinking") or 0)
                    and r["model_id"] == "Qwen/Qwen3-8B" and r["episodes_per_task"] == "10"):
                pts[float(r.get("forced_invalid_rate") or 0)] = float(r["mean_progress"])
        if len(pts) > 1:
            xs = sorted(pts)
            ax.plot(xs, [pts[x] for x in xs], marker=marker, color=colour, linewidth=2, markersize=5, label=label)
    style(ax)
    ax.set_xlabel("fraction of the model's valid actions discarded", fontsize=8, color=GREY)
    ax.set_ylabel("measured progression", fontsize=8, color=GREY)
    ax.set_title("Qwen3-8B on BabyAI: making the model worse", fontsize=9, color="#222222", loc="left")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "fig_compliance_sweep.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_default_swap(report: Path, out: Path):
    """One model, four defaults: the measured score spans orders of magnitude without the model changing."""
    c = rows(report / "closed_loop_summary.csv")
    defaults = ["nolist_free_uniform", "nolist_free_balanced", "nolist_free_random", "nolist_free_minimum"]
    labels = ["uniform", "balanced", "random", "minimum"]
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for model in sorted({r["model_id"] for r in c}):
        ys = []
        for cond in defaults:
            hit = [r for r in c if r["model_id"] == model and r["condition"] == cond
                   and r["agent"] == "direct" and r["view"] == "json"]
            ys.append(float(hit[0]["measured_regret"]) * 1e3 if hit else math.nan)
        if all(not math.isnan(y) for y in ys):
            ax.plot(range(len(ys)), ys, marker="o", markersize=4, linewidth=1.4, color=MODEL, alpha=0.75)
            ax.annotate(SHORT.get(model, model), (len(ys) - 1, ys[-1]), fontsize=7, color=GREY,
                        xytext=(4, 0), textcoords="offset points", va="center")
    style(ax)
    ax.set_yscale("log")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.2, len(labels) + 0.9)
    ax.set_xlabel("harness default policy (model, prompts, patients and seeds held fixed)", fontsize=8, color=GREY)
    ax.set_ylabel(r"measured regret ($10^{-3}$)", fontsize=8, color=GREY)
    ax.set_title("Changing only the substituted action", fontsize=9, color="#222222", loc="left")
    fig.tight_layout()
    fig.savefig(out / "fig_default_swap.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_ranking_recovery(report: Path, out: Path):
    """Our estimator against the number benchmarks report today."""
    rc = [r for r in rows(report / "ranking_recovery.csv") if r.get("default")]
    order = {d: i for i, d in enumerate(("uniform", "balanced", "random", "minimum"))}
    rc = sorted(rc, key=lambda r: order.get(r["default"], 9))
    fig, ax = plt.subplots(figsize=(5.0, 3.2))
    x = range(len(rc))
    w = 0.38
    ax.bar([i - w / 2 for i in x], [float(r["kendall_tau_raw_measured"]) for r in rc], w,
           color=GREY, label="raw measured score (standard practice)")
    ax.bar([i + w / 2 for i in x], [float(r["kendall_tau_model_attributable"]) for r in rc], w,
           color=ALT, label="model-attributable score (ours)")
    ax.axhline(0, color="#999999", linewidth=1)
    style(ax)
    ax.set_xticks(list(x))
    ax.set_xticklabels([r["default"] for r in rc])
    ax.set_xlabel("harness default policy", fontsize=8, color=GREY)
    ax.set_ylabel(r"Kendall $\tau$ with the" "\n" "substitution-free ranking", fontsize=8, color=GREY)
    ax.set_title("Recovering the ranking the harness cannot touch", fontsize=9, color="#222222", loc="left")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(out / "fig_ranking_recovery.pdf", bbox_inches="tight")
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    made = []
    for fn in (fig_floor_vs_models, fig_compliance_sweep, fig_default_swap, fig_ranking_recovery):
        try:
            fn(args.report, args.out)
            made.append(fn.__name__)
        except Exception as exc:  # a missing arm should not block the rest of the build
            print("SKIP %s: %s" % (fn.__name__, exc))
    print("figures written:", ", ".join(made))


if __name__ == "__main__":
    main()
