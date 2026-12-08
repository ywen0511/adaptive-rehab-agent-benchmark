"""Summarize the original and extension panels separately; export plot source and paired uncertainty."""

import argparse
import platform
import time

import numpy as np
import pandas as pd

from icaps27.extension import REPORT, RUN, SEED, TOL, read, dump, write_csv, pop, Case, Frozen
from icaps27.analysis import deploy_state


def describe(values, idx):
    v = np.asarray(values, dtype=float)
    draw = v[idx].mean(axis=1)
    lo, hi = np.percentile(draw, [2.5, 97.5])
    return dict(
        n=len(v),
        mean=float(v.mean()),
        ci_low=float(lo),
        ci_high=float(hi),
        median=float(np.median(v)),
        max=float(v.max()),
    )


def latency(run):
    d = pop.load_restricted(run / "private/population.json")
    settings = read(run / "summary/frozen_settings.json")
    rows = []
    for key in d["test_keys"]:
        e = d["episode_objects"][key]
        ctx = d["priors"][f"task/{e.task_code}"]
        for h in (1, 2, 3, 5, 16):
            for method in ("base",) if h == 16 else ("base", "state"):
                f = None if method == "base" else Frozen(settings, h, 2)
                for repeat in range(3):
                    start = time.perf_counter()
                    c = Case(e, ctx, privileged=False)
                    tabs = c.planners({h} if f is None else {h, 8})
                    ready = time.perf_counter()
                    if f is None:
                        c.follow(tabs[h]["policy"])
                    else:
                        deploy_state(c, tabs[h], tabs[8]["policy"], 2, f)
                    end = time.perf_counter()
                    rows.append(
                        dict(
                            case=d["run_ids"][key],
                            depth=h,
                            method=method,
                            repeat=repeat,
                            total_ms=(end - start) * 1000,
                            cached_ms=(end - ready) * 1000,
                        )
                    )
    write_csv(run / "summary/cpu_latency.csv.gz", rows)
    summary = (
        pd.DataFrame(rows)
        .groupby(["depth", "method"])
        .total_ms.agg(["median", lambda x: x.quantile(0.95)])
        .reset_index()
    )
    summary.columns = ["depth", "method", "median_ms", "p95_ms"]
    dump(
        run / "summary/latency_environment.json",
        dict(
            platform=platform.platform(),
            cpu=platform.machine(),
            python=platform.python_version(),
            repetitions=3,
            cases=153,
            timing="CPU only, frozen prior, cache rebuilt per episode; scoring excluded",
            cells=summary.to_dict("records"),
        ),
    )


def summarize(run):
    report = REPORT
    report.mkdir(parents=True, exist_ok=True)
    stats = []
    main = {}
    heats = []
    locations = []
    for panel in ("original32", "extension153"):
        frame = pd.read_csv(run / "summary" / f"{panel}_cells.csv")
        for (h, k), g in frame.groupby(["depth", "calls"]):
            g = g.sort_values("case")
            idx = np.random.default_rng(SEED).integers(len(g), size=(10000, len(g)))
            for metric in (
                "free_ceiling",
                "reviewer_ceiling",
                "fixed_gain",
                "random_exact_gain",
                "state_gain",
                "intake_gain",
                "timing_gap",
                "state_minus_fixed",
                "state_minus_random",
                "base_regret",
                "full_planner_gain",
            ):
                stats.append(
                    dict(
                        panel=panel,
                        depth=int(h),
                        calls=int(k),
                        metric=metric,
                        **describe(g[metric], idx),
                    )
                )
        primary = frame[(frame.depth == 1) & (frame.calls == 2)].copy()
        m = {}
        for name, sub in (
            ("all", primary),
            ("positive", primary[primary.reviewer_ceiling > TOL]),
            ("zero", primary[primary.reviewer_ceiling <= TOL]),
        ):
            idx = np.random.default_rng(SEED).integers(len(sub), size=(10000, len(sub)))
            m[name] = dict(
                n=len(sub),
                hits=int((sub.timing_gap <= TOL).sum()),
                gap=describe(sub.timing_gap, idx),
                harmed=int((sub.fixed_gain < -TOL).sum()),
                unique_best=int((sub.n_tied == 1).sum()),
                loss_skipping_first=describe(sub.skip_first_loss_1e3, idx),
                loss_delaying_second=describe(sub.delay_second_loss_1e3, idx),
            )
        main[panel] = m
        pairs = pd.read_csv(run / "summary" / f"{panel}_pairs.csv.gz")
        positive = set(primary[primary.reviewer_ceiling > TOL].case)
        for group, data in (("all", pairs), ("positive", pairs[pairs.case.isin(positive)])):
            heat = (
                data.groupby(["first", "second"])
                .agg(mean_gain=("gain", "mean"), share_optimal=("tied_best", "mean"))
                .reset_index()
            )
            heat["panel"], heat["group"] = panel, group
            heats.append(heat)
            best = data[data.tied_best == 1]
            for visit in range(1, 17):
                frac = (
                    ((best["first"] == visit) | (best["second"] == visit)).groupby(best.case).mean()
                )
                locations.append(
                    dict(
                        panel=panel,
                        group=group,
                        visit=visit,
                        mean_share_of_tied_schedules=float(frac.mean()),
                    )
                )
    pd.concat(heats).to_csv(report / "calendar_heatmaps.csv", index=False)
    write_csv(report / "optimal_visit_shares.csv", locations)
    write_csv(report / "patient_bootstrap.csv", stats)
    dump(report / "mechanism.json", main)
    charts(report, stats, run / "summary/extension153_traces.csv")


