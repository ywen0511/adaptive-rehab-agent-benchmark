"""Post hoc matched-reviewer and visit-spacing sensitivities. CPU only."""

import argparse
import csv
from dataclasses import replace
from itertools import combinations
from pathlib import Path

import numpy as np

from icaps27.analysis import boot_index, summarize
from icaps27.cpu_study import Frozen, base_return, dump, sha
from icaps27.extension import REPORT, RUN, TOL, pop, read, schedule_values, tm
from icaps27.planner import Case

OUT = Path("reports/icaps27_trigger_sensitivity")
K = 2
MODES = ("exact", "at_most")
ARMS = ("ceiling", "calendar", "original", "exact", "at_most")


def exact_values(case, tab, reviewer):
    """Best return under the deployed forced-call and single-action eligibility rules."""
    F = np.full((case.n + 1, K + 1, case.B + 1), -np.inf)
    F[case.n, 0] = 0.0
    for t in reversed(range(case.n)):
        remaining = case.n - t
        b = np.flatnonzero(tab["policy"][t] >= 0)
        u, a = tab["policy"][t, b], reviewer[t, b]
        ub, ab = b - np.asarray(case.units)[u], b - np.asarray(case.units)[a]
        for k in range(min(K, remaining) + 1):
            if k < remaining:
                F[t, k, b] = case.truth[t, u] + F[t + 1, k, ub]
            if k:
                eligible = (tab["nlegal"][t, b] > 1) | (remaining == k)
                spend = case.truth[t, a] + F[t + 1, k - 1, ab]
                F[t, k, b[eligible]] = np.maximum(F[t, k, b[eligible]], spend[eligible])
    return F


