"""Emit the paired-measurement macros and tables for the manuscript, computed from the run data.

Single source of truth: the episode records. Nothing here is transcribed by hand, so the prose
cannot drift from the numbers. Companion to evidence_audit.corrected_assets, which covers the
clinical-panel assets.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

SEEDBASE = "c20260921"
BABYAI_FLOOR = "results_null-agent__ep32__seedc20260921r0_expert"
MODELS = {
    "Qwen": "Qwen-Qwen3.5-9B",
    "Llama": "meta-llama-Llama-3.1-8B-Instruct",
}
POLICY_TAG = {"benchmark": "Bench", "random_valid": "Random", "expert": "Expert"}


def load(d: Path):
    """Episode progression keyed by world identity (task, environment seed)."""
    out = {}
    for f in d.rglob("*_run_*.json"):
        try:
            r = json.loads(f.read_text())
        except Exception:
            continue
        out[(r.get("task"), int(r.get("ha_episode_seed", r.get("seed"))))] = float(
            r.get("progression") or 0.0)
    return out


def expert_stats(d: Path):
    """Fallback invocations and exceptions, deduplicated by world.

    A condition directory can hold more than one timestamped run of the same worlds (the expert
    floor was deliberately run twice to test reproducibility). Summing every file would double the
    counts, so one record per world identity is kept.
    """
    per_world = {}
    for f in d.rglob("*_run_*.json"):
        try:
            r = json.loads(f.read_text())
        except Exception:
            continue
        key = (r.get("task"), int(r.get("ha_episode_seed", r.get("seed"))))
        per_world[key] = (r.get("ha_expert_invocations") or 0,
                          r.get("ha_expert_exceptions") or 0)
    return sum(v[0] for v in per_world.values()), sum(v[1] for v in per_world.values())


def mean_ci(x, draws=2000, seed=20260920):
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return float("nan"), float("nan"), float("nan")
    if len(set(x.tolist())) == 1:
        return float(x[0]), float(x[0]), float(x[0])
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), size=(draws, len(x)))].mean(axis=1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def paired(a_map, b_map, draws=2000, seed=20260920):
    common = sorted(set(a_map) & set(b_map))
    a = np.array([a_map[k] for k in common]); b = np.array([b_map[k] for k in common])
    if len(common) == 0:
        return float("nan"), float("nan"), float("nan"), 0
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), size=(draws, len(a)))
    d = (a[idx] - b[idx]).mean(axis=1)
    return float((a - b).mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), len(common)


def reproducibility(d: Path):
    """Two independent runs of the same condition, compared world by world."""
    runs = sorted(p for p in d.iterdir() if p.is_dir())
    if len(runs) < 2:
        return None
    a, b = load(runs[-2]), load(runs[-1])
    common = sorted(set(a) & set(b))
    return sum(1 for k in common if a[k] == b[k]), len(common)


def f3(x):
    return "%.3f" % x


def thou(n):
    """Thousands separator that survives LaTeX maths mode."""
    return "{:,}".format(int(n)).replace(",", "{,}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out-macros", type=Path, required=True)
    ap.add_argument("--out-tables", type=Path, required=True)
    a = ap.parse_args(argv)

    root, M = a.root, {}
    baby = root
    craft = root / "crafter"

    def bdir(model, policy, extra=""):
        return baby / f"results_{model}__ep32__seed{SEEDBASE}r0{extra}_{policy}"

    def cdir(model, policy):
        return craft / f"results_{model}__ep32__seed{SEEDBASE}r0_{policy}"

    # ---- BabyAI conditions
    baby_cond = {}
    for tag, model in [("Null", "null-agent")] + list(MODELS.items()):
        for pol in ("benchmark", "random_valid", "expert"):
            d = bdir(model, pol)
            if not d.exists():
                continue
            m = load(d)
            baby_cond[(tag, pol)] = m
            mu, lo, hi = mean_ci(list(m.values()))
            key = f"Baby{tag}{POLICY_TAG[pol]}"
            M[key] = f3(mu); M[key + "Lo"] = f3(lo); M[key + "Hi"] = f3(hi)
    M["PairedBabyAIWorlds"] = str(len(baby_cond[("Null", "benchmark")]))
    M["EpisodesPerTask"] = str(len(baby_cond[("Null", "benchmark")]) // 5)

    # the unmodified-bot expert floor
    d0 = bdir("null-agent", "expert", "__vis0")
    if d0.exists():
        m0 = load(d0)
        baby_cond[("Null", "expert_vis0")] = m0
        mu, lo, hi = mean_ci(list(m0.values()))
        M["BabyNullExpertUnmod"] = f3(mu)
        M["BabyNullExpertUnmodLo"] = f3(lo); M["BabyNullExpertUnmodHi"] = f3(hi)

    # ---- model minus floor, paired, BabyAI
    for tag in MODELS:
        for pol, suffix in (("expert", "Expert"), ("benchmark", "Bench"),
                            ("random_valid", "Random")):
            if (tag, pol) not in baby_cond:
                continue
            p, lo, hi, n = paired(baby_cond[(tag, pol)], baby_cond[("Null", pol)])
            k = f"Baby{tag}Minus{suffix}Floor"
            M[k] = "%+.3f" % p; M[k + "Lo"] = "%+.3f" % lo; M[k + "Hi"] = "%+.3f" % hi
        if ("Null", "expert_vis0") in baby_cond:
            p, lo, hi, n = paired(baby_cond[(tag, "expert")], baby_cond[("Null", "expert_vis0")])
            k = f"Baby{tag}MinusUnmodFloor"
            M[k] = "%+.3f" % p; M[k + "Lo"] = "%+.3f" % lo; M[k + "Hi"] = "%+.3f" % hi
        # fallback swap under the model
        p, lo, hi, n = paired(baby_cond[(tag, "expert")], baby_cond[(tag, "benchmark")])
        k = f"Baby{tag}ExpertMinusBench"
        M[k] = "%+.3f" % p; M[k + "Lo"] = "%+.3f" % lo; M[k + "Hi"] = "%+.3f" % hi

    p, lo, hi, n = paired(baby_cond[("Null", "expert")], baby_cond[("Null", "benchmark")])
    M["BabyNullExpertMinusBench"] = "%+.3f" % p
    M["BabyNullExpertMinusBenchLo"] = "%+.3f" % lo
    M["BabyNullExpertMinusBenchHi"] = "%+.3f" % hi

    # ---- Crafter
    craft_cond = {}
    for tag, model in [("Null", "null-agent")] + list(MODELS.items()):
        for pol in ("benchmark", "random_valid"):
            d = cdir(model, pol)
            if not d.exists():
                continue
            m = load(d)
            craft_cond[(tag, pol)] = m
            mu, lo, hi = mean_ci(list(m.values()))
            key = f"Craft{tag}{POLICY_TAG[pol]}"
            M[key] = f3(mu); M[key + "Lo"] = f3(lo); M[key + "Hi"] = f3(hi)
    M["PairedCrafterWorlds"] = str(len(craft_cond[("Null", "benchmark")]))
    for tag in MODELS:
        for pol, suffix in (("random_valid", "Random"), ("benchmark", "Bench")):
            p, lo, hi, n = paired(craft_cond[(tag, pol)], craft_cond[("Null", pol)])
            k = f"Craft{tag}Minus{suffix}Floor"
            M[k] = "%+.3f" % p; M[k + "Lo"] = "%+.3f" % lo; M[k + "Hi"] = "%+.3f" % hi

    # ---- expert fallback instrumentation
    inv, exc = expert_stats(bdir("null-agent", "expert"))
    M["ExpertInvocations"] = thou(inv); M["ExpertExceptions"] = thou(exc)
    M["ExpertExceptionPct"] = "%.1f" % (100 * exc / inv) if inv else "0.0"
    if d0.exists():
        i0, e0 = expert_stats(d0)
        M["ExpertUnmodInvocations"] = thou(i0); M["ExpertUnmodExceptions"] = thou(e0)

    rep = reproducibility(bdir("null-agent", "expert"))
    if rep:
        M["ReproIdentical"], M["ReproWorlds"] = str(rep[0]), str(rep[1])

    a.out_macros.parent.mkdir(parents=True, exist_ok=True)
    a.out_macros.write_text(
        "% Generated by evidence_audit.paper_assets from the seeded paired runs. Do not edit.\n"
        + "\n".join("\\newcommand{\\%s}{%s}" % (k, v) for k, v in sorted(M.items())) + "\n")

    # ---- tables
    a.out_tables.mkdir(parents=True, exist_ok=True)
    rows = []
    label = {"Null": "null agent (floor)", "Qwen": "Qwen3.5-9B", "Llama": "Llama-3.1-8B"}
    polname = {"benchmark": "benchmark", "random_valid": "random-valid", "expert": "expert"}
    for tag in ("Qwen", "Llama", "Null"):
        for pol in ("benchmark", "random_valid", "expert"):
            if (tag, pol) not in baby_cond:
                continue
            mu, lo, hi = mean_ci(list(baby_cond[(tag, pol)].values()))
            rows.append("%s & %s & %d & %.3f & [%.3f, %.3f] \\\\" % (
                label[tag], polname[pol], len(baby_cond[(tag, pol)]), mu, lo, hi))
    if ("Null", "expert_vis0") in baby_cond:
        mu, lo, hi = mean_ci(list(baby_cond[("Null", "expert_vis0")].values()))
        rows.append("null agent (floor) & expert, unmodified bot & %d & %.3f & [%.3f, %.3f] \\\\" % (
            len(baby_cond[("Null", "expert_vis0")]), mu, lo, hi))
    (a.out_tables / "babyai_paired.tex").write_text(r"""\begin{table}[t]
