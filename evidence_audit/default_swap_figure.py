"""Layout-only default-swap candidate; requires nine complete summary series.

Never recomputes an empirical estimator or overwrites a manuscript. Input hashes
and plotted coordinates are retained; they are not raw-to-summary acceptance.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from evidence_audit.report_manifest import digest
from harness_attr.figures import SHORT, plt, rows, style

DEFAULTS = ("uniform", "balanced", "random", "minimum")
MODELS = tuple(sorted(set(SHORT) - {"null-agent"}))
MARKERS = ("o", "s", "^", "D", "v", "P", "X", "<", ">")


def coordinates(source):
    if source.stat().st_size > 16 * 1024**2:
        raise ValueError("Summary exceeds 16 MiB")
    selected = {}
    for row in rows(source):
        if (row.get("agent"), row.get("view")) != ("direct", "json"):
            continue
        if row.get("condition") not in {"nolist_free_" + d for d in DEFAULTS}:
            continue
        key = (row["model_id"], row["condition"].removeprefix("nolist_free_"))
        if key[0] not in MODELS or key in selected:
            raise ValueError("Unexpected model or duplicate series coordinate")
        value = float(row["measured_regret"]) * 1e3  # Exactly the historical units.
        if not math.isfinite(value) or value <= 0:
            raise ValueError(
                "Log-scale figure requires finite strictly positive values; no clipping/epsilon substitution"
            )
        selected[key] = value
    required = {(m, d) for m in MODELS for d in DEFAULTS}
    if set(selected) != required:
        raise ValueError("All nine models and four defaults are required")
    return [
        dict(model_id=m, label=SHORT[m], x=list(range(4)), y=[selected[m, d] for d in DEFAULTS])
        for m in MODELS
    ]


def draw(series, *, synthetic=False):
    fig, ax = plt.subplots(figsize=(5.6, 4.7))
    colors = plt.get_cmap("tab10").colors
    for i, row in enumerate(series):
        ax.plot(
            row["x"],
            row["y"],
            color=colors[i],
            marker=MARKERS[i],
            linestyle=("-", "--", "-.")[i // 3],
            linewidth=1.4,
            markersize=4,
            label=row["label"],
        )
    style(ax)
    ax.tick_params(labelsize=10)
    ax.set_yscale("log")
    ax.set_xticks(range(4), DEFAULTS)
    ax.set_xlim(-0.2, 3.2)
    ax.set_xlabel(
        "Harness default policy\n(model, prompts, patients and seeds held fixed)", fontsize=10
    )
    ax.set_ylabel(r"Measured regret ($10^{-3}$)", fontsize=10)
    ax.set_title("Changing only the substituted action", fontsize=11, loc="left")
    # Legend outside the data area: converging end points cannot overlap labels.
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.34),
        ncol=3,
        fontsize=9,
        frameon=True,
        columnspacing=0.8,
        handlelength=2,
        handletextpad=0.5,
        borderpad=0.6,
    )
    fig.subplots_adjust(left=0.15, right=0.98, top=0.89, bottom=0.37)
    if synthetic:
        fig.text(
            0.5,
            0.975,
            "SYNTHETIC LAYOUT TEST - NOT RESEARCH RESULTS",
            ha="center",
            va="top",
            fontsize=9,
            color="#9A2626",
        )
    return fig, ax


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--report", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--synthetic", action="store_true")
    a = ap.parse_args(argv)
    source = a.report.resolve() / "closed_loop_summary.csv"
    out = a.out_dir.resolve()
    historical = Path(__file__).resolve().parents[1] / "paper2"
    if out.is_relative_to(a.report.resolve()) or out.is_relative_to(historical):
        raise ValueError("New candidate output must be outside input reports and historical paper2")
    out.mkdir(parents=True, exist_ok=False)
    receipt = dict(
        schema="default_swap_layout_candidate_v1",
        status="failed",
        synthetic=a.synthetic,
        raw_to_summary_acceptance="not_performed",
        manuscript_acceptance="not_performed",
        generator_sha256=digest(__file__),
        helper_sha256=digest(Path(__file__).resolve().parents[1] / "harness_attr/figures.py"),
        limitation="Layout-only candidate. Coordinates copied from summary with historical x1000 scaling; not raw-data acceptance or complete manuscript visual review.",
    )
    fig = None
    try:
        if source.is_symlink():
            raise ValueError("Source symlink refused")
        before = digest(source)
        series = coordinates(source)
        fig, _ = draw(series, synthetic=a.synthetic)
        fig.savefig(out / "fig_default_swap.pdf", bbox_inches="tight")
        fig.savefig(out / "fig_default_swap.png", bbox_inches="tight", dpi=180)
        if digest(source) != before:
            raise ValueError("Input changed during generation")
        receipt.update(
            status="layout_candidate_generated_not_empirical_acceptance",
            input_sha256=before,
            plotted_series=series,
            outputs={p.name: digest(p) for p in out.iterdir() if p.suffix in {".pdf", ".png"}},
        )
    except (ValueError, OSError, KeyError, TypeError) as exc:
        receipt.update(error_type=type(exc).__name__, error=str(exc))
    finally:
        if fig is not None:
            plt.close(fig)
    with (out / "receipt.json").open("x") as f:
        f.write(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print(receipt["status"])
    return 0 if receipt["status"] == "layout_candidate_generated_not_empirical_acceptance" else 1


if __name__ == "__main__":
    raise SystemExit(main())
