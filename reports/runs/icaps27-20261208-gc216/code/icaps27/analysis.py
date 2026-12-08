"""Seal, reduce and analyse the ICAPS 2027 run (CPU). All values in 1e-3 reps/s unless stated.

  python -m icaps27.analysis seal    --run RUN    # validate GPU shards: no duplicates/conflicts/missing/mixed revisions
  python -m icaps27.analysis reduce  --run RUN    # per-step/per-episode ledgers, panels, closed loop, bootstrap
  python -m icaps27.analysis latency --run RUN    # classical CPU latency (cold and warm tables)

Patient bootstrap: one index set of 10,000 draws (seed BOOT_SEED) shared by every arm and contrast; one episode
per patient, so averaging within patient is the identity except for random calendars (8 frozen draws averaged).
"""

from __future__ import annotations

import argparse
import gzip
import json
import sqlite3
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from followup24.live_release import ALLOWED_MODELS
from icaps27 import population as pop
from icaps27.cpu_study import PRIMARY, REVIEWER_DEPTH, Frozen, dump, prepare, sha, write_csv
from icaps27.gpu_worker import ARMS, safe
from icaps27 import timing as tm

BOOT = 10_000
BOOT_SEED = 20271208
TIE = 1e-12  # reps/s, ties in Q* comparisons
SCALE = tm.SCALE
MODELS = tuple(ALLOWED_MODELS)
SHORT = {"Qwen/Qwen3-8B": "qwen", "meta-llama/Llama-3.1-8B-Instruct": "llama"}


def boot_index(n):
    return np.random.default_rng(BOOT_SEED).integers(0, n, size=(BOOT, n))


def summarize(values, idx):
    v = np.asarray(values, float)
    b = v[idx].mean(axis=1)
    return {"mean": float(v.mean()), "ci_lo": float(np.percentile(b, 2.5)), "ci_hi": float(np.percentile(b, 97.5)), "n": int(len(v))}


def ratio(num, den, idx, tol=1e-9):
    num, den = np.asarray(num, float), np.asarray(den, float)
    if abs(den.mean()) <= tol:
        return {"ratio": None, "status": "undefined_denominator_near_zero", "tolerance_1e3": tol}
    b = num[idx].mean(1) / np.where(np.abs(den[idx].mean(1)) > tol, den[idx].mean(1), np.nan)
    return {"ratio": float(num.mean() / den.mean()), "ci_lo": float(np.nanpercentile(b, 2.5)),
            "ci_hi": float(np.nanpercentile(b, 97.5)), "undefined_draws": int(np.isnan(b).sum())}


# ------------------------------------------------------------------ seal