def charts(report, stats, trace_csv):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    d = pd.DataFrame(stats)
    fig, ax = plt.subplots(figsize=(7, 3.4), layout="constrained")
    metrics = {
        "free_ceiling": "Any-action ceiling",
        "reviewer_ceiling": "P8 ceiling",
        "fixed_gain": "Fixed",
        "state_gain": "State",
        "random_exact_gain": "Random",
    }
    data = d[(d.panel == "extension153") & (d.calls == 2)]
    for offset, (metric, label) in enumerate(metrics.items()):
        g = data[data.metric == metric].sort_values("depth")
        ax.bar(np.arange(len(g)) + (offset - 2) * 0.16, g["mean"], width=0.15, label=label)
    ax.set(
        xticks=range(4),
        xticklabels=[1, 2, 3, 5],
        xlabel="Base lookahead (visits)",
        ylabel="Mean paired gain (0.001 reps/s)",
    )
    ax.legend(frameon=False, fontsize=8, ncol=3)
    fig.savefig(report / "extension_depths.png", dpi=180)
    plt.close(fig)
    fig, axs = plt.subplots(1, 2, figsize=(8, 3.6), layout="constrained")
    heat = pd.read_csv(report / "calendar_heatmaps.csv")
    for ax, (group, title) in zip(
        axs, [("all", "All 153 patients"), ("positive", "Patients with positive P8 opportunity")]
    ):
        g = heat[(heat.panel == "extension153") & (heat.group == group)]
        a = g.pivot(index="first", columns="second", values="mean_gain").reindex(
            index=range(1, 16), columns=range(2, 17)
        )
        im = ax.imshow(
            a, origin="lower", extent=(1.5, 16.5, 0.5, 15.5), cmap="viridis", aspect="equal"
        )
        ax.set(xlabel="Second review visit", ylabel="First review visit", title=title)
        fig.colorbar(im, ax=ax, shrink=0.75, label="Mean gain (0.001 reps/s)")
    fig.savefig(report / "extension_calendars.png", dpi=180)
    plt.close(fig)

    traces = pd.read_csv(trace_csv)
    cases = traces["case"].drop_duplicates().tolist()
    fig, axes = plt.subplots(2, len(cases), figsize=(8, 4.6), layout="constrained", squeeze=False)
    for column, case in enumerate(cases):
        subset = traces[traces["case"] == case]
        for policy, label, color, style in (
            ("base", "Base", "#4e5c65", "-"),
            ("fixed", "Visits 1 and 2", "#bf4e24", "--"),
        ):
            rows = subset[subset.policy == policy]
            for row, (field, ylabel) in enumerate(
                (
                    ("dose_units", "Executed dose (units)"),
                    ("budget_before", "Budget before visit (units)"),
                )
            ):
                ax = axes[row, column]
                ax.step(rows.visit, rows[field], where="mid", label=label, color=color, ls=style)
                ax.set(xticks=[1, 4, 8, 12, 16], xlim=(0.7, 16.3))
                if column == 0:
                    ax.set_ylabel(ylabel)
            axes[1, column].set_xlabel("Visit")
        returns = subset.groupby("policy").contribution_1e3.sum()
        axes[0, column].set_title(f"{case} · gain {returns['fixed'] - returns['base']:+.3f}")
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.savefig(report / "extension_trajectories.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["latency", "summarize"])
    args = p.parse_args()
    {"latency": latency, "summarize": summarize}[args.stage](RUN)
