"""Reconstruct the frozen cohort, fit only the supplementary H2/K2 rule, and run CPU validation."""

import argparse
import csv
import json
from itertools import combinations
from pathlib import Path

import numpy as np

from icaps27 import population as pop
from icaps27 import timing as tm
from icaps27.cpu_study import Frozen, base_return, dump, env_seed, sha, write_csv
from icaps27.planner import Case

BASELINE = Path("reports/runs/icaps27-20261208-gc216/results")
REPORT = Path("reports/icaps27_replanning_extension")
RUN = Path("outputs/runs/icaps27-replanning-extension")
TOL = 1e-9  # in 0.001 reps/s
CELLS = [(h, k) for h in (1, 3, 5) for k in (1, 2, 4)] + [(2, 2)]
PROTOCOL = "fc2dfdb"
SEED = 20271208


def read(path):
    return json.loads(path.read_text())


def freeze(run):
    d, summary = pop.freeze(all_test=True)
    original = read(BASELINE / "split_manifest.json")
    keys = d["test_keys"]
    assert len(keys) == 185 and len(d["dev_keys"]) == 298
    assert pop.digest(keys[:32]) == original["test_key_digest"]
    for name in ("historical_panel_digests", "dev_key_digest", "simulator_inputs", "grid_mapping"):
        if summary[name] != original[name]:
            raise ValueError(f"Original cohort reconstruction differs: {name}")
    assert len({d["episodes"][k]["patient_cluster"] for k in keys}) == len(keys)
    assert not (
        {d["episodes"][k]["patient_cluster"] for k in keys}
        & {d["episodes"][k]["patient_cluster"] for k in d["dev_keys"]}
    )
    d["original_keys"], d["test_keys"] = keys[:32], keys[32:]
    cert = dict(
        protocol_commit=PROTOCOL,
        original=pop.digest(keys[:32]),
        extension=pop.digest(keys[32:]),
        development=summary["dev_key_digest"],
        original_n=32,
        extension_n=153,
        development_n=298,
        run_ids=[d["run_ids"][k] for k in keys[32:]],
        input_manifest=summary["simulator_inputs"],
        reconstructed_prior=summary["prior_digest"],
        archived_prior=original["prior_digest"],
        settings_sha256=sha(BASELINE / "frozen_settings.json"),
    )
    assert cert["settings_sha256"] == read(BASELINE / "frozen_settings.sha256.json")["sha256"]
    dump(run / "private/population.json", d)
    dump(run / "summary/cohort.json", cert)
    print(
        "Cohort frozen; prior exact hash match:",
        cert["archived_prior"] == cert["reconstructed_prior"],
        flush=True,
    )


def prep(data, key, depths):
    e = data["episode_objects"][key]
    c = Case(e, data["priors"][f"task/{e.task_code}"])
    t = c.planners(set(depths) | {8, 16})
    assert c.check_full(t[16])
    return c, t


def fit(run):
    d = pop.load_restricted(run / "private/population.json")
    keys, ids = d["dev_keys"], d["run_ids"]
    settings = read(BASELINE / "frozen_settings.json")
    cases, tabs, rev, returns, fs, base = {}, {}, {}, {}, {}, {}
    for key in keys:
        c, t = prep(d, key, [2])
        cases[key], tabs[key], rev[key] = c, t[2], t[8]["policy"]
        base[key] = base_return(c, t[2])
        fs[key] = c.ceilings(t[2]["policy"], 2)[0]
        sched, returns[key] = tm.calendar_returns(c, t[2], rev[key], 2)
    folds = {k: settings["fold_map"][ids[k]] for k in keys}
    model, thr, choice, cv, states = tm.select_state_rule(
        cases, tabs, rev, fs, 2, keys, folds, tm.FEATURES, base
    )
    best = tm.best_calendar(returns, keys, base)
    settings["configs"]["H2_K2"] = dict(
        fixed_calendar=list(sched[best]),
        state_rule={**model.export(), "threshold": thr, "selected": choice, "fit_states": states},
    )
    dump(run / "summary/frozen_settings.json", settings)
    write_csv(run / "summary/H2_development_cv.csv", cv)
    print("H2 frozen on development", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("freeze", "fit", "evaluate", "gpu-plan"))
    ap.add_argument("--run", type=Path, default=RUN)
    a = ap.parse_args()
    {"freeze": freeze, "fit": fit, "evaluate": evaluate, "gpu-plan": gpu_plan}[a.stage](a.run)


def schedule_values(case, base, reviewer, schedules):
    """Evaluate all fixed schedules in parallel with one budget per trajectory."""
    count = len(schedules)
    calls = np.zeros((case.n, count), dtype=bool)
    a = np.asarray(schedules)
    calls[a.T, np.arange(count)] = True
    b = np.full(count, case.B)
    v = np.zeros(count)
    for t in range(case.n):
        j = np.where(calls[t], reviewer[t, b], base[t, b])
        if np.any(j < 0):
            raise ValueError("Infeasible schedule")
        v += case.truth[t, j]
        b -= np.asarray(case.units)[j]
    return v


