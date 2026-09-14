"""Tier A analysis: episode metrics, integrity checks, paired patient-cluster bootstrap, reports."""

from __future__ import annotations

import argparse
import glob
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from .atlas_build import load_atlas
from .common import derive_seed, file_inventory, new_run_dir, provenance, utc_now, write_json
from .pilot_analysis import expected_utility

LLM = ("llm_direct", "llm_pure_icl", "llm_tool", "llm_retrieval")
DRAWS = 2000


KEEP = ("item_id", "condition", "split", "episode_key", "patient_cluster", "task_code", "seed", "policy_id",
        "representation", "step", "executed_units", "outcome", "budget_after", "env_valid_action", "executed_source",
        "reason_first", "reason_repair", "input_tokens_first", "output_tokens_first", "input_tokens_repair",
        "output_tokens_repair", "policy_error")


def load_rows(run_dirs):
    frames = []
    for d in run_dirs:
        for path in sorted(glob.glob(str(Path(d) / "rows_shard*_step*.jsonl.gz"))):
            with gzip.open(path, "rt") as handle:
                recs = [json.loads(line) for line in handle]
            frames.append(pd.DataFrame([{k: r.get(k) for k in KEEP} for r in recs]))
    rows = pd.concat(frames, ignore_index=True)
    dup = rows.duplicated(["condition", "item_id", "step"])
    if dup.any():
        raise ValueError(f"Duplicate step rows: {int(dup.sum())}")
    return rows


def episode_maps(run_dirs):
    """Condition-specific privileged episodes saved by the runner (variants differ from the atlas)."""
    from rehab_benchmark.environment import Episode
    from rehab_benchmark.model import Parameters

    maps = {}
    for d in run_dirs:
        for path in sorted(glob.glob(str(Path(d) / "episodes.privileged.shard*.json"))):
            obj = json.loads(Path(path).read_text())
            target = maps.setdefault(obj["condition"], {})
            for row in obj["episodes"]:
                row = dict(row)
                row["parameters"] = Parameters(**row["parameters"])
                row["gaps"], row["action_units"] = tuple(row["gaps"]), tuple(row["action_units"])
                target[row["key"]] = Episode(**row)
    return maps


def eu_vectorized(episodes, units):
    """Action-dependent expected mean outcome for aligned episodes and (n, H_max) unit matrices."""
    n = len(episodes)
    hmax = units.shape[1]
    b = np.array([e.parameters.b for e in episodes]); D = np.array([e.parameters.D for e in episodes])
    kappa = np.array([e.parameters.kappa for e in episodes]); tau = np.array([e.parameters.tau for e in episodes])
    go = np.array([e.parameters.observation_gamma for e in episodes]); gl = np.array([e.parameters.learning_gamma for e in episodes])
    dose_unit = np.array([e.dose_unit for e in episodes]); H = np.array([len(e.gaps) for e in episodes])
    gaps = np.zeros((n, hmax))
    for i, e in enumerate(episodes):
        gaps[i, : len(e.gaps)] = e.gaps
    valid = np.arange(hmax)[None, :] < H[:, None]
    doses = np.where(valid, units * dose_unit[:, None], 0.0)
    fo = np.where(doses > 0, np.power(np.maximum(doses, 0), go[:, None]), 0.0)
    fl = np.where(doses > 0, np.power(np.maximum(doses, 0), gl[:, None]), 0.0)
    times = np.cumsum(gaps, axis=1)
    total = (D[:, None] * fo).sum(1)
    for s in range(hmax):  # memory-light accumulation of the triangular impulse convolution
        later = (np.arange(hmax)[None, :] > s) & valid
        ret = np.where(later, np.exp(-np.maximum(times - times[:, [s]], 0) / tau[:, None]), 0.0).sum(1)
        total += kappa * fl[:, s] * ret
    return b + total / H


def group_sum(rc, values, items):
    return pd.Series(np.asarray(values, dtype=float), index=rc.index).groupby(rc.item_id, sort=False).sum() \
        .reindex(items).to_numpy()


