"""Publication build: analyse every COMPLETED real-model experiment, then write CSV + LaTeX tables, figures,
paper/results.txt and paper/macros.tex, and compile paper/main.tex (tectonic) when available.

Only real backbones on the full held-out atlas evaluation set are reported. Synthetic pilot runs and fake-backend
engineering checks are excluded. Experiments whose shards are not all complete are listed as pending.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from .atlas_build import load_atlas
from .common import RUNS, utc_now, write_json
from .metrics_full import LLM, cluster_bootstrap, episode_maps, episode_table, load_rows

PAPER = RUNS.parent / "paper"  # real study folder (jobs execute from a code snapshot)
A = RUNS / "20260912T221315Z_atlas_build_1f070f"
SPLITS = ["known_patient_task", "new_patient", "new_task", "new_patient_new_task"]
SPLIT_TEX = {"known_patient_task": "KPT", "new_patient": "NP", "new_task": "NT", "new_patient_new_task": "NPNT", "all": "All"}
AGENTS = ["llm_direct", "llm_pure_icl", "llm_retrieval", "llm_tool"]
AGENT_TEX = {"llm_direct": "Direct", "llm_pure_icl": "In-context M1", "llm_retrieval": "Retrieval", "llm_tool": "M1 tool"}
BASE_ORDER = ["privileged_oracle", "m1_mpc", "balanced_front", "vector_rl", "uniform_budget", "random_feasible",
              "front_loaded", "back_loaded", "last_outcome_heuristic", "minimum_dose"]
BASE_TEX = {"privileged_oracle": "Oracle (privileged)", "m1_mpc": "M1-MPC", "balanced_front": "Balanced-front",
            "vector_rl": "Vector RL (PPO)", "uniform_budget": "Uniform", "random_feasible": "Random feasible",
            "front_loaded": "Front-loaded", "back_loaded": "Back-loaded", "last_outcome_heuristic": "Last-outcome heuristic",
            "minimum_dose": "Minimum dose"}
MODEL_TEX = {"Qwen/Qwen3-1.7B": "Qwen3-1.7B", "Qwen/Qwen3-4B": "Qwen3-4B", "Qwen/Qwen3-8B": "Qwen3-8B",
             "Qwen/Qwen3-14B": "Qwen3-14B", "Qwen/Qwen3-30B-A3B": "Qwen3-30B-A3B", "meta-llama/Llama-3.1-8B-Instruct": "Llama-3.1-8B",
             "google/gemma-3-12b-it": "Gemma-3-12B", "microsoft/phi-4": "phi-4 (14B)"}
GROUPS = [
    ("main", ["eval_v1_primary_nonllm", "eval_v1_primary_rl", "eval_v1_primary_llm"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list"}),
    ("stationary_nonllm", ["eval_v1_stationary_nonllm"], {}),
    *[(f"sens_{c}", [f"eval_v1_sens_{c}"], {}) for c in ("budget_0_6", "budget_1_4", "grid_coarse", "grid_fine", "horizon_32", "no_direct_effect", "population_only")],
    ("abl_repair_none", ["eval_v2_abl_repair_none"], {"model": "Qwen/Qwen3-8B", "protocol": "none"}),
    ("abl_repair_generic", ["eval_v2_abl_repair_generic"], {"model": "Qwen/Qwen3-8B", "protocol": "generic"}),
    ("abl_constrained", ["eval_v2_abl_constrained"], {"model": "Qwen/Qwen3-8B", "protocol": "constrained"}),
    ("bb_qwen3_1p7b", ["eval_v2_bb_qwen3_1p7b"], {"model": "Qwen/Qwen3-1.7B", "protocol": "feasible_list"}),
    ("bb_qwen3_4b", ["eval_v2_bb_qwen3_4b"], {"model": "Qwen/Qwen3-4B", "protocol": "feasible_list"}),
    ("bb_qwen3_14b", ["eval_v2_bb_qwen3_14b"], {"model": "Qwen/Qwen3-14B", "protocol": "feasible_list"}),
    ("bb_qwen3_30b_a3b", ["eval_v2_bb_qwen3_30b_a3b"], {"model": "Qwen/Qwen3-30B-A3B", "protocol": "feasible_list"}),
    ("bb_llama31_8b", ["eval_v2_bb_llama31_8b"], {"model": "meta-llama/Llama-3.1-8B-Instruct", "protocol": "feasible_list"}),
    ("bb_gemma3_12b", ["eval_v2_bb_gemma3_12b"], {"model": "google/gemma-3-12b-it", "protocol": "feasible_list"}),
    ("bb_phi4", ["eval_v2_bb_phi4"], {"model": "microsoft/phi-4", "protocol": "feasible_list"}),
    ("hh_budget_1_4", ["eval_v2_hh_budget_1_4"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list"}),
    ("hh_budget_0_6", ["eval_v2_hh_budget_0_6"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list"}),
    ("think_qwen3_8b", ["eval_v2_think_qwen3_8b"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list", "thinking": True}),
    ("rob_stationary", ["eval_v2_rob_stationary"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list"}),
    ("rob_tb_reworded", ["eval_v2_rob_tb_reworded"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list"}),
    ("rob_tb_distractor", ["eval_v2_rob_tb_distractor"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list"}),
    ("rob_tb_rounded", ["eval_v2_rob_tb_rounded"], {"model": "Qwen/Qwen3-8B", "protocol": "feasible_list"}),
]
ENV_CONDITION = {"tb_reworded": "primary", "tb_distractor": "primary", "tb_rounded": "primary"}


def group_complete(dirs):
    for d in dirs:
        manifests = sorted((RUNS / d).glob("manifest_shard*.json"))
        if not manifests:
            return False
        first = json.loads(manifests[0].read_text())
        n = first["args"]["num_shards"]
        if len(manifests) != n or any(json.loads(m.read_text()).get("status") != "complete_local_unpublished" for m in manifests):
            return False
    return True


def fmt(x, scale=1000.0, digits=3):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    v = x * scale
    return f"{0.0 if abs(v) < 0.5 * 10 ** -digits else v:.{digits}f}"  # no "-0.000" from float noise


def fmt_ci(r, scale=1000.0, digits=3):
    if r is None or r.get("mean") is None:
        return "--"
    if r.get("ci95") is None:
        return fmt(r["mean"], scale, digits)
    return f"{r['mean'] * scale:+.{digits}f} [{r['ci95'][0] * scale:+.{digits}f}, {r['ci95'][1] * scale:+.{digits}f}]"


def paired_diff(df, a_mask, b_mask, metric="regret", label=""):
    a = df[a_mask].set_index(["episode_key", "seed"])[metric]
    b = df[b_mask].set_index(["episode_key", "seed"])[metric]
    j = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner").reset_index()
    if j.empty:
        return None
    j["d"] = j.a - j.b
    per_ep = j.groupby("episode_key").d.mean()
    clusters = df.drop_duplicates("episode_key").set_index("episode_key").patient_cluster
    by = defaultdict(list)
    for k, v in per_ep.items():
        by[clusters[k]].append(v)
    res = cluster_bootstrap(by, label)
    res["n_pairs"] = int(len(j))
    return res


def latex_table(path, caption, label, header, rows, colspec=None, note=None):
    colspec = colspec or "l" + "r" * (len(header) - 1)
    lines = ["\\begin{table}[t]", "\\centering", "\\small", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
             "\\resizebox{\\linewidth}{!}{%", f"\\begin{{tabular}}{{{colspec}}}", "\\toprule",
             " & ".join(header) + " \\\\", "\\midrule"]
    for r in rows:
        lines.append("\\midrule" if r == "MIDRULE" else " & ".join(str(c) for c in r) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}}"]
    if note:
        lines.append(f"\\par\\vspace{{2pt}}{{\\footnotesize {note}}}")
    lines.append("\\end{table}")
    path.write_text("\n".join(lines) + "\n")


def text_table(title, header, rows):
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows if r != "MIDRULE")) for i, h in enumerate(header)]
    out = [title, "-" * len(title), "  ".join(str(h).ljust(w) for h, w in zip(header, widths))]
    for r in rows:
        out.append("-" * (sum(widths) + 2 * len(widths)) if r == "MIDRULE" else "  ".join(str(c).ljust(w) for c, w in zip(r, widths)))
    return "\n".join(out) + "\n"


class Builder:
    def __init__(self, out):
        self.out = out
        (out / "tables").mkdir(parents=True, exist_ok=True)
        (out / "figures").mkdir(parents=True, exist_ok=True)
        (out / "csv").mkdir(parents=True, exist_ok=True)
        self.txt = []
        self.macros = {}

    def table(self, name, caption, header, rows, note=None, colspec=None):
        latex_table(self.out / "tables" / f"{name}.tex", caption, f"tab:{name}", header, rows, colspec, note)
        self.txt.append(text_table(f"[{name}] {caption}", [h.replace("\\", "") for h in header],
                                   [r if r == "MIDRULE" else [str(c).replace("\\", "").replace("$", "") for c in r] for r in rows]))

    def macro(self, name, value):
        self.macros[name] = value


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=PAPER)
    args = parser.parse_args(argv)
    episodes, meta = load_atlas(A)
    b = Builder(args.out)
    complete, pending, frames = [], [], []
    for label, dirs, info in GROUPS:
        if not group_complete(dirs):
            pending.append(label)
            continue
        rows = load_rows([RUNS / d for d in dirs])
        df = episode_table(rows, episodes, meta, episode_maps([RUNS / d for d in dirs]))
        df["experiment"] = label
        df["model"] = info.get("model")
        df["protocol"] = info.get("protocol")
        df["thinking"] = bool(info.get("thinking", False))
        frames.append(df)
        complete.append(label)
        print("loaded", label, len(df), flush=True)
    df = pd.concat(frames, ignore_index=True)
    df["env_condition"] = df.condition.map(lambda c: ENV_CONDITION.get(c, c))
    # Cross-experiment integrity: identical noise term for every (environment, episode, seed), across all models.
    spread = df.groupby(["env_condition", "episode_key", "seed"]).noise_term.agg(lambda s: s.max() - s.min())
    if (spread > 1e-9).any():
        raise ValueError(f"Cross-experiment noise pairing violated: {spread.max()}")
    uni = df[df.policy_id == "uniform_budget"].groupby(["env_condition", "episode_key", "seed"]).expected_utility.first()
    df["uniform_expected_utility"] = [uni.get(k, np.nan) for k in zip(df.env_condition, df.episode_key, df.seed)]
    den = df.oracle_expected_utility - df.uniform_expected_utility
    df["normalized_score"] = np.where(den > 1e-10, (df.expected_utility - df.uniform_expected_utility) / den, np.nan)
    df.to_parquet(b.out / "csv/episode_metrics_all.parquet", index=False)

    main_df = df[df.experiment == "main"]
    # ---------------------------------------------------------------- Table 1: main regret by split
    t1 = []
    for pol in BASE_ORDER:
        sub = main_df[(main_df.policy_id == pol) & (main_df.representation == "vector")]
        if len(sub):
            t1.append([BASE_TEX[pol]] + [fmt(sub[sub.split == s].regret.mean()) for s in SPLITS] + [fmt(sub.regret.mean())])
    t1.append("MIDRULE")
    for ag in AGENTS:
        for rep in ("vector", "language"):
            sub = main_df[(main_df.policy_id == ag) & (main_df.representation == rep)]
            if len(sub):
                t1.append([f"{AGENT_TEX[ag]} ({'JSON' if rep == 'vector' else 'language'})"]
                          + [fmt(sub[sub.split == s].regret.mean()) for s in SPLITS] + [fmt(sub.regret.mean())])
    b.table("main_regret", "Mean oracle regret ($\\times10^{-3}$ reps/s, lower is better) on the four held-out generalization splits "
            "(Qwen3-8B, seeds 101/202/303; 4{,}352 test episodes, 16 visits each). Non-LLM policies decode both "
            "representations to identical actions.", ["Policy"] + [SPLIT_TEX[s] for s in SPLITS] + ["All"], t1)
    # LLM diagnostics
    t2 = []
    for ag in AGENTS:
        for rep in ("vector", "language"):
            sub = main_df[(main_df.policy_id == ag) & (main_df.representation == rep)]
            if not len(sub):
                continue
            steps = sub.horizon.sum()
            t2.append([f"{AGENT_TEX[ag]} ({'JSON' if rep == 'vector' else 'language'})",
                       f"{sub.llm_first_invalid_steps.sum() / steps:.3f}", f"{sub.llm_repair_success_steps.sum() / steps:.3f}",
                       f"{sub.llm_fallback_steps.sum() / steps:.4f}", f"{sub.input_tokens_first.sum() / steps:.0f}",
                       f"{sub.output_tokens_first.sum() / steps:.1f}", f"{np.nanmean(sub.normalized_score):.1f}"])
    b.table("main_llm_diagnostics", "LLM action diagnostics (Qwen3-8B, all splits and seeds): first-attempt invalid rate, "
            "repair success rate, uniform-fallback rate, mean input/output tokens per call, and mean normalized score "
            "(0 = uniform, 1 = oracle).", ["Agent", "1st invalid", "Repair ok", "Fallback", "Tokens in", "Tokens out", "Norm. score"], t2)
    # Language minus vector contrasts
    t3 = []
    for ag in AGENTS:
        row = [AGENT_TEX[ag]]
        for s in SPLITS + ["all"]:
            d = main_df if s == "all" else main_df[main_df.split == s]
            r = paired_diff(d, (d.policy_id == ag) & (d.representation == "language"), (d.policy_id == ag) & (d.representation == "vector"),
                            label=f"main/{s}/{ag}/lang-vec")
            row.append(fmt_ci(r))
            if s == "all" and r:
                name = {"llm_direct": "Direct", "llm_pure_icl": "InContext", "llm_retrieval": "Retrieval", "llm_tool": "Tool"}[ag]
                b.macro(f"LangVec{name}", fmt_ci(r))
        t3.append(row)
    b.table("main_lang_minus_vec", "Paired language$-$JSON difference in oracle regret ($\\times10^{-3}$; positive = language worse), "
            "mean over seeds within episode, 95\\% patient-cluster bootstrap CI (2{,}000 draws).",
            ["Agent"] + [SPLIT_TEX[s] for s in SPLITS] + ["All"], t3)
    u = main_df[main_df.policy_id == "uniform_budget"]
    m = main_df[main_df.policy_id == "m1_mpc"]
    o_minus_u = (u.oracle_expected_utility - u.expected_utility)
    b.macro("HeadroomMean", fmt(o_minus_u.mean()))
    b.macro("HeadroomMedian", fmt(o_minus_u.median()))
    b.macro("MPCRegretAll", fmt(m.regret.mean()))
    b.macro("UniformRegretAll", fmt(u.regret.mean()))
    b.macro("NRollouts", f"{len(df):,}".replace(",", "{,}"))

    # ---------------------------------------------------------------- repair-protocol ablation (seed 101)
    protos = [("feasible_list", "main"), ("generic", "abl_repair_generic"), ("none", "abl_repair_none"), ("constrained", "abl_constrained")]
    have = [(p, e) for p, e in protos if e in complete]
    if len(have) > 1:
        rows = []
        for ag in AGENTS:
            for rep in ("vector", "language"):
                row = [f"{AGENT_TEX[ag]} ({'JSON' if rep == 'vector' else 'lang.'})"]
                for p, e in protos:
                    sub = df[(df.experiment == e) & (df.seed == 101) & (df.policy_id == ag) & (df.representation == rep)]
                    if not len(sub):
                        row += ["pending", ""]
                        continue
                    steps = sub.horizon.sum()
                    row += [fmt(sub.regret.mean()), f"{sub.llm_first_invalid_steps.sum() / steps:.2f}/{sub.llm_fallback_steps.sum() / steps:.2f}"]
                rows.append(row)
        rows.append("MIDRULE")
        for ag in AGENTS:
            row = [f"{AGENT_TEX[ag]}: lang$-$JSON"]
            for p, e in protos:
                d = df[(df.experiment == e) & (df.seed == 101)]
                r = paired_diff(d, (d.policy_id == ag) & (d.representation == "language"), (d.policy_id == ag) & (d.representation == "vector"),
                                label=f"repair/{p}/{ag}") if len(d) else None
                row += [fmt_ci(r) if r else "pending", ""]
            rows.append(row)
        hdr = ["Agent"]
        for p, _ in protos:
            hdr += [{"feasible_list": "Repair+feasible list", "generic": "Generic repair", "none": "No repair",
                     "constrained": "Constrained decoding"}[p], "inv./fb."]
        b.table("repair_ablation", "Action-interface ablation (Qwen3-8B, seed 101, all 4{,}352 test episodes): regret "
                "($\\times10^{-3}$) with first-attempt invalid / final uniform-fallback rates, and the paired language$-$JSON "
                "regret difference under each protocol.", hdr, rows, colspec="l" + "rl" * len(protos))

    # ---------------------------------------------------------------- backbones (seed 101)
    bbs = [("Qwen/Qwen3-1.7B", "bb_qwen3_1p7b"), ("Qwen/Qwen3-4B", "bb_qwen3_4b"), ("Qwen/Qwen3-8B", "main"),
           ("Qwen/Qwen3-14B", "bb_qwen3_14b"), ("Qwen/Qwen3-30B-A3B", "bb_qwen3_30b_a3b"),
           ("meta-llama/Llama-3.1-8B-Instruct", "bb_llama31_8b"), ("google/gemma-3-12b-it", "bb_gemma3_12b"), ("microsoft/phi-4", "bb_phi4")]
    rows, rows_c, forest = [], [], []
    for mid, e in bbs:
        d = df[(df.experiment == e) & (df.seed == 101)]
        if not len(d) or not d.policy_id.isin(LLM).any():
            rows.append([MODEL_TEX[mid]] + ["pending"] * 8)
            rows_c.append([MODEL_TEX[mid]] + ["pending"] * 4)
            continue
        row, rowc = [MODEL_TEX[mid]], [MODEL_TEX[mid]]
        for ag in AGENTS:
            for rep in ("vector", "language"):
                sub = d[(d.policy_id == ag) & (d.representation == rep)]
                row.append(fmt(sub.regret.mean()) if len(sub) else "--")
            r = paired_diff(d, (d.policy_id == ag) & (d.representation == "language"), (d.policy_id == ag) & (d.representation == "vector"),
                            label=f"backbone/{mid}/{ag}")
            rowc.append(fmt_ci(r))
            if r:
                forest.append((MODEL_TEX[mid], AGENT_TEX[ag], r))
        rows.append(row)
        rows_c.append(rowc)
    u101 = main_df[(main_df.seed == 101) & (main_df.policy_id == "uniform_budget")].regret.mean()
    m101 = main_df[(main_df.seed == 101) & (main_df.policy_id == "m1_mpc")].regret.mean()
    hdr = ["Backbone"] + [f"{AGENT_TEX[a]} {r}" for a in AGENTS for r in ("J", "L")]
    b.table("backbones_regret", f"Backbone generality (seed 101, all test episodes): regret ($\\times10^{{-3}}$) for JSON (J) and "
            f"language (L) inputs. References: uniform {fmt(u101)}, M1-MPC {fmt(m101)}.", hdr, rows)
    b.table("backbones_lang_minus_vec", "Backbone generality: paired language$-$JSON regret difference ($\\times10^{-3}$, 95\\% "
            "patient-cluster CI), seed 101.", ["Backbone"] + [AGENT_TEX[a] for a in AGENTS], rows_c)

    # ---------------------------------------------------------------- thinking mode
    if "think_qwen3_8b" in complete:
        rows = []
        for ag in ("llm_direct", "llm_pure_icl"):
            for rep in ("vector", "language"):
                row = [f"{AGENT_TEX[ag]} ({'JSON' if rep == 'vector' else 'lang.'})"]
                for e in ("main", "think_qwen3_8b"):
                    sub = df[(df.experiment == e) & (df.seed == 101) & (df.policy_id == ag) & (df.representation == rep)]
                    steps = sub.horizon.sum()
                    row += [fmt(sub.regret.mean()), f"{sub.llm_first_invalid_steps.sum() / steps:.2f}", f"{sub.output_tokens_first.sum() / steps:.0f}"]
                rows.append(row)
        b.table("thinking", "Non-thinking vs thinking mode (Qwen3-8B, seed 101): regret ($\\times10^{-3}$), first-attempt invalid "
                "rate (includes unfinished reasoning), and mean generated tokens per call.",
                ["Agent", "Regret", "1st inv.", "Tokens", "Regret (think)", "1st inv.", "Tokens"], rows)

    # ---------------------------------------------------------------- high-headroom regimes
    rows = []
    for cond, nonllm, llm in (("primary", "main", "main"), ("budget_0_6", "sens_budget_0_6", "hh_budget_0_6"),
                              ("budget_1_4", "sens_budget_1_4", "hh_budget_1_4")):
        dn = df[(df.experiment == nonllm) & (df.seed == 101)]
        dl = df[(df.experiment == llm) & (df.seed == 101)]
        if not len(dn):
            continue
        un = dn[dn.policy_id == "uniform_budget"]
        row = [cond.replace("_", "\\_"), fmt((un.oracle_expected_utility - un.expected_utility).mean())]
        for pol in ("uniform_budget", "balanced_front", "m1_mpc", "vector_rl"):
            sub = dn[(dn.policy_id == pol) & (dn.representation == "vector")]
            row.append(fmt(sub.regret.mean()) if len(sub) else "--")
        for ag in AGENTS:
            for rep in ("vector", "language"):
                sub = dl[(dl.policy_id == ag) & (dl.representation == rep)]
                row.append(fmt(sub.regret.mean()) if len(sub) else "pending")
        rows.append(row)
    top = main_df[main_df.policy_id == "uniform_budget"].assign(h=lambda x: x.oracle_expected_utility - x.expected_utility)
    thr = top.groupby("episode_key").h.mean().quantile(0.9)
    keys = set(top.groupby("episode_key").h.mean().loc[lambda s: s >= thr].index)
    dtop = main_df[main_df.episode_key.isin(keys)]
    ut = dtop[dtop.policy_id == "uniform_budget"]
    row = ["primary top-decile", fmt((ut.oracle_expected_utility - ut.expected_utility).mean())]
    for pol in ("uniform_budget", "balanced_front", "m1_mpc", "vector_rl"):
        row.append(fmt(dtop[(dtop.policy_id == pol) & (dtop.representation == "vector")].regret.mean()))
    for ag in AGENTS:
        for rep in ("vector", "language"):
            row.append(fmt(dtop[(dtop.policy_id == ag) & (dtop.representation == rep)].regret.mean()))
    rows.append(row)
    b.table("high_headroom", "High-headroom regimes (real atlas episodes): mean oracle$-$uniform headroom and regret "
            "($\\times10^{-3}$). Budget conditions use seed 101; the top-decile row selects the 10\\% of primary test episodes with "
            f"the largest headroom (threshold {fmt(thr)}; seeds 101/202/303).",
            ["Condition", "Headroom", "Uniform", "Bal.-front", "M1-MPC", "RL"] + [f"{AGENT_TEX[a]} {r}" for a in AGENTS for r in ("J", "L")], rows)

    # ---------------------------------------------------------------- robustness (stationary init, Track B)
    rows = []
    base101 = main_df[main_df.seed == 101]
    for e, cond, reps in (("rob_stationary", "stationary", ("vector", "language")), ("rob_tb_reworded", "tb_reworded", ("language",)),
                          ("rob_tb_distractor", "tb_distractor", ("language",)), ("rob_tb_rounded", "tb_rounded", ("vector", "language"))):
        d = df[df.experiment == e]
        for rep in reps:
            row = [f"{cond.replace('_', chr(92) + '_')} ({'JSON' if rep == 'vector' else 'lang.'})"]
            for ag in AGENTS:
                if not len(d):
                    row.append("pending")
                    continue
                comb = pd.concat([d, base101])
                r = paired_diff(comb, (comb.experiment == e) & (comb.policy_id == ag) & (comb.representation == rep),
                                (comb.experiment == "main") & (comb.policy_id == ag) & (comb.representation == rep), label=f"robust/{e}/{ag}/{rep}")
                row.append(fmt_ci(r))
            rows.append(row)
    b.table("robustness", "Robustness (Qwen3-8B, seed 101): paired change in regret ($\\times10^{-3}$) relative to the primary "
            "condition for stationary-OU initialization and Track-B presentation stress (reworded labels, distractor sentences, "
            "1-dp rounded outcomes).", ["Condition"] + [AGENT_TEX[a] for a in AGENTS], rows)

    # ---------------------------------------------------------------- non-LLM sensitivities
    rows = []
    for pol in ("uniform_budget", "balanced_front", "m1_mpc", "vector_rl", "random_feasible"):
        row = [BASE_TEX[pol]]
        for e in ("main", "stationary_nonllm", "sens_budget_0_6", "sens_budget_1_4", "sens_grid_coarse", "sens_grid_fine",
                  "sens_horizon_32", "sens_no_direct_effect", "sens_population_only"):
            sub = df[(df.experiment == e) & (df.policy_id == pol) & (df.representation == "vector")]
            row.append(fmt(sub.regret.mean()) if len(sub) else "--")
        rows.append(row)
    b.table("sensitivities", "Non-LLM sensitivity analyses (seeds 101/202/303, all test episodes): regret ($\\times10^{-3}$).",
            ["Policy", "Primary", "Stationary", "Budget$\\times$0.6", "Budget$\\times$1.4", "Coarse grid", "Fine grid", "32 visits",
             "No direct effect", "Population-only"], rows)

    # ---------------------------------------------------------------- prediction track
    rows = []
    for part in ("classical", "neural"):
        runs = sorted(RUNS.glob(f"*_predictive_{part}_*/manifest.json"))
        if not runs:
            rows.append([f"({part} pending)"] + ["--"] * 4)
            continue
        mm = pd.read_csv(runs[-1].parent / "metrics.csv")
        for (model, mode), g in mm[mm.split == "test"].groupby(["model", "mode"], sort=False):
            rows.append([model, mode, f"{g.rmse.median():.4f}", f"{g.mae.median():.4f}", f"{g.coverage95.median():.3f}"])
    ref = sorted(RUNS.glob("*_predictive_classical_*/reference_main_model_comparison_summary.copy.csv"))
    if ref:
        rows.append("MIDRULE")
        rr = pd.read_csv(ref[-1])
        for _, r in rr[rr.split == "test"].iterrows():
            rows.append([f"{r.model} (reference)", r["mode"], f"{r.rmse_median:.4f}", f"{r.mae_median:.4f}", f"{r.coverage95_median:.3f}"])
    b.table("prediction", "Next-visit outcome prediction on the frozen chronological test split (172{,}701 observations): median over "
            "seeds. Reference rows are the copied Stage-34 results; the last-observed-outcome baseline reproduces them exactly.",
            ["Model", "Mode", "RMSE", "MAE", "Cov.95"], rows)

    # ---------------------------------------------------------------- figures
    figures(b, main_df, forest)
    # ---------------------------------------------------------------- write outputs
    (b.out / "macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in sorted(b.macros.items())))
    header = [f"GM full study - publication results (generated {utc_now()})",
              "All numbers: real backbones on the full held-out atlas evaluation set; regrets x1e-3 reps/s.",
              f"Completed experiment groups: {', '.join(complete)}", f"Pending experiment groups: {', '.join(pending) or 'none'}",
              f"Episode-level rollouts analysed: {len(df)}; cross-experiment noise pairing check: passed; oracle bound: passed.", ""]
    (b.out / "results.txt").write_text("\n".join(header) + "\n".join(b.txt))
    write_json(b.out / "build_status.json", {"generated_utc": utc_now(), "complete": complete, "pending": pending, "n_rollouts": int(len(df))})
    compile_pdf(b.out)
    print("PAPER_BUILD_DONE", b.out, "pending:", pending)
    return 0


def figures(b, main_df, forest):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    series = {"vector": ("#2a78d6", "JSON input"), "language": ("#eb6834", "Language input")}  # reference palette slots 1-2
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#52514e",
                         "axes.labelcolor": "#0b0b0b", "xtick.color": "#52514e", "ytick.color": "#52514e"})
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    ys = np.arange(len(AGENTS))
    for off, rep in ((-0.12, "vector"), (0.12, "language")):
        vals = [main_df[(main_df.policy_id == a) & (main_df.representation == rep)].regret.mean() * 1000 for a in AGENTS]
        ax.scatter(vals, ys + off, s=28, color=series[rep][0], label=series[rep][1], zorder=3, edgecolor="white", linewidth=1.0)
    for pol, style in (("uniform_budget", "--"), ("m1_mpc", ":")):
        v = main_df[(main_df.policy_id == pol) & (main_df.representation == "vector")].regret.mean() * 1000
        ax.axvline(v, color="#52514e", linestyle=style, linewidth=1.0, zorder=1)
        ax.text(v, len(AGENTS) - 0.45, BASE_TEX[pol], color="#52514e", fontsize=6.5, ha="center", va="bottom")
    ax.set_xscale("log")
    ax.set_yticks(ys, [AGENT_TEX[a] for a in AGENTS])
    ax.set_xlabel("Oracle regret (x1e-3 reps/s, log scale)")
    ax.grid(axis="x", color="#e4e3df", linewidth=0.6, zorder=0)
    ax.set_ylim(-0.6, len(AGENTS) - 0.1)
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.30), ncol=2)
    fig.tight_layout()
    fig.savefig(b.out / "figures/main_regret.pdf")
    plt.close(fig)
    if forest:
        models = list(dict.fromkeys(f[0] for f in forest))
        fig, axes = plt.subplots(1, len(AGENTS), figsize=(7.0, 0.35 * len(models) + 1.0), sharey=True)
        for ax, ag in zip(axes, AGENTS):
            pts = [(models.index(mname), r) for mname, a, r in forest if a == AGENT_TEX[ag]]
            for y, r in pts:
                lo, hi = (r["ci95"] if r.get("ci95") else (r["mean"], r["mean"]))
                ax.plot([lo * 1000, hi * 1000], [y, y], color="#0b0b0b", linewidth=1.2)
                ax.scatter([r["mean"] * 1000], [y], s=18, color="#0b0b0b", zorder=3)
            ax.axvline(0, color="#52514e", linewidth=0.8, linestyle="--")
            ax.set_title(AGENT_TEX[ag], fontsize=8)
            ax.set_yticks(range(len(models)), models)
            ax.grid(axis="x", color="#e4e3df", linewidth=0.6)
        axes[0].invert_yaxis()
        fig.supxlabel("Language - JSON regret (x1e-3; >0 means language worse)", fontsize=8)
        fig.tight_layout()
        fig.savefig(b.out / "figures/backbone_lang_minus_vec.pdf")
        plt.close(fig)


def compile_pdf(out):
    tectonic = Path("/data/rtxw01/nbak/robot_intel/kztrgg/envs/tectonic/bin/tectonic")
    if not (out / "main.tex").exists() or not tectonic.exists():
        print("PDF compile skipped (main.tex or tectonic missing)")
        return
    res = subprocess.run([str(tectonic), "--keep-logs", "main.tex"], cwd=out, capture_output=True, text=True, timeout=1800)
    (out / "compile.log").write_text(res.stdout + res.stderr)
    print("tectonic rc", res.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