def dev_cache(data):
    keys = data["dev_keys"]
    sigs, bases = {}, {h: {} for h, _ in CELLS}
    returns = {hk: {} for hk in CELLS}
    for key in keys:
        c, t = prep(data, key, [1, 2, 3, 5])
        sigs[key] = tm.intake_signature(c)
        for h, k in CELLS:
            base = t[h]["policy"]
            bases[h][key] = base_return(c, t[h])
            returns[h, k][key] = schedule_values(
                c, base, t[8]["policy"], list(combinations(range(c.n), k))
            )
    return sigs, bases, returns


def track(case, tab, reviewer, schedules, case_id, target):
    for name, visits in schedules:
        v, acts = case.scheduled(tab["policy"], reviewer, set(visits))
        b = case.B
        for t, j in enumerate(acts):
            target.append(
                dict(
                    case=case_id,
                    policy=name,
                    visit=t + 1,
                    budget_before=b,
                    reviewed=int(t in visits),
                    dose_units=case.units[j],
                    base_units=case.units[int(tab["policy"][t, b])],
                    contribution_1e3=case.truth[t, j] * 1000,
                )
            )
            b -= case.units[j]


def evaluate(run):
    data = pop.load_restricted(run / "private/population.json")
    settings = read(run / "summary/frozen_settings.json")
    verify_frozen(settings)
    out = run / "summary"
    keys_dev, ids = data["dev_keys"], data["run_ids"]
    sigs, bases, returns = dev_cache(data)
    old = {
        (r["case"], int(r["depth"]), int(r["calls"])): r
        for r in csv.DictReader((BASELINE / "test_cases.csv").open())
    }
    maxerr = 0.0
    for panel, keys in (("original32", data["original_keys"]), ("extension153", data["test_keys"])):
        rows, pairs, traces = [], [], []
        for key in keys:
            rid = ids[key]
            c, t = prep(data, key, [1, 2, 3, 5])
            rev = t[8]["policy"]
            for h in (1, 3, 5, 2):
                ht = t[h]
                base = ht["policy"]
                v0 = base_return(c, ht)
                full = base_return(c, t[16])
                free = c.ceilings(base, 16)
                rr = c.ceilings(base, 4, rev)
                fv = free[0][0, :, c.B]
                rv = rr[0][0, :, c.B]
                assert abs(fv[0] - v0) < 1e-12 and abs(fv[16] - c.vstar[0, c.B]) < 1e-12
                assert np.all(rv <= fv[:5] + 1e-12) and np.min(np.diff(rv)) >= -1e-12
                for k in (2,) if h == 2 else (1, 2, 4):
                    cals = list(combinations(range(c.n), k))
                    vals = schedule_values(c, base, rev, cals)
                    fixed = tuple(settings["configs"][f"H{h}_K{k}"]["fixed_calendar"])
                    vfixed = vals[cals.index(fixed)]
                    assert abs(vfixed - c.scheduled(base, rev, set(fixed))[0]) < 1e-12
                    idx, _, _ = tm.intake_calendar(
                        tm.intake_signature(c), keys_dev, sigs, returns[h, k], bases[h], ids
                    )
                    f = Frozen(settings, h, k)
                    vs, cv, _ = tm.run_state_rule(c, ht, rev, k, f.model, f.threshold, f.names)
                    witness, _ = c.witness(*rr, k)
                    assert abs(c.rollout(witness) - rv[k]) < 1e-12
                    row = dict(
                        case=rid,
                        depth=h,
                        calls=k,
                        base_regret=c.vstar[0, c.B] - v0,
                        free_ceiling=fv[k] - v0,
                        reviewer_ceiling=rv[k] - v0,
                        random_exact_gain=vals.mean() - v0,
                        fixed_gain=vfixed - v0,
                        intake_gain=vals[idx] - v0,
                        state_gain=vs - v0,
                        full_planner_gain=full - v0,
                        timing_gap=rv[k] - vfixed,
                        state_minus_fixed=vs - vfixed,
                        state_minus_random=vs - vals.mean(),
                    )
                    for col in list(row)[3:]:
                        row[col] = float(row[col]) * 1000
                    assert row["timing_gap"] >= -TOL
                    if panel == "original32" and h != 2:
                        ref = old[rid, h, k]
                        for col in (
                            "base_regret",
                            "free_ceiling",
                            "reviewer_ceiling",
                            "random_exact_gain",
                            "fixed_gain",
                            "intake_gain",
                            "state_gain",
                            "full_planner_gain",
                        ):
                            err = abs(row[col] - float(ref[col]))
                            maxerr = max(maxerr, err)
                            if err > 1e-7:
                                raise ValueError(
                                    f"Historical numerical replay differs: {rid} H{h} K{k} {col} {err}"
                                )
                        if list(cv) != [int(v) for v in ref["state_call_visits"].split()]:
                            raise ValueError(f"Historical call trace differs: {rid} H{h} K{k}")
                    if h == 1 and k == 2:
                        assert fixed == (0, 1)
                        best = vals.max()
                        opt = np.abs(best - vals) <= 1e-12
                        pairs.extend(
                            dict(
                                case=rid,
                                first=i + 1,
                                second=j + 1,
                                gain=(v - v0) * 1000,
                                tied_best=int(tied),
                            )
                            for (i, j), v, tied in zip(cals, vals, opt)
                        )
                        row.update(
                            n_tied=int(opt.sum()),
                            skip_first_loss_1e3=(
                                best - max(v for (i, j), v in zip(cals, vals) if i > 0)
                            )
                            * 1000,
                            delay_second_loss_1e3=(
                                best - max(v for (i, j), v in zip(cals, vals) if i == 0 and j > 1)
                            )
                            * 1000,
                            best_pair_gap_1e3=(rv[k] - best) * 1000,
                        )
                    rows.append(row)
        if panel == "original32":
            dump(
                out / "original_replay.json",
                dict(
                    patients=32,
                    matched_cells=288,
                    matched_values=2304,
                    state_call_sequences=288,
                    max_absolute_error_scaled=maxerr,
                ),
            )
        primary = [r for r in rows if r["depth"] == 1 and r["calls"] == 2]
        selected = []
        ex = max(primary, key=lambda r: (r["timing_gap"], -int(r["case"][4:])))
        if ex["timing_gap"] > TOL:
            selected.append(ex["case"])
        hits = sorted(
            r["case"] for r in primary if r["reviewer_ceiling"] > TOL and r["timing_gap"] <= TOL
        )
        if hits:
            selected.append(hits[0])
        for cid in selected:
            key = next(k for k in keys if ids[k] == cid)
            c, t = prep(data, key, [1])
            best = next(r for r in pairs if r["case"] == cid and r["tied_best"])
            track(
                c,
                t[1],
                t[8]["policy"],
                [
                    ("base", ()),
                    ("fixed", (0, 1)),
                    ("best_pair", (best["first"] - 1, best["second"] - 1)),
                ],
                cid,
                traces,
            )
        write_csv(out / f"{panel}_cells.csv", rows)
        write_csv(out / f"{panel}_pairs.csv.gz", pairs)
        if traces:
            write_csv(out / f"{panel}_traces.csv", traces)
        print("completed", panel, flush=True)