def oracle_eu(e):
    from rehab_benchmark.planning import PlanningPrior, allocation, expected_values

    table = expected_values(PlanningPrior((e.parameters,), (1.0,), (1.0,)), [1.0], len(e.gaps),
                            e.action_units, e.dose_unit, e.gaps)
    units, objective = allocation(table, e.action_units, e.budget_units)
    return e.parameters.b + objective / len(e.gaps), units


def episode_table(rows, episodes, meta, maps=None):
    from rehab_benchmark.policies import exact_oracle

    base = {e.key: e for e in episodes}
    maps = maps or {}
    rows = rows.sort_values(["condition", "item_id", "step"], kind="mergesort")
    frames = []
    for cond, rc in rows.groupby("condition", sort=False):
        emap = {**base, **maps.get(cond, {})}
        g = rc.groupby("item_id", sort=False)
        first = g.first()
        steps = g.step.agg(list)
        items = first.index.tolist()
        eps = [emap[k] for k in first.episode_key]
        horizons = np.array([len(e.gaps) for e in eps])
        if any(s != list(range(h)) for s, h in zip(steps, horizons)):
            raise ValueError(f"Incomplete trajectory in condition {cond}")
        hmax = int(horizons.max())
        units = np.zeros((len(items), hmax), dtype=np.int64)
        pos = {k: i for i, k in enumerate(items)}
        idx = rc.item_id.map(pos).to_numpy()
        units[idx, rc.step.to_numpy()] = rc.executed_units.to_numpy()
        eu = eu_vectorized(eps, units)
        oracle = {}
        for k in first.episode_key.unique():
            oracle[k] = oracle_eu(emap[k])[0]
        for k in list(oracle)[:20]:  # spot-check the vectorized DP oracle against the owner's exact oracle
            ex = expected_utility(emap[k], list(exact_oracle(emap[k])[0]))
            if abs(ex - oracle[k]) > 1e-10:
                raise ValueError("Oracle DP disagrees with owner's exact oracle")
        for i in range(min(50, len(items))):  # spot-check vectorized EU against the scalar reconstruction
            e = eps[i]
            if abs(eu[i] - expected_utility(e, list(units[i, : len(e.gaps)]))) > 1e-10:
                raise ValueError("Vectorized expected utility disagrees with scalar reconstruction")
        realized = g.outcome.mean().to_numpy()
        df = pd.DataFrame({
            "condition": cond, "item_id": items, "split": first.split.to_numpy(),
            "episode_key": first.episode_key.to_numpy(), "patient_cluster": first.patient_cluster.to_numpy(),
            "task_code": first.task_code.astype(int).to_numpy(), "seed": first.seed.astype(int).to_numpy(),
            "policy_id": first.policy_id.to_numpy(), "representation": first.representation.to_numpy(),
            "expected_utility": eu, "realized_utility": realized, "noise_term": realized - eu,
            "oracle_expected_utility": [oracle[k] for k in first.episode_key],
            "unspent_units": g.budget_after.last().astype(int).to_numpy(),
            "budget_units": [e.budget_units for e in eps],
            "env_invalid_steps": group_sum(rc, ~rc.env_valid_action.astype(bool), items),
            "median_gap": [float(np.median(e.gaps[1:])) for e in eps], "horizon": horizons,
        })
        if rc.policy_id.isin(LLM).any():
            df["llm_first_invalid_steps"] = group_sum(rc, rc.reason_first.notna(), items)
            df["llm_repair_success_steps"] = group_sum(rc, rc.executed_source == "llm_repair", items)
            df["llm_fallback_steps"] = group_sum(rc, rc.executed_source == "fallback_uniform_budget", items)
            for col in ("input_tokens_first", "output_tokens_first", "input_tokens_repair", "output_tokens_repair"):
                df[col] = group_sum(rc, pd.to_numeric(rc[col], errors="coerce").fillna(0), items)
            nonllm = ~df.policy_id.isin(LLM)
            df.loc[nonllm, ["llm_first_invalid_steps", "llm_repair_success_steps", "llm_fallback_steps"]] = np.nan
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["regret"] = df.oracle_expected_utility - df.expected_utility
    if (df.regret < -1e-9).any():
        raise ValueError("Policy above privileged oracle")
    # Integrity: additive noise is action-independent, so the noise term must agree across policies.
    spread = df.groupby(["condition", "episode_key", "seed"]).noise_term.agg(lambda s: s.max() - s.min())
    if (spread > 1e-9).any():
        raise ValueError(f"Noise-pairing violation: max spread {spread.max()}")
    uni = df[df.policy_id == "uniform_budget"].groupby(["condition", "episode_key", "seed"]).expected_utility.first()
    df["uniform_expected_utility"] = [uni.get((c, k, s), np.nan) for c, k, s in zip(df.condition, df.episode_key, df.seed)]
    denom = df.oracle_expected_utility - df.uniform_expected_utility
    df["normalized_score"] = np.where(denom > 1e-10, (df.expected_utility - df.uniform_expected_utility) / denom, np.nan)
    df["normalization_denominator"] = denom
    return df