def journal_rows(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    meta = json.loads(db.execute("SELECT body FROM metadata WHERE id=1").fetchone()[0])
    rows = [{"id": r[0], "state": r[1], "request": json.loads(r[2]), "reply": json.loads(r[3]) if r[3] else None}
            for r in db.execute("SELECT id, state, request, reply FROM calls ORDER BY seq")]
    db.close()
    return meta, rows


def seal(run):
    run = Path(run)
    report, problems = {}, []
    for model in MODELS:
        shards = sorted((run / "gpu" / safe(model)).glob("shard*"))
        seen, revisions, all_cases = {}, set(), []
        steps = {}
        for sh in shards:
            ident = json.loads((sh / "identity.json").read_text())
            revisions.add((ident["revision"], ident["backend"].get("manifest_sha256")))
            all_cases += ident["cases"]
            if not (sh / "done.json").exists():
                problems.append(f"{model} {sh.name} incomplete")
            meta, rows = journal_rows(sh / "journal.sqlite")
            for r in rows:
                if r["state"] != "response_saved":
                    problems.append(f"{model} uncertain dispatch {r['id']}")
                if r["id"] in seen and seen[r["id"]] != r["request"]:
                    problems.append(f"{model} conflicting request {r['id']}")
                seen[r["id"]] = r["request"]
            for line in (sh / "steps.jsonl").read_text().splitlines():
                row = json.loads(line)
                if row["id"] in steps:
                    problems.append(f"{model} duplicate step {row['id']}")
                steps[row["id"]] = row
        if len(revisions) != 1:
            problems.append(f"{model} mixed revisions {revisions}")
        if sorted(all_cases) != sorted(set(all_cases)):
            problems.append(f"{model} case assigned to two shards")
        expected = {f"cl/{a}/{c}/{t:02d}" for a in ARMS for c in all_cases for t in range(16)}
        missing = expected - set(steps)
        if missing:
            problems.append(f"{model} missing {len(missing)} steps")
        for sid, row in steps.items():
            if row["call"] and sid not in seen:
                problems.append(f"{model} executed call without journal reply {sid}")
        report[model] = {"shards": len(shards), "cases": len(all_cases), "journal_requests": len(seen),
                         "steps": len(steps), "revision": sorted(revisions)[0] if revisions else None}
    report["problems"] = problems
    report["status"] = "sealed" if not problems else "rejected"
    dump(run / "summary/seal.json", report)
    print(json.dumps(report, indent=1))
    if problems:
        raise SystemExit("seal rejected")


# ------------------------------------------------------------------ reduce

def load_gpu(run, model):
    replies, steps, static_meta, done = {}, {}, {}, []
    for sh in sorted((run / "gpu" / safe(model)).glob("shard*")):
        _, rows = journal_rows(sh / "journal.sqlite")
        replies.update({r["id"]: r["reply"] for r in rows})
        for line in (sh / "steps.jsonl").read_text().splitlines():
            row = json.loads(line)
            steps[row["id"]] = row
        static_meta.update(json.loads((sh / "static_meta.json").read_text()))
        done.append(json.loads((sh / "done.json").read_text()))
    return replies, steps, static_meta, done


def answer_index(record_units, reply, units_list, dose_unit):
    from icaps27.reviewers import resolve  # noqa: F401  (same validator as deployment)
    from followup24 import interface as ix

    raw = reply.get("raw")
    if reply.get("error") or raw is None:
        return None
    try:
        dose = json.loads(raw)["normalized_dose"]
    except Exception:
        return None
    for j, u in enumerate(units_list):
        if abs(u * dose_unit - dose) <= 1e-12:
            return j
    return None


def reduce(run):
    run = Path(run)
    data = pop.load_restricted(run / "private/population.json")
    settings = json.loads((run / "summary/frozen_settings.json").read_text())
    plan = json.loads((run / "private/gpu_plan.json").read_text())
    keys, rid = data["test_keys"], data["run_ids"]
    cases, tabs = prepare(data, keys)
    by_id = {rid[k]: k for k in keys}
    ids = [rid[k] for k in keys]
    idx = boot_index(len(ids))
    out = {}
    H, K = PRIMARY
    # -------- classical tables from the CPU stage
    import csv

    test_rows = list(csv.DictReader(open(run / "summary/test_cases.csv")))
    grid = []
    for depth in (1, 3, 5):
        for calls in (1, 2, 4):
            rows = sorted([r for r in test_rows if int(r["depth"]) == depth and int(r["calls"]) == calls], key=lambda r: r["case"])
            assert [r["case"] for r in rows] == ids
            cell = {"depth": depth, "calls": calls}
            for col in ("random_exact_gain", "random_draws_gain", "fixed_gain", "intake_gain", "state_gain", "reviewer_ceiling",
                        "free_ceiling", "base_regret", "best_calendar_gain", "always_reviewer_gain", "full_planner_gain"):
                cell[col] = summarize([float(r[col]) for r in rows], idx)
            vals = {c: np.array([float(r[c]) for r in rows]) for c in ("state_gain", "fixed_gain", "intake_gain", "random_exact_gain", "free_ceiling", "reviewer_ceiling")}
            cell["state_minus_fixed"] = summarize(vals["state_gain"] - vals["fixed_gain"], idx)
            cell["state_minus_intake"] = summarize(vals["state_gain"] - vals["intake_gain"], idx)
            cell["state_minus_random"] = summarize(vals["state_gain"] - vals["random_exact_gain"], idx)
            cell["state_recovered_of_free"] = ratio(vals["state_gain"], vals["free_ceiling"], idx)
            cell["state_recovered_of_reviewer"] = ratio(vals["state_gain"], vals["reviewer_ceiling"], idx)
            cell["zero_opportunity_share_free"] = float(np.mean(vals["free_ceiling"] <= 1e-9))
            cell["state_calls_mean"] = float(np.mean([int(r["state_calls"]) for r in rows]))
            cell["state_forced_share"] = float(sum(int(r["state_forced_calls"]) for r in rows) / max(1, sum(int(r["state_calls"]) for r in rows)))
            grid.append(cell)
    out["depth_quota"] = grid
    prim = sorted([r for r in test_rows if (int(r["depth"]), int(r["calls"])) == PRIMARY], key=lambda r: r["case"])
    abl = {}
    for v in ("visit_only", "omit_margin", "mask_last_gap", "optional_calls"):
        calls = [int(r[f"{v}_calls"]) for r in prim]
        abl[v] = {"gain": summarize([float(r[f"{v}_gain"]) for r in prim], idx), "calls_mean": float(np.mean(calls)),
                  "forced_share": float(sum(int(r[f"{v}_forced_calls"]) for r in prim) / max(1, sum(calls)))}
    out["trigger_ablations_H3_K2"] = abl
    # -------- common-state and advice panels
    q_common = {(s["case"], s["visit"]): s for s in plan["common_states"]}
    q_adv = {(s["case"], s["visit"]): s for s in plan["advice"]}
    panel_rows, advice_rows = [], []
    gpu = {m: load_gpu(run, m) for m in MODELS}
    for (case_id, t), s in sorted(q_common.items()):
        c = cases[by_id[case_id]]
        q = np.array([x if x is not None else -np.inf for x in s["q"]])
        u = s["base_index"]
        cands = {("deeper_planner", "native", "replan"): s["reviewer_index"]}
        for m in MODELS:
            replies = gpu[m][0]
            for view in ("json", "english"):
                cands[(SHORT[m], view, "advised")] = answer_index(None, replies[f"a/{case_id}/{t:02d}/{view}/j{u}"], c.units, c.e.dose_unit)
                cands[(SHORT[m], view, "unaided")] = answer_index(None, replies[f"u/{case_id}/{t:02d}/{view}"], c.units, c.e.dose_unit)
        for (rev, view, query), a in cands.items():
            source = "reviewer" if a is not None else "fallback_base"
            a_exec = u if a is None else a
            d = (q[a_exec] - q[u]) * SCALE
            panel_rows.append({"case": case_id, "visit": t, "forced": s["forced"], "reviewer": rev, "view": view, "query": query,
                               "base_units": c.units[u], "answer_units": c.units[a_exec], "source": source,
                               "changed": int(a_exec != u), "d_1e3": d,
                               "better": int(d > TIE * SCALE), "worse": int(d < -TIE * SCALE)})
    out["common_state"] = common_summary(panel_rows, ids, idx)
    for (case_id, t), s in sorted(q_adv.items()):
        c = cases[by_id[case_id]]
        q = np.array([x if x is not None else -np.inf for x in s["q"]])
        best = np.nanmax(q)
        for m in MODELS:
            replies = gpu[m][0]
            for view in ("json", "english"):
                un = answer_index(None, replies[f"u/{case_id}/{t:02d}/{view}"], c.units, c.e.dose_unit)
                for kind in ("optimal", "visible", "hindsight"):
                    off = s[f"{kind}_index"]
                    given = answer_index(None, replies[f"a/{case_id}/{t:02d}/{view}/j{off}"], c.units, c.e.dose_unit)
                    for cond, a in (("given", given), ("omitted", un)):
                        a_exec = off if a is None else a
                        advice_rows.append({"case": case_id, "visit": t, "model": SHORT[m], "view": view, "advice": kind,
                                            "condition": cond, "offered_units": c.units[off], "answer_units": c.units[a_exec],
                                            "invalid": int(a is None), "kept_offer": int(a_exec == off),
                                            "optimal_answer": int(best - q[a_exec] <= TIE),
                                            "harmful": int(q[a_exec] < q[off] - TIE),
                                            "loss_vs_optimal_1e3": (best - q[a_exec]) * SCALE,
                                            "offer_loss_1e3": (best - q[off]) * SCALE})
    out["advice_panel"] = advice_summary(advice_rows)
    # -------- closed loop
    cl_rows, ep_rows = [], []
    base_ret = {}
    for case_id in ids:
        k = by_id[case_id]
        c, tab = cases[k], tabs[k]
        acts = c.follow(tab[H]["policy"])
        base_ret[case_id] = c.rollout(acts)
    for m in MODELS:
        steps = gpu[m][1]
        for arm in ARMS:
            for case_id in ids:
                c = cases[by_id[case_id]]
                rows = [steps[f"cl/{arm}/{case_id}/{t:02d}"] for t in range(16)]
                j = [c.units.index(r["executed_units"]) for r in rows]
                ret = c.rollout(j)
                src = Counter(r["source"] for r in rows)
                ep_rows.append({"model": SHORT[m], "arm": arm, "case": case_id, "gain_1e3": (ret - base_ret[case_id]) * SCALE,
                                "regret_1e3": (c.vstar[0, c.B] - ret) * SCALE, "calls": sum(r["call"] for r in rows),
                                "forced_calls": sum(r["forced"] for r in rows), "changes": src["model_change"],
                                "confirmations": src["model_confirm"], "fallbacks": src["fallback_base"],
                                "realized_mean_outcome": float(np.mean([r["outcome"] for r in rows])),
                                "input_tokens": sum(r["input_tokens"] for r in rows), "output_tokens": sum(r["output_tokens"] for r in rows)})
                for r in rows:
                    cl_rows.append({k2: r[k2] for k2 in ("arm", "case", "visit", "budget_before", "calls_left_before", "base_units", "margin_1e3",
                                                         "gate_score", "call", "forced", "parser_status", "recommended_units",
                                                         "executed_units", "source", "raw", "error")} | {"model": SHORT[m]})
    # classical reviewer on the same frozen arms (deterministic): random draws, fixed, state, always
    for case_id in ids:
        k = by_id[case_id]
        c, tab = cases[k], tabs[k]
        P8, th = tab[REVIEWER_DEPTH]["policy"], tab[H]
        fz = Frozen(settings, H, K)
        for arm in ARMS:
            if arm.startswith("english"):
                continue
            if "_random_r" in arm:
                visits = set(plan["closed_loop"]["random_draws"][case_id][int(arm.rsplit("r", 1)[1])])
            elif arm.endswith("fixed"):
                visits = set(plan["closed_loop"]["fixed_calendar"])
            elif arm.endswith("always"):
                visits = set(range(16))
            else:
                _, calls, _ = tm.run_state_rule(c, th, P8, K, fz.model, fz.threshold, fz.names)
                visits = set(calls)
            ret, acts = c.scheduled(th["policy"], P8, visits)
            ep_rows.append({"model": "deeper_planner", "arm": arm, "case": case_id, "gain_1e3": (ret - base_ret[case_id]) * SCALE,
                            "regret_1e3": (c.vstar[0, c.B] - ret) * SCALE, "calls": len(visits),
                            "changes": sum(a != b for a, b in zip(acts, c.follow(th["policy"]))), "fallbacks": 0})
    out["closed_loop"] = closed_summary(ep_rows, ids, idx)
    out["base_H3_regret"] = summarize([(cases[by_id[i]].vstar[0, cases[by_id[i]].B] - base_ret[i]) * SCALE for i in ids], idx)
    out["full_planner_gain"] = summarize([float(r["full_planner_gain"]) for r in prim], idx)
    out["free_ceiling_K2"] = summarize([float(r["free_ceiling"]) for r in prim], idx)
    out["enrichment"] = {f"H{h}": enrichment(cases, tabs, keys, settings, h) for h in (1, 3)}
    out["bootstrap"] = {"draws": BOOT, "seed": BOOT_SEED, "unit": "patient (one test episode per patient)", "patients": len(ids)}
    out["throughput"] = {SHORT[m]: gpu[m][3] for m in MODELS}
    write_csv(run / "summary/common_state_rows.csv", panel_rows)
    write_csv(run / "summary/advice_rows.csv", advice_rows)
    write_csv(run / "summary/closed_loop_episodes.csv", ep_rows)
    write_csv(run / "private/closed_loop_steps.csv.gz", cl_rows)
    dump(run / "summary/results.json", out)
    print("REDUCED", {k: v for k, v in out.items() if k in ("base_H3_regret", "free_ceiling_K2")})


def enrichment(cases, tabs, keys, settings, H, K=2):
    """Share of positive deeper-reviewer spend-now margins at trigger-selected vs unselected base-path states,
    restricted to (visit, calls-left) cells containing both, with equal cell weights for both groups."""
    fz = Frozen(settings, H, K)
    cells = defaultdict(lambda: {"sel": [], "uns": []})
    for key in keys:
        c, th, P8 = cases[key], tabs[key][H], tabs[key][REVIEWER_DEPTH]["policy"]
        Fr, _, _ = c.ceilings(th["policy"], K, P8)
        b, k = c.B, K
        for t in range(c.n):
            j0 = int(th["policy"][t, b])
            if k > 0 and c.n - t > k and th["nlegal"][t, b] > 1:
                sel = float(fz.model.score(tm.vec(tm.features(c, th, t, b, k), fz.names)[None, :])[0]) > fz.threshold
                jr = int(P8[t, b])
                spend = (c.truth[t, jr] + Fr[t + 1, k - 1, b - c.units[jr]]) if jr != j0 else -np.inf
                save = c.truth[t, j0] + Fr[t + 1, k, b - c.units[j0]]
                cells[(t, k)]["sel" if sel else "uns"].append(float(spend - save > TIE))
                if sel:
                    k -= 1
            b -= c.units[j0]
    both = [v for v in cells.values() if v["sel"] and v["uns"]]
    if not both:
        return {"cells": 0, "status": "no cell contains both selected and unselected states"}
    return {"cells": len(both), "selected_states": sum(len(v["sel"]) for v in both),
            "unselected_states": sum(len(v["uns"]) for v in both),
            "positive_share_selected": float(np.mean([np.mean(v["sel"]) for v in both])),
            "positive_share_unselected": float(np.mean([np.mean(v["uns"]) for v in both])),
            "accounting": "base-path states; a call is reserved at each selected visit (common-state convention)"}


def common_summary(rows, ids, idx):
    out = []
    keys = sorted({(r["reviewer"], r["view"], r["query"]) for r in rows})
    for key in keys:
        g = [r for r in rows if (r["reviewer"], r["view"], r["query"]) == key]
        d = np.array([r["d_1e3"] for r in g])
        out.append({"reviewer": key[0], "view": key[1], "query": key[2], "states": len(g),
                    "better": int(sum(r["better"] for r in g)), "worse": int(sum(r["worse"] for r in g)),
                    "equal": int(len(g) - sum(r["better"] + r["worse"] for r in g)), "changed": int(sum(r["changed"] for r in g)),
                    "fallbacks": int(sum(r["source"] == "fallback_base" for r in g)),
                    "recovery_1e3": float(np.maximum(d, 0).mean()), "damage_1e3": float(np.maximum(-d, 0).mean()),
                    "net_1e3": float(d.mean()), "damage_per_departure_1e3": float(np.maximum(-d, 0).sum() / max(1, sum(r["changed"] for r in g)))})
    # joint improvement cross-tab, deeper planner vs each model (JSON advised)
    joint = {}
    for m in ("qwen", "llama"):
        a = {(r["case"], r["visit"]): r["better"] for r in rows if r["reviewer"] == "deeper_planner"}
        b = {(r["case"], r["visit"]): r["better"] for r in rows if (r["reviewer"], r["view"], r["query"]) == (m, "json", "advised")}
        cnt = Counter((a[s], b[s]) for s in a)
        joint[m] = {"both": cnt[(1, 1)], "deeper_only": cnt[(1, 0)], "model_only": cnt[(0, 1)], "neither": cnt[(0, 0)], "states": len(a)}
    return {"profiles": out, "joint_improvement_json_advised": joint}


def advice_summary(rows):
    out = []
    for m in ("qwen", "llama"):
        for view in ("json", "english"):
            for kind in ("optimal", "visible", "hindsight"):
                for cond in ("given", "omitted"):
                    g = [r for r in rows if (r["model"], r["view"], r["advice"], r["condition"]) == (m, view, kind, cond)]
                    if not g:
                        continue
                    metric = "harmful" if kind == "optimal" else "optimal_answer"
                    out.append({"model": m, "view": view, "advice": kind, "condition": cond, "histories": len(g),
                                "metric": "harmful_choice" if kind == "optimal" else "full_correction",
                                "count": int(sum(r[metric] for r in g)), "percent": 100.0 * sum(r[metric] for r in g) / len(g),
                                "kept_offer": int(sum(r["kept_offer"] for r in g)), "invalid": int(sum(r["invalid"] for r in g)),
                                "mean_loss_vs_optimal_1e3": float(np.mean([r["loss_vs_optimal_1e3"] for r in g]))})
    return out


def closed_summary(rows, ids, idx):
    out = {}
    per = defaultdict(dict)
    for r in rows:
        arm = "json_random" if "_random_r" in r["arm"] else r["arm"]
        per[(r["model"], arm)].setdefault(r["case"], []).append(r)
    means = {}
    for (model, arm), d in per.items():
        g = np.array([np.mean([x["gain_1e3"] for x in d[c]]) for c in ids])
        means[(model, arm)] = g
        out[f"{model}/{arm}"] = {**summarize(g, idx), "calls_mean": float(np.mean([np.mean([x["calls"] for x in d[c]]) for c in ids])),
                                 "changes_mean": float(np.mean([np.mean([x["changes"] for x in d[c]]) for c in ids])),
                                 "fallbacks_total": int(sum(x.get("fallbacks", 0) for c in ids for x in d[c])),
                                 "episodes": int(sum(len(d[c]) for c in ids)),
                                 "random_draws_per_patient": len(d[ids[0]]) if arm == "json_random" else 1}
    contrasts = {}
    for model in ("deeper_planner", "qwen", "llama"):
        for a, b in (("json_state", "json_fixed"), ("json_state", "json_random"), ("json_always", "json_state")):
            if (model, a) in means and (model, b) in means:
                contrasts[f"{model}:{a}-{b}"] = summarize(means[(model, a)] - means[(model, b)], idx)
    for m in ("qwen", "llama"):
        contrasts[f"deeper_planner-{m}:json_state"] = summarize(means[("deeper_planner", "json_state")] - means[(m, "json_state")], idx)
        contrasts[f"{m}:english_state-json_state"] = summarize(means[(m, "english_state")] - means[(m, "json_state")], idx)
    out["contrasts"] = contrasts
    return out


# ------------------------------------------------------------------ classical latency (CPU)

def deploy_state(case, tab, reviewer, K, fz):
    """Deployment rollout of the state rule (no privileged values): returns executed dose indices."""
    b, k, acts = case.B, K, []
    for t in range(case.n):
        j = int(tab["policy"][t, b])
        if k > 0 and (case.n - t == k or (tab["nlegal"][t, b] > 1 and float(
                fz.model.score(tm.vec(tm.features(case, tab, t, b, k), fz.names)[None, :])[0]) > fz.threshold)):
            j, k = int(reviewer[t, b]), k - 1
        acts.append(j)
        b -= case.units[j]
    return acts


def latency(run, repeats=20):
    import os
    import platform

    from icaps27.planner import Case

    run = Path(run)
    data = pop.load_restricted(run / "private/population.json")
    settings = json.loads((run / "summary/frozen_settings.json").read_text())
    H, K = PRIMARY
    fz = Frozen(settings, H, K)
    rows = []
    for key in data["test_keys"]:
        e = data["episode_objects"][key]
        ctx = data["priors"][f"task/{e.task_code}"]
        for rep in range(repeats):
            for policy in ("base_only", "state_deeper", "always_deeper", "full_planner"):
                t0 = time.perf_counter()
                c = Case(e, ctx, privileged=False)
                depths = {"base_only": {H}, "state_deeper": {H, REVIEWER_DEPTH}, "always_deeper": {REVIEWER_DEPTH},
                          "full_planner": {c.n}}[policy]
                tabs = c.planners(depths)
                built = time.perf_counter()
                if policy == "state_deeper":
                    deploy_state(c, tabs[H], tabs[REVIEWER_DEPTH]["policy"], K, fz)
                else:
                    c.follow(tabs[max(depths)]["policy"])
                done = time.perf_counter()
                rows.append({"case": data["run_ids"][key], "repeat": rep, "policy": policy, "cold_seconds": done - t0,
                             "warm_seconds": done - built, "table_seconds": built - t0})
    summary = {}
    for p in ("base_only", "state_deeper", "always_deeper", "full_planner"):
        g = [r for r in rows if r["policy"] == p]
        summary[p] = {f"{k}_{s}": float(fn([r[k] for r in g])) for k in ("cold_seconds", "warm_seconds")
                      for s, fn in (("median", np.median), ("p95", lambda v: np.percentile(v, 95)))}
    dump(run / "summary/latency_cpu.json", {"summary": summary, "repeats": repeats, "cases": len(data["test_keys"]),
                                            "cpu": platform.processor() or platform.machine(), "host": platform.node(),
                                            "threads": os.environ.get("OMP_NUM_THREADS"),
                                            "note": "cold = forecast + planner tables rebuilt + trigger + rollout; warm = trigger + rollout with tables cached; privileged truth tables are never built in timed code"})
    write_csv(run / "summary/latency_cpu_rows.csv", rows)
    print(json.dumps(summary, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("seal", "reduce", "latency"))
    ap.add_argument("--run", type=Path, required=True)
    a = ap.parse_args()
    {"seal": seal, "reduce": reduce, "latency": latency}[a.stage](a.run)


if __name__ == "__main__":
    main()