def verify_frozen(settings):
    old = read(BASELINE / "frozen_settings.json")
    for name, value in old["configs"].items():
        if settings["configs"][name] != value:
            raise ValueError(f"Historical settings modified: {name}")


def gpu_plan(run):
    from icaps27.cpu_study import base_path_records

    d = pop.load_restricted(run / "private/population.json")
    settings = read(run / "summary/frozen_settings.json")
    verify_frozen(settings)
    f = Frozen(settings, 1, 2)
    common = []
    seeds = {}
    for key in d["test_keys"]:
        rid = d["run_ids"][key]
        c, t = prep(d, key, [1])
        ht = t[1]
        seeds[rid] = env_seed(key)
        left = 2
        state_visits = []
        for record in base_path_records(c, ht, seeds[rid]):
            i, b = record.visit, record.remaining_budget_units
            take = left and (
                (c.n - i == left)
                or (
                    ht["nlegal"][i, b] > 1
                    and float(
                        f.model.score(tm.vec(tm.features(c, ht, i, b, left), f.names)[None, :])[0]
                    )
                    > f.threshold
                )
            )
            if take:
                left -= 1
                state_visits.append(i)
            if take or i in (0, 1):
                common.append(
                    dict(
                        case=rid,
                        visit=i,
                        budget=b,
                        base_index=int(ht["policy"][i, b]),
                        fixed=i in (0, 1),
                        state=bool(take),
                    )
                )
        assert len(state_visits) == 2
    plan = dict(
        base_depth=1,
        calls=2,
        arms=["json_fixed", "json_state"],
        static_views=["json"],
        common_states=common,
        advice=[],
        closed_loop=dict(env_seeds=seeds, fixed_calendar=[0, 1]),
    )
    dump(run / "private/gpu_plan.json", plan)
    selection = [
        (r["case"], r["visit"], r["budget"], r["base_index"], r["fixed"], r["state"])
        for r in common
    ]
    dump(
        run / "summary/gpu_freeze.json",
        dict(
            ordered_test_digest=pop.digest(d["test_keys"]),
            settings_sha256=sha(run / "summary/frozen_settings.json"),
            formal_cases=len(seeds),
            static_states=len(common),
            selection_digest=pop.digest(selection),
            static_requests_per_model=2 * len(common),
            closed_calls_per_model=len(seeds) * 4,
            closed_steps_per_model=len(seeds) * 32,
        ),
    )
    print("GPU selection frozen", len(common), flush=True)


if __name__ == "__main__":
    main()