def cluster_bootstrap(values_by_cluster, label, draws=DRAWS):
    clusters = [np.asarray(v, dtype=float) for v in values_by_cluster.values()]
    if not clusters:
        return {"mean": None, "ci95": None, "n_clusters": 0, "n_units": 0}
    point = float(np.concatenate(clusters).mean())
    if len(clusters) < 2:
        return {"mean": point, "ci95": None, "n_clusters": len(clusters), "n_units": int(sum(map(len, clusters)))}
    rng = np.random.default_rng(derive_seed("gm_fullstudy_v1", "bootstrap", label))
    n = len(clusters)
    sums = np.array([c.sum() for c in clusters])
    counts = np.array([len(c) for c in clusters], dtype=float)
    idx = rng.integers(n, size=(draws, n))  # whole-cluster resampling; mean over resampled units
    samples = sums[idx].sum(1) / counts[idx].sum(1)
    lo, hi = np.quantile(samples, [0.025, 0.975])
    return {"mean": point, "ci95": [float(lo), float(hi)], "n_clusters": n, "n_units": int(sum(map(len, clusters))),
            "draws": draws, "label": label}


def paired(df, a_filter, b_filter, metric, label, seeds=None):
    """Mean over seeds within episode of (a - b), resampled by patient cluster."""
    a = df[a_filter].set_index(["episode_key", "seed"])[metric]
    b = df[b_filter].set_index(["episode_key", "seed"])[metric]
    joined = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner").reset_index()
    if seeds is not None:
        joined = joined[joined.seed.isin(seeds)]
    joined["d"] = joined.a - joined.b
    per_episode = joined.groupby("episode_key").d.mean()
    clusters = df.drop_duplicates("episode_key").set_index("episode_key").patient_cluster
    by_cluster = defaultdict(list)
    for k, v in per_episode.items():
        by_cluster[clusters[k]].append(v)
    res = cluster_bootstrap(by_cluster, label)
    res["n_pairs"] = int(len(joined))
    return res


def summarize(df):
    cells = []
    group_cols = ["condition", "split", "policy_id", "representation"]
    for keys, g in df.groupby(group_cols + ["seed"]):
        cells.append(dict(zip(group_cols + ["seed"], keys)) | cell_stats(g))
    pooled = []
    for keys, g in df.groupby(group_cols):
        pooled.append(dict(zip(group_cols, keys)) | {"seed": "pooled"} | cell_stats(g))
    return pd.DataFrame(cells + pooled)