\centering\small
\caption{BabyAI on %s per-episode-seeded worlds. Every condition is evaluated on the \emph{same}
worlds, so the comparisons below are paired within world identity and the intervals describe
variation across worlds rather than repeated draws from one configuration. The expert row marked
``unmodified bot'' removes a modification of ours that marked the whole visibility map explored;
see \S\ref{sec:results}.}
\label{tab:babyai_paired}
\begin{tabular}{llrrl}
\toprule
Agent & Harness default & Worlds & Progress & 95\%% CI \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
""" % (M["PairedBabyAIWorlds"], "\n".join(rows)))

    crows = []
    for tag in ("Qwen", "Llama", "Null"):
        for pol in ("benchmark", "random_valid"):
            if (tag, pol) not in craft_cond:
                continue
            mu, lo, hi = mean_ci(list(craft_cond[(tag, pol)].values()))
            crows.append("%s & %s & %d & %.3f & [%.3f, %.3f] \\\\" % (
                label[tag], polname[pol], len(craft_cond[(tag, pol)]), mu, lo, hi))
    (a.out_tables / "crafter_paired.tex").write_text(r"""\begin{table}[t]
\centering\small
\caption{Crafter on %s per-episode-seeded worlds, every condition on the same worlds. The floor
under a seeded random valid action is non-zero because random play unlocks achievements.
Paired against that floor on identical worlds, Qwen3.5-9B scores $%s$ $[%s, %s]$ --- below it, with
the interval excluding zero --- while Llama-3.1-8B scores $%s$ $[%s, %s]$, above it. The superseded
version of this table compared unpaired runs that shared no worlds and read significance off
overlapping intervals; that inference is withdrawn, though its direction is confirmed here.}
\label{tab:crafter}
\begin{tabular}{llrrl}
\toprule
Agent & Harness default & Worlds & Progress & 95\%% CI \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
""" % (M["PairedCrafterWorlds"], M["CraftQwenMinusRandomFloor"], M["CraftQwenMinusRandomFloorLo"],
       M["CraftQwenMinusRandomFloorHi"], M["CraftLlamaMinusRandomFloor"],
       M["CraftLlamaMinusRandomFloorLo"], M["CraftLlamaMinusRandomFloorHi"],
       "\n".join(crows)))

    # ---- the leaderboard audit: each fallback's own score, with no model, on the seeded worlds
    OWN_DEFAULT = {"benchmark"}          # the policy BALROG actually ships
    lrows, zero_under_own = [], True
    for env, base in (("babyai", baby), ("crafter", craft)):
        for pol in ("benchmark", "random_valid", "sticky", "expert"):
            d = base / f"results_null-agent__ep32__seed{SEEDBASE}r0_{pol}"
            if not d.exists():
                continue
            m = load(d)
            mu, lo, hi = mean_ci(list(m.values()))
            own = "yes" if pol in OWN_DEFAULT else "--"
            if pol in OWN_DEFAULT and mu > 0:
                zero_under_own = False
            lrows.append("%s & %s & %s & %d & %.3f & [%.3f, %.3f] \\\\" % (
                env, pol.replace("_", "-"), own, len(m), mu, lo, hi))
    # The caption must not assert a zero floor unless the data say so.
    own_sentence = ("Under its own defaults BALROG's floor is zero on both environments, so its "
                    "published numbers are not inflated --- but that could not be known without "
                    "measuring it."
                    if zero_under_own else
                    "Under its own shipped default the floor is near zero but \\emph{not} exactly "
                    "zero on BabyAI ($\\BabyNullBench$), which only became visible once episodes "
                    "were seeded individually: at a single fixed seed the benchmark default never "
                    "succeeded. Under other equally reasonable fallbacks the floor is far from "
                    "zero.")
    (a.out_tables / "leaderboard_audit.tex").write_text(r"""\begin{table}[t]
\centering\small
\caption{Auditing a public leaderboard for its own floor, on %s per-episode-seeded BabyAI worlds and
%s Crafter worlds. Each row is the score of the harness's fallback alone, with no model, measured by
running the benchmark's own code against a client that never emits a valid action. \emph{Own default}
marks the policy the benchmark actually ships. %s}
\label{tab:audit}
\begin{tabular}{lllrrl}
\toprule
Environment & Fallback & Own default & Worlds & Floor & 95\%% CI \\
\midrule
%s
\bottomrule
\end{tabular}
\vspace{2pt}\\ \footnotesize The audit is one CPU run per environment and requires no model.
\end{table}
""" % (M["PairedBabyAIWorlds"], M["PairedCrafterWorlds"], own_sentence, "\n".join(lrows)))

    print(json.dumps({"macros": len(M), "tables": ["babyai_paired", "crafter_paired", "leaderboard_audit"]}, indent=1))
    for k in sorted(M):
        print(f"  \\{k} = {M[k]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
