"""CPU stages of the ICAPS 2027 budgeted replanning study (see ICAPS27_GPU_HANDOFF.md).

  python -m icaps27.cpu_study freeze  --run RUN
  python -m icaps27.cpu_study develop --run RUN      # dev ceilings + timing fit -> frozen_settings.json
  python -m icaps27.cpu_study test    --run RUN      # held-out CPU evaluation + frozen GPU request plan

RUN is outputs/runs/<run-id>; restricted per-patient files go to RUN/private, shareable aggregates and
run-scoped per-case rows to RUN/summary. A stage refuses to overwrite its own outputs.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import time
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from followup24.permissions import typed_seed
from icaps27 import population as pop
from icaps27 import timing as tm
from icaps27.planner import NEG, Case, brute_force

DEPTHS = (1, 3, 5)
QUOTAS = (1, 2, 4)
REVIEWER_DEPTH = 8
PRIMARY = (3, 2)
RANDOM_DRAWS = 8
ZERO_TOL = 1e-12  # reps/s per episode, numerical tolerance for "no opportunity"
SCALE = tm.SCALE


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=1, sort_keys=True, allow_nan=False, default=float))
    tmp.replace(path)


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = list(rows[0])
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def once(path):
    if Path(path).exists():
        raise SystemExit(f"refusing to overwrite {path}")


# ---------------------------------------------------------------- case preparation

def prepare(data, keys):
    """Case objects, planner tables (H=1,3,5,8,16) and base returns. Pure functions of frozen inputs."""
    cases, tabs = {}, {}
    for key in keys:
        e = data["episode_objects"][key]
        c = Case(e, data["priors"][f"task/{e.task_code}"])
        t = c.planners({1, 3, 5, 8, c.n})
        if not c.check_full(t[c.n]):
            raise ValueError("full-depth planner differs from full DP")
        cases[key], tabs[key] = c, t
    return cases, tabs


def base_return(case, tab):
    return case.rollout(case.follow(tab["policy"]))


# ---------------------------------------------------------------- stage: freeze

def stage_freeze(run):
    once(run / "private/population.json")
    restricted, public = pop.freeze()
    public["created_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    dump(run / "private/population.json", restricted)
    public["population_file_sha256"] = sha(run / "private/population.json")
    dump(run / "summary/split_manifest.json", public)
    print(json.dumps(public["exclusion_ledger"], indent=1))


# ---------------------------------------------------------------- stage: develop

def stage_develop(run):
    once(run / "summary/frozen_settings.json")
    data = pop.load_restricted(run / "private/population.json")
    keys = data["dev_keys"]
    rid = data["run_ids"]
    t0 = time.time()
    cases, tabs = prepare(data, keys)
    patients = {k: data["episode_objects"][k].patient_cluster for k in keys}
    folds_by_patient = tm.fold_map(sorted(set(patients.values())), pop.h)
    folds = {k: folds_by_patient[patients[k]] for k in keys}
    id_order = {k: rid[k] for k in keys}
    gap_mean = float(np.mean([g for k in keys for g in cases[k].e.gaps[1:]]))
    reviewer = {k: tabs[k][REVIEWER_DEPTH]["policy"] for k in keys}
    settings = {"reviewer_depth": REVIEWER_DEPTH, "depths": DEPTHS, "quotas": QUOTAS, "gap_mean_dev": gap_mean,
                "fold_map": {rid[k]: folds[k] for k in keys}, "configs": {}, "ablations": {},
                "tie_rules": {"calendar": "highest mean dev gain, lexicographically first calendar on ties",
                              "state_rule": "highest CV mean gain; ties -> larger penalty, then higher percentile",
                              "planner": "first maximum = smaller dose", "ceiling": "save the call on exact ties, then smaller dose",
                              "intake": "5 nearest distinct dev patients by (task mismatch + |budget diff|/sd + mask disagreement); ties by run-scoped id"},
                "forced_call_convention": "k=0 -> base; visits_left==calls_left -> call (quota completion); one legal dose -> save; else call iff score > threshold",
                "percentile_definition": "numpy linear percentile of the fitted scores of all eligible fit-fold states (unweighted)"}
    cv_rows, cal_rows = [], []
    sigs = {k: tm.intake_signature(cases[k]) for k in keys}
    for H in DEPTHS:
        base_ret = {k: base_return(cases[k], tabs[k][H]) for k in keys}
        Fs = {k: cases[k].ceilings(tabs[k][H]["policy"], max(QUOTAS))[0] for k in keys}
        htabs = {k: tabs[k][H] for k in keys}
        for K in QUOTAS:
            cal_ret = {}
            cals = None
            for k in keys:
                cals, cal_ret[k] = tm.calendar_returns(cases[k], tabs[k][H], reviewer[k], K)
            best = tm.best_calendar(cal_ret, keys, base_ret)
            # fold validation of the fixed and intake calendars
            for f in range(tm.FOLDS):
                fit = [k for k in keys if folds[k] != f]
                val = [k for k in keys if folds[k] == f]
                bf = tm.best_calendar(cal_ret, fit, base_ret)
                for k in val:
                    ic, _, _ = tm.intake_calendar(sigs[k], fit, sigs, cal_ret, base_ret, id_order)
                    cal_rows.append({"depth": H, "calls": K, "fold": f, "case": rid[k],
                                     "fixed_cv_gain": (cal_ret[k][bf] - base_ret[k]) * SCALE,
                                     "intake_cv_gain": (cal_ret[k][ic] - base_ret[k]) * SCALE,
                                     "random_exact_gain": (cal_ret[k].mean() - base_ret[k]) * SCALE})
            model, thr, chosen, cv, n_states = tm.select_state_rule(cases, htabs, reviewer, Fs, K, keys, folds,
                                                                     tm.FEATURES, base_ret)
            for r in cv:
                cv_rows.append({"depth": H, "calls": K, "variant": "full", **r})
            settings["configs"][f"H{H}_K{K}"] = {
                "fixed_calendar": [int(v) for v in cals[best]],
                "fixed_calendar_dev_gain": float(np.mean([(cal_ret[k][best] - base_ret[k]) * SCALE for k in keys])),
                "state_rule": {**model.export(), "threshold": thr, "selected": chosen, "fit_states": n_states},
            }
            if (H, K) == PRIMARY:
                for variant in ("visit_only", "omit_margin", "mask_last_gap", "optional_calls"):
                    names = tm.VARIANTS[variant]
                    gm = gap_mean if variant == "mask_last_gap" else None
                    m2, t2, c2, cv2, n2 = tm.select_state_rule(cases, htabs, reviewer, Fs, K, keys, folds, names,
                                                               base_ret, gm, variant == "optional_calls")
                    for r in cv2:
                        cv_rows.append({"depth": H, "calls": K, "variant": variant, **r})
                    settings["ablations"][variant] = {**m2.export(), "threshold": t2, "selected": c2, "fit_states": n2,
                                                      "gap_substitute": gm, "optional_calls": variant == "optional_calls"}
            print(f"H={H} K={K} calendar={cals[best]} state={chosen} {time.time() - t0:.0f}s", flush=True)
    # Dev-only rule for the controlled-advice value margin (declared before any test score or reply).
    gaps = []
    for k in keys:
        c, tab = cases[k], tabs[k][3]
        b = c.B
        for t in range(c.n):
            q = np.sort(c.qstar(t, b)[np.isfinite(c.qstar(t, b))])
            if len(q) > 1 and q[-1] - q[-2] > ZERO_TOL:
                gaps.append(q[-1] - q[-2])
            b -= c.units[int(tab["policy"][t, b])]
    settings["advice_margin_reps_per_s"] = float(np.median(gaps))
    settings["advice_margin_rule"] = "median positive top-two true action gap over dev P3 base-path states"
    settings["random_draws_per_patient"] = RANDOM_DRAWS
    settings["dev_cases"] = len(keys)
    settings["created_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    write_csv(run / "summary/timing_cv.csv", cv_rows)
    write_csv(run / "summary/calendar_cv.csv", cal_rows)
    dump(run / "summary/frozen_settings.json", settings)
    dump(run / "summary/frozen_settings.sha256.json", {"sha256": sha(run / "summary/frozen_settings.json")})
    print("DEVELOP_DONE", round(time.time() - t0), "s", sha(run / "summary/frozen_settings.json"))


# ---------------------------------------------------------------- stage: test

class Frozen:
    def __init__(self, settings, H, K, variant="full"):
        if variant == "full":
            s = settings["configs"][f"H{H}_K{K}"]["state_rule"]
        else:
            s = settings["ablations"][variant]
        self.names = tuple(s["features"])
        m = tm.Ridge(self.names, s["penalty"])
        m.mu, m.sd, m.coef, m.intercept = (np.array(s["feature_mean"]), np.array(s["feature_scale"]),
                                           np.array(s["coef_standardized"]), s["intercept"])
        self.model, self.threshold = m, s["threshold"]
        self.gap = s.get("gap_substitute") if variant != "full" else None
        self.optional = variant == "optional_calls"


def random_draws(rid, K, n=16):
    """Frozen calendar draws shared across reviewers: typed-seed sample of K distinct visits per draw."""
    out = []
    for r in range(RANDOM_DRAWS):
        rng = np.random.default_rng(typed_seed("icaps27", "random_calendar", rid, K, r))
        out.append(sorted(int(v) for v in rng.choice(n, size=K, replace=False)))
    return out


def stage_test(run):
    once(run / "summary/test_cases.csv")
    settings = json.loads((run / "summary/frozen_settings.json").read_text())
    if sha(run / "summary/frozen_settings.json") != json.loads((run / "summary/frozen_settings.sha256.json").read_text())["sha256"]:
        raise SystemExit("frozen settings changed")
    data = pop.load_restricted(run / "private/population.json")
    keys, rid = data["test_keys"], data["run_ids"]
    dev_keys = data["dev_keys"]
    t0 = time.time()
    cases, tabs = prepare(data, keys)
    dev_cases, dev_tabs = prepare(data, dev_keys)
    dev_sigs = {k: tm.intake_signature(dev_cases[k]) for k in dev_keys}
    id_order = {k: rid[k] for k in dev_keys}
    rows, ceil_rows, trace_rows, checks = [], [], [], Counter()
    dev_cache = {}
    witness_visits = defaultdict(list)
    budget_after3, forced_share = defaultdict(list), defaultdict(list)
    for key in keys:
        c, tab = cases[key], tabs[key]
        P8 = tab[REVIEWER_DEPTH]["policy"]
        oracle = float(c.vstar[0, c.B])
        full_ret = base_return(c, tab[c.n])
        p8_ret = base_return(c, tab[REVIEWER_DEPTH])
        for H in DEPTHS:
            th = tab[H]
            base = base_return(c, th)
            F, act, spent = c.ceilings(th["policy"], c.n)
            Fr, actr, spentr = c.ceilings(th["policy"], max(QUOTAS), P8)
            free = F[0, :, c.B] - base
            restricted = Fr[0, :, c.B] - base
            # endpoint and consistency checks
            checks["C0_equals_base"] += abs(free[0]) < 1e-11
            checks["C16_equals_oracle"] += abs(F[0, c.n, c.B] - oracle) < 1e-11
            checks["monotone_free"] += bool(np.all(np.diff(free) >= -1e-11))
            checks["monotone_reviewer"] += bool(np.all(np.diff(restricted) >= -1e-11))
            checks["reviewer_le_free"] += bool(np.all(restricted <= free[: len(restricted)] + 1e-11))
            for K in (1, 2, 4, c.n):
                acts, calls = c.witness(F, act, spent, K)
                ok = abs(c.rollout(acts) - F[0, K, c.B]) < 1e-11 and len(calls) <= K
                checks["witness_replay"] += ok
                if K == 2:
                    witness_visits[H].extend(calls)
            for K in QUOTAS:
                acts, calls = c.witness(Fr, actr, spentr, K)
                checks["reviewer_witness_replay"] += abs(c.rollout(acts) - Fr[0, K, c.B]) < 1e-11
            # exhaustive timing check of the reviewer ceiling at K=2
            best2 = max([base] + [c.scheduled(th["policy"], P8, set(p))[0] for p in combinations(range(c.n), 2)]
                        + [c.scheduled(th["policy"], P8, {t})[0] for t in range(c.n)])
            checks["exhaustive_reviewer_K2"] += abs(best2 - Fr[0, 2, c.B]) < 1e-11
            # base path diagnostics
            b = c.B
            forced = []
            for t in range(c.n):
                if t == 3:
                    budget_after3[H].append(b / c.B)
                if t >= 3:
                    forced.append(th["nlegal"][t, b] == 1)
                b -= c.units[int(th["policy"][t, b])]
            forced_share[H].append(float(np.mean(forced)))
            ceil_rows.append({"case": rid[key], "depth": H, "base_regret": (oracle - base) * SCALE,
                              **{f"free_C{K}": free[K] * SCALE for K in (0, 1, 2, 4, c.n)},
                              **{f"reviewer_C{K}": restricted[K] * SCALE for K in (0,) + QUOTAS},
                              "budget_frac_after_visit3": budget_after3[H][-1], "forced_share_visits4to16": forced_share[H][-1]})
            # timing policies with the deeper reviewer
            for K in QUOTAS:
                conf = settings["configs"][f"H{H}_K{K}"]
                cals = list(combinations(range(c.n), K))
                cal_ret = np.array([c.scheduled(th["policy"], P8, set(x))[0] for x in cals])
                fixed = tuple(conf["fixed_calendar"])
                fixed_ret = c.scheduled(th["policy"], P8, set(fixed))[0]
                # intake: dev returns for this H/K
                if (H, K) not in dev_cache:
                    dev_cache[(H, K)] = (
                        {k: np.array([dev_cases[k].scheduled(dev_tabs[k][H]["policy"], dev_tabs[k][REVIEWER_DEPTH]["policy"], set(x))[0]
                                      for x in cals]) for k in dev_keys},
                        {k: base_return(dev_cases[k], dev_tabs[k][H]) for k in dev_keys})
                dev_ret, dev_base = dev_cache[(H, K)]
                ic, neighbors, scale = tm.intake_calendar(tm.intake_signature(c), dev_keys, dev_sigs, dev_ret, dev_base, id_order)
                intake = cals[ic]
                intake_ret = cal_ret[ic]
                fz = Frozen(settings, H, K)
                state_ret, state_calls, state_forced = tm.run_state_rule(c, th, P8, K, fz.model, fz.threshold, fz.names)
                draws = random_draws(rid[key], K)
                draw_ret = [c.scheduled(th["policy"], P8, set(d))[0] for d in draws]
                row = {"case": rid[key], "task_code": c.e.task_code, "depth": H, "calls": K,
                       "base_regret": (oracle - base) * SCALE, "free_ceiling": free[K] * SCALE,
                       "reviewer_ceiling": restricted[K] * SCALE,
                       "random_exact_gain": (cal_ret.mean() - base) * SCALE,
                       "random_draws_gain": (np.mean(draw_ret) - base) * SCALE,
                       "fixed_gain": (fixed_ret - base) * SCALE, "intake_gain": (intake_ret - base) * SCALE,
                       "state_gain": (state_ret - base) * SCALE, "state_calls": len(state_calls),
                       "state_forced_calls": state_forced, "state_call_visits": " ".join(map(str, state_calls)),
                       "intake_calendar": " ".join(map(str, intake)), "fixed_calendar": " ".join(map(str, fixed)),
                       "best_calendar_gain": (cal_ret.max() - base) * SCALE,
                       "always_reviewer_gain": (p8_ret - base) * SCALE, "full_planner_gain": (full_ret - base) * SCALE}
                if (H, K) == PRIMARY:
                    for variant in ("visit_only", "omit_margin", "mask_last_gap", "optional_calls"):
                        fv = Frozen(settings, H, K, variant)
                        r_, calls_, forced_ = tm.run_state_rule(c, th, P8, K, fv.model, fv.threshold, fv.names, fv.gap, fv.optional)
                        row[f"{variant}_gain"] = (r_ - base) * SCALE
                        row[f"{variant}_calls"] = len(calls_)
                        row[f"{variant}_forced_calls"] = forced_
                    # per-visit trace for the primary classical policies (no gap values: restricted)
                    for policy, visits in (("base", ()), ("fixed", fixed), ("intake", intake), ("state", tuple(state_calls))):
                        b = c.B
                        k = K
                        cum = 0.0
                        bb = c.B
                        for t in range(c.n):
                            j0 = int(th["policy"][t, b])
                            call = t in visits
                            j = int(P8[t, b]) if call else j0
                            jb = int(th["policy"][t, bb])
                            cum += (c.truth[t, j] - c.truth[t, jb])
                            feat = tm.features(c, th, t, b, k)
                            trace_rows.append({"case": rid[key], "policy": policy, "visit": t, "budget_before": b,
                                               "calls_left": k, "base_units": c.units[j0], "margin_1e3": feat["margin"],
                                               "feasible_count": feat["feasible_count"],
                                               "gate_score": float(fz.model.score(tm.vec(feat, fz.names)[None, :])[0]) if policy == "state" else "",
                                               "call": int(call), "reviewer_units": c.units[int(P8[t, b])] if call else "",
                                               "executed_units": c.units[j], "source": "reviewer" if call else "base",
                                               "cum_gain_vs_base_1e3": cum * SCALE})
                            if call:
                                k -= 1
                            b -= c.units[j]
                            bb -= c.units[jb]
                rows.append(row)
        print(f"{rid[key]} done {time.time() - t0:.0f}s", flush=True)
    # tiny brute-force validation (first test case truncated to 6 visits under its own tables)
    checks.update(tiny_bruteforce(cases[keys[0]]))
    write_csv(run / "summary/test_cases.csv", rows)
    write_csv(run / "summary/test_ceilings.csv", ceil_rows)
    write_csv(run / "summary/classical_trace_H3_K2.csv.gz", trace_rows)
    conc = {}
    for H in DEPTHS:
        c2 = np.array([r["free_C2"] for r in ceil_rows if r["depth"] == H])
        conc[f"H{H}"] = {"quantiles_free_C2": {str(q): float(np.quantile(c2, q)) for q in (0, .1, .25, .5, .75, .9, 1)},
                         "zero_share_free_C2": float(np.mean(c2 <= ZERO_TOL * SCALE)),
                         "top8_share_of_total_free_C2": float(np.sort(c2)[-8:].sum() / c2.sum()) if c2.sum() > 0 else None,
                         "oracle_change_visits_K2": dict(Counter(int(v) for v in witness_visits[H])),
                         "oracle_change_quartile_shares_K2": quartiles(witness_visits[H]),
                         "budget_frac_after_visit3_mean": float(np.mean(budget_after3[H])),
                         "forced_share_visits4to16_mean": float(np.mean(forced_share[H]))}
    n = len(keys)
    expected = {"C0_equals_base": 3 * n, "C16_equals_oracle": 3 * n, "monotone_free": 3 * n, "monotone_reviewer": 3 * n,
                "reviewer_le_free": 3 * n, "witness_replay": 12 * n, "reviewer_witness_replay": 9 * n,
                "exhaustive_reviewer_K2": 3 * n}
    failed = {k: (checks[k], v) for k, v in expected.items() if checks[k] != v}
    dump(run / "summary/cpu_checks.json", {"passed": dict(checks), "expected": expected, "failed": failed,
                                           "zero_tolerance_reps_per_s": ZERO_TOL})
    dump(run / "summary/opportunity_concentration.json", conc)
    if failed:
        raise SystemExit(f"CPU checks failed: {failed}")
    print("TEST_CPU_DONE", round(time.time() - t0), "s")


def stage_plan(run):
    once(run / "private/gpu_plan.json")
    settings = json.loads((run / "summary/frozen_settings.json").read_text())
    data = pop.load_restricted(run / "private/population.json")
    cases, tabs = prepare(data, data["test_keys"])
    build_gpu_plan(run, data, settings, cases, tabs)
    print("GPU_PLAN_DONE")


def quartiles(visits):
    if not visits:
        return None
    v = np.array(visits)
    return [float(np.mean((v >= a) & (v < a + 4))) for a in (0, 4, 8, 12)]


def tiny_bruteforce(case):
    """Independent enumeration on a truncated 6-visit copy of a real case (truth and forecast re-tabled)."""
    from dataclasses import replace

    from rehab_benchmark.environment import Episode

    e = case.e
    n = 6
    budget = min(e.budget_units * n // len(e.gaps), e.action_units[-1] * n)
    budget = max(budget, e.action_units[0] * n)
    small = replace(e, gaps=e.gaps[:n], budget_units=int(budget))
    c = Case(small, forecast=case.forecast[:n] * len(e.gaps) / n)
    out = Counter()
    tabs = c.planners({1, 2, 3, n})
    for H in (1, 2, 3):
        base = tabs[H]["policy"]
        F, _, _ = c.ceilings(base, n)
        bf = brute_force(c, base, n)
        out["bruteforce_matches_dp"] += all(abs(F[0, k, c.B] - bf[k]) < 1e-12 for k in range(n + 1))
        out["bruteforce_cases"] += 1
    out["bruteforce_full_dp"] += c.check_full(tabs[n])
    return out


# ---------------------------------------------------------------- frozen GPU plan (common states, advice, closed loop)

def env_seed(key):
    return typed_seed("icaps27", "env", key)


def base_path_records(case, tab, seed):
    from rehab_benchmark.environment import DoseEnvironment

    env = DoseEnvironment(case.e, seed, "strict")
    records = []
    while not env.terminated:
        r = env.observe()
        records.append(r)
        j = int(tab["policy"][r.visit, r.remaining_budget_units])
        env.step({"normalized_dose": case.units[j] * case.e.dose_unit})
    return records


def scenario_q(case, context, t, b, seed, draws=8):
    """Q_s(a) at (t, b) for each scenario in the declared uncertainty set (prior candidates x future gap draws)."""
    from rehab_benchmark.model import dose_power

    e = case.e
    rng = np.random.default_rng(seed)
    gv, gp = np.array(context["gap_values"]), np.array(context["gap_probabilities"])
    gp = gp / gp.sum()
    doses = np.array([u * e.dose_unit for u in case.units])
    out = []
    for _ in range(draws):
        future = rng.choice(gv, size=case.n - t - 1, p=gp)
        gaps = np.concatenate([np.asarray(e.gaps[: t + 1]), future])
        times = np.cumsum(gaps)
        for cand in context["candidates"]:
            w = np.array([cand["kappa"] * np.exp(-(times[s + 1:] - times[s]) / cand["tau"]).sum() for s in range(case.n)])
            vals = (cand["D"] * dose_power_vec(doses, 0.3)[None, :] + w[:, None] * dose_power_vec(doses, 0.5)[None, :]) / case.n
            V = np.full(case.B + 1, NEG)
            V[:] = 0.0
            for s in reversed(range(t + 1, case.n)):
                nxt = np.full(case.B + 1, NEG)
                for j, u in enumerate(case.units):
                    bb = case.budgets[case.legal[s, j]]
                    nxt[bb] = np.maximum(nxt[bb], vals[s, j] + V[bb - u])
                V = nxt
            q = np.full(case.J, NEG)
            for j, u in enumerate(case.units):
                if case.legal[t, j, b]:
                    q[j] = vals[t, j] + V[b - u]
            out.append(q)
    return np.array(out)


def finite(q):
    return [float(x) if np.isfinite(x) else None for x in q]


def dose_power_vec(d, g):
    d = np.asarray(d, float)
    return np.where(d > 0, np.power(np.maximum(d, 1e-300), g), 0.0)


def build_gpu_plan(run, data, settings, cases, tabs):
    """Frozen inputs for every GPU request: common states, controlled advice and closed-loop arms."""
    keys, rid = data["test_keys"], data["run_ids"]
    H, K = PRIMARY
    fz = Frozen(settings, H, K)
    margin = settings["advice_margin_reps_per_s"]
    common, advice, excluded = [], [], Counter()
    for key in keys:
        c, tab = cases[key], tabs[key]
        th, P8 = tab[H], tab[REVIEWER_DEPTH]["policy"]
        ctx = data["priors"][f"task/{c.e.task_code}"]
        seed = env_seed(key)
        records = base_path_records(c, th, seed)
        k = K
        for r in records:
            t, b = r.visit, r.remaining_budget_units
            j0 = int(th["policy"][t, b])
            q = c.qstar(t, b)
            # common-state selection: frozen trigger along the base path; a call is reserved at each selection
            call, forced = False, False
            if k > 0:
                if c.n - t == k:
                    call = forced = True
                elif th["nlegal"][t, b] > 1:
                    call = float(fz.model.score(tm.vec(tm.features(c, th, t, b, k), fz.names)[None, :])[0]) > fz.threshold
            if call:
                common.append({"case": rid[key], "key": key, "visit": t, "budget": b, "calls_left": k, "forced": forced,
                               "base_index": j0, "reviewer_index": int(P8[t, b]), "q": finite(q), "seed": seed})
                k -= 1
            # controlled advice: every base-path history with >= 3 legal doses is a candidate
            legal = [j for j in range(c.J) if c.legal[t, j, b]]
            if len(legal) < 3:
                excluded["fewer_than_3_legal"] += 1
                continue
            qs = scenario_q(c, ctx, t, b, typed_seed("icaps27", "advice_support", rid[key], t))
            best = max(q[j] for j in legal)
            optimal = [j for j in legal if best - q[j] <= ZERO_TOL]
            visible, hindsight = [], []
            for j in legal:
                loss = best - q[j]
                if loss < margin:
                    continue
                dominated = any(np.all(qs[:, a] - qs[:, j] >= margin) for a in legal if a != j)
                (visible if dominated else hindsight).append((loss, j))
            if not (optimal and visible and hindsight):
                excluded["missing_" + "_".join(n for n, v in (("optimal", optimal), ("visible", visible), ("hindsight", hindsight)) if not v)] += 1
                continue
            v = min(visible)[1]
            hs = min(hindsight)[1]
            advice.append({"case": rid[key], "key": key, "visit": t, "budget": b, "q": finite(q), "seed": seed,
                           "optimal_index": optimal[0], "visible_index": v, "hindsight_index": hs,
                           "legal": legal, "visible_loss": float(best - q[v]), "hindsight_loss": float(best - q[hs])})
    plan = {"primary": {"depth": H, "calls": K}, "reviewer_depth": REVIEWER_DEPTH, "common_states": common,
            "advice": advice, "advice_exclusions": dict(excluded), "advice_margin_reps_per_s": margin,
            "uncertainty_set": "task prior candidates (training patients) x 8 future-gap draws from the training gap law; past gaps observed",
            "closed_loop": {"cases": [rid[k] for k in keys], "random_draws": {rid[k]: random_draws(rid[k], K) for k in keys},
                            "fixed_calendar": settings["configs"][f"H{H}_K{K}"]["fixed_calendar"],
                            "env_seeds": {rid[k]: env_seed(k) for k in keys}}}
    dump(run / "private/gpu_plan.json", plan)
    dump(run / "summary/gpu_plan_summary.json", {"common_states": len(common), "common_forced": sum(s["forced"] for s in common),
                                                  "advice_histories": len(advice), "advice_exclusions": dict(excluded),
                                                  "advice_margin_reps_per_s": margin,
                                                  "gpu_plan_sha256": sha(run / "private/gpu_plan.json")})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("freeze", "develop", "test", "plan"))
    ap.add_argument("--run", type=Path, required=True)
    a = ap.parse_args()
    {"freeze": stage_freeze, "develop": stage_develop, "test": stage_test, "plan": stage_plan}[a.stage](a.run)


if __name__ == "__main__":
    main()