def cell_stats(g):
    steps = g.horizon
    out = {
        "n_episodes": int(g.episode_key.nunique()), "n_rollouts": len(g),
        "expected_utility": float(g.expected_utility.mean()), "realized_utility": float(g.realized_utility.mean()),
        "regret": float(g.regret.mean()), "normalized_score": float(g.normalized_score.mean()) if g.normalized_score.notna().any() else None,
        "normalized_score_n_defined": int(g.normalized_score.notna().sum()),
        "unspent_units": float(g.unspent_units.mean()), "env_invalid_rate": float(g.env_invalid_steps.sum() / steps.sum()),
    }
    if "llm_first_invalid_steps" in g and g.llm_first_invalid_steps.notna().any():
        s = steps.sum()
        out |= {
            "llm_first_attempt_invalid_rate": float(g.llm_first_invalid_steps.sum() / s),
            "llm_repair_success_rate": float(g.llm_repair_success_steps.sum() / s),
            "llm_fallback_rate": float(g.llm_fallback_steps.sum() / s),
            "mean_input_tokens_per_call": float(g.input_tokens_first.sum() / s),
            "mean_output_tokens_per_call": float(g.output_tokens_first.sum() / s),
        }
    return out


def contrasts(df):
    res = []
    policies = sorted(df.policy_id.unique())
    for cond in sorted(df.condition.unique()):
        dc = df[df.condition == cond]
        for split in sorted(dc.split.unique()) + ["all"]:
            ds = dc if split == "all" else dc[dc.split == split]
            for pol in policies:
                dp = ds[ds.policy_id == pol]
                if set(dp.representation) >= {"vector", "language"}:
                    for metric in ("expected_utility", "regret"):
                        r = paired(ds, (ds.policy_id == pol) & (ds.representation == "language"),
                                   (ds.policy_id == pol) & (ds.representation == "vector"), metric,
                                   f"{cond}/{split}/{pol}/language-vector/{metric}")
                        res.append({"condition": cond, "split": split, "contrast": f"{pol}: language - vector",
                                    "metric": metric, **r})
                for rep in sorted(dp.representation.unique()):
                    if pol != "uniform_budget" and "uniform_budget" in set(ds.policy_id):
                        rep_u = rep if rep in set(ds[ds.policy_id == "uniform_budget"].representation) else "vector"
                        r = paired(ds, (ds.policy_id == pol) & (ds.representation == rep),
                                   (ds.policy_id == "uniform_budget") & (ds.representation == rep_u),
                                   "expected_utility", f"{cond}/{split}/{pol}/{rep}-uniform")
                        res.append({"condition": cond, "split": split, "contrast": f"{pol}[{rep}] - uniform_budget",
                                    "metric": "expected_utility", **r})
    return pd.DataFrame(res)


