"""Generate corrected manuscript assets from the audit outputs.

Writes into the audit's own staging directory. Existing `paper2/` assets are replaced only after
these are produced, and the superseded reports are preserved.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path


def rows(p):
    with open(p) as fh:
        return list(csv.DictReader(fh))



def replication_unit(run_root: Path):
    """Episode files vs distinct environment configurations, READ FROM THE EPISODE RECORDS.

    A configuration is (task, environment seed). Under a single fixed seed every episode of a task
    is the same world, so the episode files are repeats and the effective sample size is the number
    of distinct configurations, not the number of files.

    These numbers are computed, never hardcoded. The superseded version of this module asserted 8
    distinct Crafter worlds; that figure came from grouping trajectory rows by their Observation
    text, and BALROG records Observation AFTER the step, so it counted distinct post-first-action
    texts rather than distinct worlds. The environment seed the harness recorded is the authority,
    and by it the 50-episode Crafter floor is one world repeated 50 times.
    """
    out = {}
    for d in sorted(Path(run_root).rglob("results_*")):
        if not d.is_dir():
            continue
        env = "crafter" if "crafter" in str(d) else "babyai"
        counts = defaultdict(int)
        progs = defaultdict(list)
        for f in d.rglob("*_run_*.json"):
            try:
                r = json.loads(f.read_text())
            except Exception:
                continue
            seed = r.get("ha_episode_seed", r.get("seed"))
            counts[(r.get("task"), seed)] += 1
            progs[(r.get("task"), seed)].append(float(r.get("progression") or 0.0))
        if counts:
            out[(env, d.name)] = {
                "files": sum(counts.values()), "distinct": len(counts),
                "max_repeat": max(counts.values()),
                "world_means": [statistics.mean(v) for v in progs.values()],
            }
    return out


def _pick(rep, env, *, seeded, prefer):
    """The run that best represents one environment's replication unit."""
    cands = [(k, v) for k, v in rep.items()
             if k[0] == env and (("__seed" in k[1]) == seeded) and prefer in k[1]]
    if not cands:
        cands = [(k, v) for k, v in rep.items()
                 if k[0] == env and (("__seed" in k[1]) == seeded)]
    return max(cands, key=lambda kv: kv[1]["files"]) if cands else None