def write_rows(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def fit():
    d = pop.load_restricted(RUN / "private/population.json")
    settings = read(REPORT / "frozen_settings.json")
    keys = d["dev_keys"]
    assert len(keys) == 298
    folds = {k: settings["fold_map"][d["run_ids"][k]] for k in keys}
    cases, tabs, reviewers, returns = {}, {}, {}, {}
    for key in keys:
        ep = d["episode_objects"][key]
        c = Case(ep, d["priors"][f"task/{ep.task_code}"])
        t = c.planners({1, 8})
        cases[key], tabs[key], reviewers[key] = c, t[1], t[8]["policy"]
        returns[key] = base_return(c, t[1])
    fitted, cv_rows = {}, []
    for mode in MODES:
        F = {
            k: exact_values(cases[k], tabs[k], reviewers[k])
            if mode == "exact"
            else cases[k].ceilings(tabs[k]["policy"], K, reviewers[k])[0]
            for k in keys
        }
        model, threshold, choice, cv, states = tm.select_state_rule(
            cases, tabs, reviewers, F, K, keys, folds, tm.FEATURES, returns, reviewer_targets=True
        )
        fitted[mode] = {
            **model.export(),
            "threshold": threshold,
            "selected": choice,
            "fit_states": states,
        }
        cv_rows.extend({"target": mode, **r} for r in cv)
        print(mode, choice, states, flush=True)
    dump(OUT / "fitted_rules.json", fitted)
    write_rows(OUT / "development_cv.csv", cv_rows)


def spacing(gaps, where):
    if where == "observed":
        return gaps
    intervals = list(gaps[1:])
    shortest = set(sorted(range(15), key=lambda i: (intervals[i], i))[:5])
    block = [x for i, x in enumerate(intervals) if i in shortest]
    rest = [x for i, x in enumerate(intervals) if i not in shortest]
    j = {"early": 0, "middle": 5}[where]
    reordered = (gaps[0], *rest[:j], *block, *rest[j:])
    assert len(gaps) == 16 and sorted(reordered[1:]) == sorted(intervals)
    return reordered


def evaluate():
    d = pop.load_restricted(RUN / "private/population.json")
    assert len(d["test_keys"]) == 153 and not set(d["dev_keys"]).intersection(d["test_keys"])
    settings = read(REPORT / "frozen_settings.json")
    models = {"original": Frozen(settings, 1, K)}
    for name, rule in read(OUT / "fitted_rules.json").items():
        models[name] = Frozen({"configs": {"H1_K2": {"state_rule": rule}}}, 1, K)
    with (REPORT / "extension153_cells.csv").open() as f:
        old = {r["case"]: r for r in csv.DictReader(f) if r["depth"] == "1" and r["calls"] == "2"}
    rows = []
    pairs = list(combinations(range(16), 2))
    for key in d["test_keys"]:
        ep = d["episode_objects"][key]
        cid = d["run_ids"][key]
        ctx = d["priors"][f"task/{ep.task_code}"]
        ordinary = Case(ep, ctx)
        tab = ordinary.planners({1, 8})
        base, reviewer = tab[1]["policy"], tab[8]["policy"]
        for scenario in ("observed", "early", "middle"):
            c = Case(replace(ep, gaps=spacing(ep.gaps, scenario)), ctx)
            assert np.array_equal(c.forecast, ordinary.forecast)
            v0 = c.rollout(c.follow(base))
            fr = c.ceilings(base, K, reviewer)[0][0, K, c.B]
            vals = schedule_values(c, base, reviewer, pairs)
            best_optional = max(
                v0, max(c.scheduled(base, reviewer, {t})[0] for t in range(16)), max(vals)
            )
            assert abs(fr - best_optional) < 1e-12
            row = dict(
                case=cid,
                scenario=scenario,
                ceiling=(fr - v0) * 1000,
                calendar=(vals[0] - v0) * 1000,
            )
            for name, model in models.items():
                value, visits, _ = tm.run_state_rule(
                    c, tab[1], reviewer, K, model.model, model.threshold, model.names
                )
                assert len(visits) == 2 and value <= fr + 1e-12
                row[name] = (value - v0) * 1000
                row[name + "_visits"] = " ".join(str(t + 1) for t in visits)
            row["skip_first_reaches_ceiling"] = int(
                max(v for (i, _), v in zip(pairs, vals) if i > 0) >= fr - 1e-12
            )
            if scenario == "observed":
                for arm, col in (
                    ("ceiling", "reviewer_ceiling"),
                    ("calendar", "fixed_gain"),
                    ("original", "state_gain"),
                ):
                    assert abs(row[arm] - float(old[cid][col])) < 1e-7
            rows.append(row)
    write_rows(OUT / "patient_results.csv", rows)
    panels = {
        s: sorted([r for r in rows if r["scenario"] == s], key=lambda r: r["case"])
        for s in ("observed", "early", "middle")
    }
    idx = boot_index(len(panels["observed"]))
    stats = {}
    for scenario, panel in panels.items():
        values = {a: np.array([r[a] for r in panel]) for a in ARMS}
        contrasts = {
            a + "_minus_" + b: values[a] - values[b]
            for a, b in (
                ("exact", "original"),
                ("exact", "calendar"),
                ("at_most", "original"),
                ("exact", "at_most"),
            )
        }
        pos = values["ceiling"] > TOL
        stats[scenario] = {k: summarize(v, idx) for k, v in {**values, **contrasts}.items()}
        stats[scenario]["counts"] = dict(
            positive=int(pos.sum()),
            skip_first_matches_positive=sum(
                r["skip_first_reaches_ceiling"] for r, p in zip(panel, pos) if p
            ),
            fixed_matches_positive=int(
                (pos & (np.abs(values["calendar"] - values["ceiling"]) <= TOL)).sum()
            ),
            fixed_losses=int((values["calendar"] < -TOL).sum()),
        )
    stats["middle_minus_early"] = {
        a: summarize([m[a] - e[a] for m, e in zip(panels["middle"], panels["early"])], idx)
        for a in ARMS
    }
    stats["checkpoint_sha256"] = sha(OUT / "fitted_rules.json")
    dump(OUT / "summary.json", stats)
    for s in panels:
        print(s, {a: round(stats[s][a]["mean"], 5) for a in ARMS}, stats[s]["counts"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("fit", "evaluate"))
    {"fit": fit, "evaluate": evaluate}[p.parse_args().stage]()