def cross_condition(df):
    res = []
    for cond in ("budget_0_6", "budget_1_4", "grid_coarse", "grid_fine", "horizon_32", "no_direct_effect", "population_only"):
        if cond not in set(df.condition):
            continue
        for pol in sorted(df[df.condition == cond].policy_id.unique()):
            a = (df.condition == cond) & (df.policy_id == pol) & (df.representation == "vector")
            b = (df.condition == "primary") & (df.policy_id == pol) & (df.representation == "vector")
            if a.any() and b.any():
                res.append({"contrast": f"{pol}[vector] {cond} - primary", "metric": "regret",
                            **paired(df, a, b, "regret", f"{cond}-primary/{pol}")})
    if {"primary", "stationary"} <= set(df.condition):
        for pol in sorted(df.policy_id.unique()):
            for rep in ("vector", "language"):
                for metric in ("regret",):
                    a = (df.condition == "stationary") & (df.policy_id == pol) & (df.representation == rep)
                    b = (df.condition == "primary") & (df.policy_id == pol) & (df.representation == rep)
                    if a.any() and b.any():
                        res.append({"contrast": f"{pol}[{rep}] stationary - primary", "metric": metric,
                                    **paired(df, a, b, metric, f"stationary-primary/{pol}/{rep}/{metric}")})
    for cond in ("tb_reworded", "tb_distractor", "tb_rounded"):
        if cond not in set(df.condition):
            continue
        for pol in LLM:
            a = (df.condition == cond) & (df.policy_id == pol) & (df.representation == "language")
            b = (df.condition == "primary") & (df.policy_id == pol) & (df.representation == "language")
            if a.any() and b.any():
                seeds = sorted(df[a].seed.unique())
                res.append({"contrast": f"{pol}[language] {cond} - primary", "metric": "regret",
                            **paired(df, a, b, "regret", f"{cond}-primary/{pol}", seeds=seeds)})
            if cond == "tb_rounded":
                av = (df.condition == cond) & (df.policy_id == pol) & (df.representation == "vector")
                bv = (df.condition == "primary") & (df.policy_id == pol) & (df.representation == "vector")
                if av.any() and bv.any():
                    seeds = sorted(df[av].seed.unique())
                    lang = df[a | b].copy()
                    vec = df[av | bv].copy()
                    lang["delta"] = np.where(lang.condition == cond, 1, -1) * lang.regret
                    vec["delta"] = np.where(vec.condition == cond, 1, -1) * vec.regret
                    ld = lang[lang.seed.isin(seeds)].groupby(["episode_key", "seed"]).delta.sum()
                    vd = vec[vec.seed.isin(seeds)].groupby(["episode_key", "seed"]).delta.sum()
                    j = pd.concat([ld.rename("l"), vd.rename("v")], axis=1, join="inner").reset_index()
                    j["did"] = j.l - j.v
                    clusters = df.drop_duplicates("episode_key").set_index("episode_key").patient_cluster
                    by = defaultdict(list)
                    for k, v in j.groupby("episode_key").did.mean().items():
                        by[clusters[k]].append(v)
                    res.append({"contrast": f"{pol} rounding DiD (language - vector) regret", "metric": "regret",
                                **cluster_bootstrap(by, f"rounding-did/{pol}")})
    return pd.DataFrame(res)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--atlas-run", type=Path, required=True)
    parser.add_argument("--eval-runs", type=Path, nargs="+", required=True)
    args = parser.parse_args(argv)
    run_dir = new_run_dir("analysis")
    episodes, meta = load_atlas(args.atlas_run)
    rows = load_rows(args.eval_runs)
    df = episode_table(rows, episodes, meta, episode_maps(args.eval_runs))
    df.to_parquet(run_dir / "episode_metrics.parquet", index=False)
    summary = summarize(df)
    summary.to_csv(run_dir / "summary_cells.csv", index=False)
    con = contrasts(df)
    con.to_csv(run_dir / "contrasts.csv", index=False)
    cross = cross_condition(df)
    cross.to_csv(run_dir / "cross_condition.csv", index=False)
    strata = df.assign(gap_tertile=pd.qcut(df.median_gap, 3, labels=["short", "medium", "long"], duplicates="drop")) \
        .groupby(["condition", "policy_id", "representation", "gap_tertile"], observed=True) \
        .agg(regret=("regret", "mean"), n=("regret", "size")).reset_index()
    strata.to_csv(run_dir / "strata_gap.csv", index=False)
    df.groupby(["condition", "policy_id", "representation", "task_code"]).regret.mean().reset_index().to_csv(
        run_dir / "strata_task.csv", index=False)
    write_json(run_dir / "analysis_meta.json", {
        "created_utc": utc_now(), "eval_runs": [str(p) for p in args.eval_runs], "atlas_run": str(args.atlas_run),
        "n_step_rows": int(len(rows)), "n_rollouts": int(len(df)),
        "integrity": {"noise_pairing_check": "passed", "oracle_bound_check": "passed"},
        "interpretation": "Model-conditional simulated decision quality on an all-data fitted simulator; not clinical "
                          "efficacy, causal dose response or real-patient generalization."})
    write_json(run_dir / "provenance.json", provenance())
    write_json(run_dir / "manifest.json", {"artifact_type": "gm_fullstudy_analysis_v1", "status": "complete",
                                           "files": file_inventory(run_dir)})
    print(summary[summary.seed == "pooled"].to_string(max_rows=400)[:20000])
    print("ANALYSIS_DONE", run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
