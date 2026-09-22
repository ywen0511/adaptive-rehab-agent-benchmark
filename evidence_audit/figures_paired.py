"""Redraw the headline floor-versus-models figure from the per-episode-seeded paired runs.

The previous version of this figure was drawn from the fixed-seed summary, where every episode of a
condition was the same world. Its caption now describes paired worlds, so the plot has to come from
the same place the numbers do. Style matches harness_attr.figures so the paper stays visually of a
piece.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

FLOOR = "#B8452F"
MODEL = "#2D6E8E"
GREY = "#5A5A5A"
SEEDBASE = "c20260921"
FLOOR_TAG = "__ep32__seedc20260921r0__rngv2__cfix"          # BabyAI, 160 worlds
CRAFT_TAG = "__ep128__seedc20260921r0__rngv2__cfix"         # Crafter, 128 worlds
MODEL_TAG = "__ep32__seedc20260921r0__rngv2__cfix"   # corrected harness
LABEL = {"Qwen-Qwen3.5-9B": "Qwen3.5-9B",
         "meta-llama-Llama-3.1-8B-Instruct": "Llama-3.1-8B"}


def load(d: Path):
    out = {}
    for f in d.rglob("*_run_*.json"):
        try:
            r = json.loads(f.read_text())
        except Exception:
            continue
        out[(r.get("task"), int(r.get("ha_episode_seed", r.get("seed"))))] = float(
            r.get("progression") or 0.0)
    return out


def mean_ci(vals, draws=2000, seed=20260920):
    x = np.asarray(vals, dtype=float)
    if len(x) == 0:
        return float("nan"), float("nan"), float("nan")
    if len(set(x.tolist())) == 1:
        return float(x[0]), float(x[0]), float(x[0])
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), size=(draws, len(x)))].mean(axis=1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#BBBBBB")
    ax.spines["bottom"].set_color("#BBBBBB")
    ax.tick_params(colors=GREY, labelsize=8)
    ax.yaxis.grid(True, color="#E8E8E8", linewidth=0.8)
    ax.set_axisbelow(True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    # Both panels again. The Crafter panel was removed while its conditions were unpaired; the
    # seed is now delivered to the environment and both models were re-measured at the
    # preregistered size, so a paired floor-versus-model chart is meaningful there.
    panels = [("babyai", a.root, "expert", "BabyAI", FLOOR_TAG),
              ("crafter", a.root / "crafter", "random_valid", "Crafter", CRAFT_TAG)]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.2))
    for ax, (env, base, default, envlabel, tag) in zip(axes, panels):
        floor_dir = base / f"results_null-agent{tag}_{default}"
        floor = load(floor_dir)
        fmu, flo, fhi = mean_ci(list(floor.values()))

        names, vals, los, his = [], [], [], []
        for model, label in LABEL.items():
            d = base / f"results_{model}{tag}_{default}"
            if not d.exists():
                continue
            m = load(d)
            common = sorted(set(m) & set(floor))          # plot only worlds both conditions ran
            mu, lo, hi = mean_ci([m[k] for k in common])
            names.append(label); vals.append(mu)
            los.append(max(0.0, mu - lo)); his.append(max(0.0, hi - mu))
        order = np.argsort(vals)
        names = [names[i] for i in order]; vals = [vals[i] for i in order]
        los = [los[i] for i in order]; his = [his[i] for i in order]

        ax.barh(range(len(vals)), vals, color=MODEL, height=0.5,
                xerr=[los, his], error_kw=dict(ecolor=GREY, elinewidth=1, capsize=2))
        ax.set_yticks(range(len(vals)))
        ax.set_yticklabels(names)
        ax.axvline(fmu, color=FLOOR, linewidth=2)
        ax.axvspan(flo, fhi, color=FLOOR, alpha=0.15, lw=0)
        ax.text(0.98, 0.06, "harness floor (no model): %.3f" % fmu, transform=ax.transAxes,
                color=FLOOR, fontsize=8, va="bottom", ha="right")
        style(ax)
        dname = {"expert": "expert", "random_valid": "random-valid"}[default]
        ax.set_title("%s  (%d paired worlds, %s default)" % (envlabel, len(floor), dname),
                     fontsize=9, color="#222222", loc="left", pad=8)
        ax.set_xlabel("mean progression", fontsize=8, color=GREY)
        ax.set_ylim(-0.8, len(vals) - 0.2)
        ax.set_xlim(0, max(max(vals) + max(his) if vals else 0, fhi) * 1.18)

    fig.tight_layout()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, bbox_inches="tight")
    plt.close(fig)
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
