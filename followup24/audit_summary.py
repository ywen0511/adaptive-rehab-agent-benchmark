"""Stage A aggregation: coverage, independently reconstructed summaries, paired intervals,
integrity checks, first/repair/fallback decomposition, prior and retrieval data audit.

Reads only the restricted per-item tables written by `audit_evidence recompute` plus the
historical published CSVs for comparison. Writes aggregate CSV/JSON (no patient keys) to
--report and restricted detail to --out.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from followup24.audit_evidence import EVAL_RUNS, write_json

SPLITS = ("known_patient_task", "new_patient", "new_task", "new_patient_new_task")
LLM = ("llm_direct", "llm_pure_icl", "llm_tool", "llm_retrieval")
RUN_POLICIES = {
    "eval_v1_primary_nonllm": None, "eval_v1_primary_rl": ("vector_rl",), "eval_v1_primary_llm": LLM,
    "eval_v2_abl_repair_none": LLM, "eval_v2_abl_constrained": LLM,
}
RUN_SEEDS = {"eval_v1_primary_nonllm": (101, 202, 303), "eval_v1_primary_rl": (101, 202, 303),
             "eval_v1_primary_llm": (101, 202, 303), "eval_v2_abl_repair_none": (101,),
             "eval_v2_abl_constrained": (101,)}


def boot_seed(label):
    return int.from_bytes(hashlib.sha256(f"followup24_v1/bootstrap/{label}".encode()).digest()[:8], "little")


def cluster_bootstrap(values, clusters, label, draws=2000):
    """Patient-cluster bootstrap of the episode mean; returns mean, CI and draw seed."""
    values, clusters = np.asarray(values, float), np.asarray(clusters)
    codes, inv = np.unique(clusters, return_inverse=True)
    sums = np.bincount(inv, weights=values, minlength=len(codes))
    counts = np.bincount(inv, minlength=len(codes)).astype(float)
    rng = np.random.default_rng(boot_seed(label))
    idx = rng.integers(0, len(codes), size=(draws, len(codes)))
    stats = sums[idx].sum(1) / counts[idx].sum(1)
    lo, hi = np.quantile(stats, [0.025, 0.975])
    return float(values.mean()), float(lo), float(hi), len(codes), len(values)


def load_items(audit: Path):
    frames = [pd.read_parquet(p) for p in sorted(audit.glob("items_*.parquet"))]
    return pd.concat(frames, ignore_index=True)


def coverage(items, meta):
    test = meta[meta["eval_split"].isin(SPLITS)]
    rows = []
    for run, pols in RUN_POLICIES.items():
        sub = items[items["run"] == run]
        policies = pols or tuple(sorted(sub["policy_id"].unique()))
        for split in SPLITS:
            episodes = test[test["eval_split"] == split]
            for pol in policies:
                for rep in ("vector", "language"):
                    for seed in RUN_SEEDS[run]:
                        cell = sub[(sub["policy_id"] == pol) & (sub["representation"] == rep) & (sub["seed"] == seed)
                                   & (sub["episode_key"].isin(episodes["key"]))]
                        complete = int(cell["complete"].sum())
                        rows.append({"run": run, "split": split, "policy_id": pol, "representation": rep, "seed": seed,
                                     "expected_items": len(episodes), "complete_items": complete,
                                     "incomplete_items": int((~cell["complete"]).sum()),
                                     "not_attempted_items": len(episodes) - len(cell),
                                     "expected_step_rows": int(episodes["horizon"].sum()) if "horizon" in episodes else None,
                                     "observed_step_rows": int(cell["visits_completed"].sum()),
                                     "unexpected_items": int((~cell["episode_key"].isin(episodes["key"])).sum())})
    return pd.DataFrame(rows)


def summaries(items, meta):
    split_of = dict(zip(meta["key"], meta["eval_split"]))
    df = items[items["complete"]].copy()
    df["split"] = df["episode_key"].map(split_of)
    out = []
    for keys, g in df.groupby(["run", "split", "policy_id", "representation", "seed"]):
        out.append(dict(zip(("run", "split", "policy_id", "representation", "seed"), keys),
                        n_patients=g["patient_cluster"].nunique(), n_episodes=g["episode_key"].nunique(), n_rollouts=len(g),
                        expected_utility=g["expected_utility"].mean(), realized_utility=g["realized_utility"].mean(),
                        regret=g["regret"].mean(), min_regret=g["regret"].min(),
                        step_share_first=g["steps_first"].sum() / g["visits_completed"].sum(),
                        step_share_repair=g["steps_repair"].sum() / g["visits_completed"].sum(),
                        step_share_fallback=g["steps_fallback"].sum() / g["visits_completed"].sum(),
                        first_invalid_rate=(g["first_invalid_steps"].sum() / g["llm_steps"].sum()) if g["llm_steps"].sum() else math.nan,
                        regret_from_first=g["loss_first"].mean(), regret_from_repair=g["loss_repair"].mean(),
                        regret_from_fallback=g["loss_fallback"].mean(), regret_from_policy=g["loss_policy"].mean(),
                        **{c: g[c].sum() for c in g.columns if c.startswith("tokens_")},
                        tool_copy_rate=(g["tool_copy_steps"].sum() / g["llm_steps"].sum()) if g["llm_steps"].sum() else math.nan))
    return pd.DataFrame(out)


def compare_published(summary, published: Path):
    pub = pd.read_csv(published)
    pub = pub[pub["seed"] != "pooled"].copy()
    pub["seed"] = pub["seed"].astype(int)
    primary = summary[summary["run"].isin(["eval_v1_primary_nonllm", "eval_v1_primary_rl", "eval_v1_primary_llm"])]
    m = primary.merge(pub, on=["split", "policy_id", "representation", "seed"], how="outer", suffixes=("", "_pub"), indicator=True)
    res = {"cells_both": int((m["_merge"] == "both").sum()), "cells_only_recomputed": int((m["_merge"] == "left_only").sum()),
           "cells_only_published": int((m["_merge"] == "right_only").sum())}
    both = m[m["_merge"] == "both"]
    for col in ("expected_utility", "realized_utility", "regret"):
        res[f"max_abs_diff_{col}"] = float((both[col] - both[f"{col}_pub"]).abs().max())
    res["max_abs_diff_n_rollouts"] = float((both["n_rollouts"] - both["n_rollouts_pub"]).abs().max())
    llm = both[both["policy_id"].isin(LLM)]
    if len(llm):
        res["max_abs_diff_first_attempt_invalid_rate"] = float((llm["first_invalid_rate"] - llm["llm_first_attempt_invalid_rate"]).abs().max())
        res["max_abs_diff_fallback_rate"] = float((llm["step_share_fallback"] - llm["llm_fallback_rate"]).abs().max())
        mean_in_first = llm["tokens_input_first"] / llm["tokens_calls_first"]
        res["max_abs_diff_mean_input_tokens_first_call"] = float((mean_in_first - llm["mean_input_tokens_per_call"]).abs().max())
    return res, m.drop(columns=["_merge"])


def contrasts(items, meta, runs):
    split_of = dict(zip(meta["key"], meta["eval_split"]))
    out = []
    for run in runs:
        df = items[(items["run"] == run)]
        for pol in sorted(df["policy_id"].unique()):
            g = df[df["policy_id"] == pol]
            piv = g.pivot_table(index=["episode_key", "seed"], columns="representation", values="regret", aggfunc="first")
            comp = g.pivot_table(index=["episode_key", "seed"], columns="representation", values="complete", aggfunc="first")
            if not {"vector", "language"} <= set(piv.columns):
                continue
            ok = comp.fillna(False).astype(bool).all(1)
            seeds_per_ep = ok[ok].reset_index().groupby("episode_key")["seed"].nunique()
            full = seeds_per_ep[seeds_per_ep == len(RUN_SEEDS[run])].index
            diff = (piv["language"] - piv["vector"])[ok].reset_index()
            diff = diff[diff["episode_key"].isin(full)].groupby("episode_key")[0].mean()
            for split in SPLITS + ("all",):
                d = diff if split == "all" else diff[[split_of[k] == split for k in diff.index]]
                if not len(d):
                    continue
                pats = [k for k in d.index]
                clusters = meta.set_index("key").loc[pats, "patient_cluster"].to_numpy()
                mean, lo, hi, npat, nep = cluster_bootstrap(d.to_numpy(), clusters, f"{run}/{pol}/{split}")
                expected = int((meta["eval_split"] == split).sum()) if split != "all" else int(meta["eval_split"].isin(SPLITS).sum())
                out.append({"run": run, "policy_id": pol, "split": split, "contrast": "language_minus_vector_regret",
                            "mean": mean, "ci95_lo": lo, "ci95_hi": hi, "n_patients": npat, "n_episodes": nep,
                            "expected_episodes": expected, "missing_pairs_episodes": expected - nep,
                            "seeds_per_episode": len(RUN_SEEDS[run]), "draws": 2000, "bootstrap_seed_label": f"{run}/{pol}/{split}"})
    return pd.DataFrame(out)


def repair_vs_none(items, meta):
    """Common-episode seed-101 contrasts: no-repair minus feasible-list repair (same model, same noise)."""
    base = items[(items["run"] == "eval_v1_primary_llm") & (items["seed"] == 101) & items["complete"]]
    abl = items[(items["run"] == "eval_v2_abl_repair_none") & items["complete"]]
    m = base.merge(abl, on=["episode_key", "policy_id", "representation"], suffixes=("_repair", "_none"))
    out = []
    for (pol, rep), g in m.groupby(["policy_id", "representation"]):
        clusters = g["patient_cluster_repair"].to_numpy()
        mean, lo, hi, npat, nep = cluster_bootstrap((g["regret_none"] - g["regret_repair"]).to_numpy(), clusters, f"none_minus_repair/{pol}/{rep}")
        out.append({"policy_id": pol, "representation": rep, "contrast": "no_repair_minus_feasible_list_repair_regret",
                    "mean": mean, "ci95_lo": lo, "ci95_hi": hi, "n_patients": npat, "n_episodes": nep,
                    "noise_term_max_abs_diff": float((g["noise_term_none"] - g["noise_term_repair"]).abs().max())})
    return pd.DataFrame(out)


def integrity(items):
    c = items[items["complete"]]
    spread = c.groupby(["episode_key", "seed"])["noise_term"].agg(lambda s: s.max() - s.min())
    return {"noise_pairs_checked": int(len(spread)), "noise_term_max_spread_across_all_runs_policies_views": float(spread.max()),
            "min_regret": float(c["regret"].min()), "rollouts_checked": int(len(c)),
            "oracle_bound_violations_below_minus_1e-9": int((c["regret"] < -1e-9).sum())}


def prior_audit(meta, priors_path: Path, atlas_run: Path, corpus_path: Path):
    priors = json.loads(priors_path.read_text())
    plan = json.loads((atlas_run / "episodes.privileged.json").read_text())["episodes"]
    by_params = {}
    for row in plan:
        p = row["parameters"]
        by_params.setdefault((p["b"], p["D"], p["kappa"], p["tau"]), []).append(row["key"])
    m = meta.set_index("key")
    kpt_patients = set(m[m["eval_split"] == "known_patient_task"]["patient_cluster"])
    nt_patients = set(m[m["eval_split"] == "new_task"]["patient_cluster"])
    out = {}
    for label, pr in priors.items():
        keys = [k for c in pr["candidates"] for k in by_params.get((c["b"], c["D"], c["kappa"], c["tau"]), [])]
        members = m.loc[keys]
        out[label] = {"k": len(pr["candidates"]), "pool_size": pr["pool_size"],
                      "candidates_matched_to_episodes": len(keys),
                      "candidates_from_validation_episodes": int(members["validation"].sum()),
                      "candidates_that_are_kpt_test_episodes": int((members["eval_split"] == "known_patient_task").sum()),
                      "candidates_from_kpt_patients": int(members["patient_cluster"].isin(kpt_patients).sum()),
                      "candidates_from_new_task_test_patients": int(members["patient_cluster"].isin(nt_patients).sum()),
                      "candidates_from_non_train_pool": int((members["pool"] != "train").sum())}
    pool = m[m["pool"] == "train"]
    corpus_sources, n_cases = set(), 0
    with gzip.open(corpus_path, "rt") as f:
        for line in f:
            corpus_sources.add(json.loads(line)["source_key"])
            n_cases += 1
    cs = m.loc[sorted(corpus_sources)]
    return {"priors": out,
            "pool": {"episodes": len(pool), "validation_episodes": int(pool["validation"].sum()),
                     "kpt_test_episodes_in_pool": int((pool["eval_split"] == "known_patient_task").sum())},
            "corpus": {"cases": n_cases, "source_episodes": len(cs), "validation_source_episodes": int(cs["validation"].sum()),
                       "kpt_test_source_episodes": int((cs["eval_split"] == "known_patient_task").sum()),
                       "non_train_pool_sources": int((cs["pool"] != "train").sum())},
            "own_fit_injection": {"known_patient_task_episodes_with_own_fit_candidate": int((m["eval_split"] == "known_patient_task").sum()),
                                  "affected_policies": ["m1_mpc", "llm_pure_icl", "llm_tool"],
                                  "note": "priors.context_for adds the episode's true simulator parameters as one of 32 candidates for every KPT episode"}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--atlas-run", type=Path, required=True)
    ap.add_argument("--context-run", type=Path, required=True)
    ap.add_argument("--published-summary", type=Path, required=True)
    args = ap.parse_args(argv)
    meta = pd.read_parquet(args.atlas_run / "episode_meta.parquet")
    plan = json.loads((args.atlas_run / "episodes.privileged.json").read_text())["episodes"]
    if "horizon" not in meta:
        meta["horizon"] = meta["key"].map({r["key"]: len(r["gaps"]) for r in plan})
    if "patient_cluster" not in meta:
        meta["patient_cluster"] = meta["key"].map({r["key"]: r["patient_cluster"] for r in plan})
    del plan
    items = load_items(args.audit)
    args.report.mkdir(parents=True, exist_ok=True)
    cov = coverage(items, meta)
    cov.to_csv(args.report / "coverage.csv", index=False)
    summ = summaries(items, meta)
    summ.to_csv(args.report / "reconstructed_summary_cells.csv", index=False)
    cmp_res, merged = compare_published(summ, args.published_summary)
    merged.to_csv(args.audit / "summary_vs_published.csv", index=False)
    con = contrasts(items, meta, ["eval_v1_primary_llm", "eval_v2_abl_repair_none", "eval_v1_primary_nonllm"])
    con.to_csv(args.report / "reconstructed_language_minus_vector.csv", index=False)
    rvn = repair_vs_none(items, meta)
    rvn.to_csv(args.report / "no_repair_minus_repair_seed101.csv", index=False)
    result = {"coverage_totals": cov.groupby("run")[["expected_items", "complete_items", "incomplete_items", "not_attempted_items"]].sum().to_dict("index"),
              "published_comparison": cmp_res, "integrity": integrity(items),
              "data_audit": prior_audit(meta, args.context_run / "priors.json", args.atlas_run, args.context_run / "corpus.jsonl.gz"),
              "recompute": {r: json.loads((args.audit / f"recompute_{r}.json").read_text()) for r in EVAL_RUNS
                            if (args.audit / f"recompute_{r}.json").exists()}}
    for r in result["recompute"].values():
        r.pop("examples", None)
    write_json(args.report / "stageA_audit.json", result)
    print(json.dumps({k: result[k] for k in ("coverage_totals", "published_comparison", "integrity")}, indent=1, default=str))


if __name__ == "__main__":
    main()