def build(audit_dir: Path, balrog_summary: Path, out: Path, run_root: Path):
    out.mkdir(parents=True, exist_ok=True)
    macros, tables = {}, {}

    # --- actual-default rank flips, replacing the retired inversion proportion -------------
    fs = json.loads((audit_dir / "rank_flip_summary.json").read_text())
    flips = rows(audit_dir / "rank_flip_observed.csv")
    by_cond = defaultdict(lambda: [0, 0, 0])
    for r in flips:
        c = by_cond[r["condition"]]
        c[0] += 1; c[1] += int(r["observed_flip"]); c[2] += int(r["uncertainty_qualified_flip"])
    macros.update({
        "FlipRows": str(fs["contrast_rows"]),
        "FlipObserved": str(fs["rows_with_observed_flip"]),
        "FlipObservedPct": "%.1f" % (100 * fs["rows_with_observed_flip"] / fs["contrast_rows"]),
        "FlipQualified": str(fs["rows_with_uncertainty_qualified_flip"]),
        "FlipQualifiedPct": "%.1f" % (100 * fs["rows_with_uncertainty_qualified_flip"]
                                      / fs["contrast_rows"]),
        "FlipPanelRecords": str(fs["panel"]["records"]),
        "FlipPanelPatients": str(fs["panel"]["patient_clusters"]),
    })
    body = "\n".join(
        "%s & %d & %d & %d \\\\" % (c.replace("_", "-"), v[0], v[1], v[2])
        for c, v in sorted(by_cond.items()))
    tables["flips_observed"] = r"""\begin{table}[t]
\centering\small
\caption{Fallback-dependent order changes measured on the \emph{actually implemented} defaults.
Each row of the underlying file is one (interface, agent, view, model pair, default pair) contrast;
the state panel and the stored model outputs are held fixed and only the substituted action
changes. \emph{Qualified} counts contrasts whose paired patient-cluster bootstrap disagrees in sign
in at least 95\%% of replicates. Contrasts overlap in models, records and patients and are
\textbf{not} independent replications. Panel: %s records from %s patients.}
\label{tab:flips}
\begin{tabular}{lrrr}
\toprule
Interface & Contrasts & Observed change & Qualified \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
""" % (macros["FlipPanelRecords"], macros["FlipPanelPatients"], body)

    # --- cross-interface rank agreement, replacing "ranking recovery" ----------------------
    ag = rows(audit_dir / "selection_and_rank_agreement.csv")
    excl = sum(int(r["difference_excludes_zero"]) for r in ag)
    neg = sum(1 for r in ag if float(r["difference_point"]) < 0)
    macros.update({"AgreeCells": str(len(ag)), "AgreeExcludingZero": str(excl),
                   "AgreeNegative": str(neg)})
    ab = "\n".join(
        "%s & %s & %s & %s & %+.3f & %+.3f & %+.3f & [%+.3f, %+.3f] \\\\" % (
            r["agent"].replace("_", "-"), r["view"], r["default"], r["effective_models"],
            float(r["tau_b_raw_measured"]), float(r["tau_b_valid_only"]),
            float(r["difference_point"]), float(r["difference_ci_lo"]), float(r["difference_ci_hi"]))
        for r in ag)
    tables["rank_agreement"] = r"""\begin{table}[t]
\centering\small
\caption{Cross-interface rank agreement. The enum-constrained interface drives the valid rate to
one, so the ranking it produces involves no substitution; we ask how well each candidate score
computed on the \emph{substituting} interface agrees with it. This is agreement between two
interfaces, \textbf{not} recovery of an unconstrained policy's true ranking. Tie-aware Kendall
$\tau_b$; differences bootstrapped over patient clusters with the model alignment preserved. Of
%s cells, %s have a difference interval excluding zero and %s have a negative point difference.}
\label{tab:agreement}
\begin{tabular}{lllrrrrl}
\toprule
Agent & View & Default & Models & $\tau_b$ raw & $\tau_b$ valid-only & Difference & 95\%% CI \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
""" % (macros["AgreeCells"], macros["AgreeExcludingZero"], macros["AgreeNegative"], ab)

    # --- coverage, making the selection problem visible ------------------------------------
    cov = [r for r in rows(audit_dir / "coverage_by_model.csv")
           if r["condition"] == "nolist_free" and r["agent"] == "direct" and r["view"] == "json"]
    cov.sort(key=lambda r: float(r["valid_rate"]))
    cb = "\n".join(
        "%s & %s/%s & %.3f & %s \\\\" % (
            r["model_id"].split("/")[-1].replace("_", "-"), r["valid_records"], r["records"],
            float(r["valid_rate"]),
            ("%.4f" % float(r["valid_only_regret"])) if r["valid_only_regret"] != "NA" else "NA")
        for r in cov)
    macros["CoverageMin"] = "%s/%s" % (cov[1]["valid_records"], cov[1]["records"])
    tables["coverage"] = r"""\begin{table}[t]
\centering\small
\caption{Coverage of the valid-only score (no feasible list, direct agent, JSON view). The
valid-only regret is a conditional mean over the subset each model selects for itself, so it is not
comparable across models without these counts. Phi-4 parses nothing here and therefore has
\textbf{no} valid-only score; it is reported as NA rather than as a perfect zero.}
\label{tab:coverage}
\begin{tabular}{lrrl}
\toprule
Model & Valid records & Valid rate & Valid-only regret \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
""" % cb

    # --- public-environment replication unit, COMPUTED from the episode records -------------
    rep = replication_unit(run_root)
    picks = {
        ("babyai", False): _pick(rep, "babyai", seeded=False, prefer="__ep40"),
        ("crafter", False): _pick(rep, "crafter", seeded=False, prefer="__ep50"),
        ("babyai", True): _pick(rep, "babyai", seeded=True, prefer="null-agent"),
        ("crafter", True): _pick(rep, "crafter", seeded=True, prefer="null-agent"),
    }
    rows_tex, seen = [], {}
    for (env, seeded), pick in picks.items():
        if pick is None:
            continue
        (_, name), v = pick
        label = (("%s (fixed seed)" if not seeded else "%s (per-episode seeds)")
                 % {"babyai": "BabyAI", "crafter": "Crafter"}.get(env, env.capitalize()))
        rows_tex.append("%s & %d & %d & %d & %d \\\\" % (
            label, v["files"], v["distinct"], v["max_repeat"], v["distinct"]))
        seen[(env, seeded)] = v
        tag = env.capitalize() + ("Seeded" if seeded else "Fixed")
        macros[tag + "Files"] = str(v["files"])
        macros[tag + "Distinct"] = str(v["distinct"])
        macros[tag + "MaxRepeat"] = str(v["max_repeat"])

    # Across-world dispersion is reportable only where there is more than one world.
    cf = seen.get(("crafter", True))
    if cf and cf["distinct"] > 1:
        wm = cf["world_means"]
        macros["CrafterFloorWorldMean"] = "%.3f" % statistics.mean(wm)
        macros["CrafterFloorWorldSd"] = "%.3f" % (statistics.stdev(wm) if len(wm) > 1 else 0.0)
        macros["CrafterFloorWorlds"] = str(len(wm))

    tables["replication_unit"] = r"""\begin{table}[t]
\centering\small
\caption{What an ``episode'' is in these public-environment runs, counted from the environment seed
each episode record carries. In the original runs a single fixed seed was used throughout, so every
episode of a task family is the same world and the episode files are repeats: intervals computed
over episode files are pseudo-replicated by the repeat factor and the effective sample size is the
number of distinct configurations. The re-run conditions assign a per-episode seed, which makes the
effective sample size equal to the number of episodes. All figures are computed from the episode
records by \texttt{evidence\_audit.corrected\_assets}; none is hardcoded.}
\label{tab:replication}
\begin{tabular}{lrrrl}
\toprule
Environment & Episode files & Distinct configurations & Max repeats & Effective $n$ \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
""" % "\n".join(rows_tex)

    for name, tex in tables.items():
        (out / f"{name}.tex").write_text(tex)
    (out / "macros_corrected.tex").write_text(
        "% Generated by evidence_audit.corrected_assets from the audit result files.\n" +
        "\n".join("\\newcommand{\\%s}{%s}" % (k, v) for k, v in sorted(macros.items())) + "\n")
    print(json.dumps({"tables": sorted(tables), "macros": len(macros)}, indent=1))
    return macros


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit-dir", type=Path, required=True)
    ap.add_argument("--balrog-summary", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--run-root", type=Path, required=True,
                    help="directory of results_* run folders; replication counts are read from it")
    a = ap.parse_args(argv)
    build(a.audit_dir, a.balrog_summary, a.out, a.run_root)


if __name__ == "__main__":
    main()
