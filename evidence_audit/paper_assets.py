"""Generate the public-environment macros, tables and figure from validated inputs.

Lineage is explicit. Every condition -- floors and models alike -- comes from the corrected
harness: fallback RNG v2 with episode identity bound at environment construction, and the Crafter
seed actually delivered to the environment. Each model condition was run twice on identical worlds,
and both runs enter the interval as replicates, so live-pipeline run-to-run variation is measured
rather than assumed to be zero.

A frozen expected-world manifest and complete endpoint validation are mandatory before writing
any manuscript asset. Historical source files remain reproducible through their pinned revisions.
"""

from __future__ import annotations

import argparse
import json

# Runnable both as a script and as a module: the repo root must be importable either way.
import os as _os
import sys as _sys
from collections import defaultdict
from pathlib import Path

import numpy as np

_sys.path.insert(0, _os.environ.get("ARB_REPO", str(Path(__file__).resolve().parents[1])))
from evidence_audit.paired_inference import two_stage  # noqa: E402

SEEDBASE = "c20260921"
FLOOR_TAG = f"__ep32__seed{SEEDBASE}r0__rngv2__cfix"  # BabyAI: 32 per task = 160 worlds
# Crafter has one task, and the preregistered size is 128 episodes. Using the 32-episode
# Crafter floor here silently compared a 128-world model condition against a 32-world floor,
# giving the wrong denominator and the wrong floor. The sizes must match by construction.
CRAFT_FLOOR_TAG = f"__ep128__seed{SEEDBASE}r0__rngv2__cfix"
MODEL_TAG = FLOOR_TAG  # corrected harness, same as floors
REPLICATE_SUFFIXES = ("", "__rep1")  # two runs on identical worlds
DRAWS, BOOT_SEED = 2000, 20260920
MODELS = {"Qwen": "Qwen-Qwen3.5-9B", "Llama": "meta-llama-Llama-3.1-8B-Instruct"}
POL = {"benchmark": "Bench", "random_valid": "Random", "expert": "Expert"}
# Internal keys are identifiers; table cells carry the recognisable name.
ENV_DISPLAY = {"babyai": "BabyAI", "crafter": "Crafter"}


from evidence_audit.public_panel import (  # noqa: E402
    PanelInvalid,
    PublicStudy,
    require_identity_match,
)


def matched_keys(reference, *panels):
    """Never silently intersect panels, including secondary manuscript contrasts."""
    if not reference:
        raise PanelInvalid("empty manuscript reference panel")
    for panel in panels:
        require_identity_match("manuscript contrast", panel, reference, len(reference))
    return sorted(reference)


def expert_stats(panel):
    """Read instrumentation only from the already validated, unique-world panel."""
    invocations = exceptions = 0
    for value in panel.values():
        meta = value["metadata"]
        counts = [meta.get(k) for k in ("ha_expert_invocations", "ha_expert_exceptions")]
        if any(type(n) is not int or n < 0 for n in counts) or counts[1] > counts[0]:
            raise PanelInvalid("missing or invalid expert instrumentation; absent is not zero")
        invocations += counts[0]
        exceptions += counts[1]
    return invocations, exceptions


def _groups(tasks, stratify):
    g = defaultdict(list)
    for i, t in enumerate(tasks):
        g[t if stratify else "_all"].append(i)
    return [np.array(v) for v in g.values()]


def mean_ci(vals, tasks, stratify):
    v = np.asarray(vals, float)
    if len(v) == 0:
        return (float("nan"),) * 3
    if len(set(v.tolist())) == 1:
        return float(v[0]), float(v[0]), float(v[0])
    gs = _groups(tasks, stratify)
    rng = np.random.default_rng(BOOT_SEED)
    d = np.array(
        [
            v[np.concatenate([g[rng.integers(0, len(g), len(g))] for g in gs])].mean()
            for _ in range(DRAWS)
        ]
    )
    return float(v.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def paired_ci(a_reps, b, tasks, stratify):
    """a_reps: (R, N) nominally identical replicates; b: (N,). Resamples worlds and replicates."""
    a_reps = np.atleast_2d(a_reps)
    R, N = a_reps.shape
    point = float(a_reps.mean(axis=0).mean() - b.mean())
    if N == 0:
        return point, float("nan"), float("nan")
    gs = _groups(tasks, stratify)
    rng = np.random.default_rng(BOOT_SEED)
    d = np.empty(DRAWS)
    for i in range(DRAWS):
        take = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in gs])
        pick = rng.integers(0, R, len(take))
        d[i] = (a_reps[pick, take] - b[take]).mean()
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def f3(x):
    return "%.3f" % x


def record_interval(lineage, name, point, low, high):
    """Keep numerical evidence before display rounding; do not change estimators."""
    values = [float(point), float(low), float(high)]
    if not all(np.isfinite(v) for v in values) or values[1] > values[2]:
        raise ValueError("Invalid interval lineage")
    target = lineage.setdefault("unrounded_macro_values", {})
    for suffix, value in zip(("", "Lo", "Hi"), values):
        target[name + suffix] = value


def thou(n):
    return "{:,}".format(int(n)).replace(",", "{,}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out-macros", type=Path, required=True)
    ap.add_argument("--out-tables", type=Path, required=True)
    ap.add_argument("--lineage", type=Path, required=True)
    ap.add_argument("--panel-manifest", type=Path, required=True)
    a = ap.parse_args(argv)
    study = PublicStudy(a.root, a.panel_manifest)
    load = study.load
    # Preflight endpoint completeness before any manuscript output can be written.
    from evidence_audit.endpoints_v2 import MODELS as EP_MODELS
    from evidence_audit.endpoints_v2 import TAG, floor_replicates
    from evidence_audit.public_panel import require_identity_match

    for env, base, count, pol in (
        ("babyai", a.root, 32, "expert"),
        ("crafter", a.root / "crafter", 128, "random_valid"),
    ):
        floor = load(base / f"results_null-agent__ep{count}{TAG}_{pol}")
        expected = count * (5 if env == "babyai" else 1)
        require_identity_match(env, floor, None, expected)
        for model in EP_MODELS.values():
            for suffix in REPLICATE_SUFFIXES:
                panel = load(base / f"results_{model}__ep{count}{TAG}{suffix}_{pol}")
                require_identity_match(env, panel, floor, expected)
        floor_replicates(
            base,
            count,
            TAG,
            pol,
            sorted(floor),
            loader=load,
            expected_replicates=5 if env == "crafter" else 1,
        )
    baby, craft = a.root, a.root / "crafter"
    M, lineage = (
        {},
        {
            "validation": study.receipt(),
            "floors": {},
            "models": {},
            "withdrawn": [],
            "uncertainty_scope": {
                "headline_contrasts": "historical two_stage; not calibration-certified",
                "babyai_descriptive_means": "first observed model run; task-stratified world bootstrap",
                "crafter_model_descriptive_means": "pooled observed run/world rows; historical descriptive intervals",
                "general_run_population_coverage": "not established",
                "babyai_floor_realisations": 1,
            },
        },
    )

    # ---------------- floors, corrected harness
    baby_floor, craft_floor = {}, {}
    for pol in ("benchmark", "random_valid", "sticky", "expert"):
        d = baby / f"results_null-agent{FLOOR_TAG}_{pol}"
        m = load(d)
        if m:
            baby_floor[pol] = m
            mu, lo, hi = mean_ci(
                [v["progression"] for v in m.values()], [v["task"] for v in m.values()], True
            )
            k = f"BabyNull{POL.get(pol, pol.capitalize())}"
            M[k], M[k + "Lo"], M[k + "Hi"] = f3(mu), f3(lo), f3(hi)
            record_interval(lineage, k, mu, lo, hi)
            lineage["floors"][f"babyai/{pol}"] = {
                "dir": str(d.relative_to(a.root)),
                "worlds": len(m),
                "mean": mu,
            }
    for pol in ("benchmark", "random_valid", "sticky"):
        d = craft / f"results_null-agent{CRAFT_FLOOR_TAG}_{pol}"
        m = load(d)
        if m:
            craft_floor[pol] = m
            mu, lo, hi = mean_ci(
                [v["progression"] for v in m.values()], [v["task"] for v in m.values()], False
            )
            k = f"CraftNull{POL.get(pol, pol.capitalize())}"
            M[k], M[k + "Lo"], M[k + "Hi"] = f3(mu), f3(lo), f3(hi)
            record_interval(lineage, k, mu, lo, hi)
            lineage["floors"][f"crafter/{pol}"] = {
                "dir": str(d.relative_to(a.root)),
                "episodes": len(m),
                "mean": mu,
            }
    M["PairedBabyAIWorlds"] = str(len(baby_floor.get("expert", {})))
    M["PairedCrafterWorlds"] = str(len(craft_floor.get("random_valid", {})))
    M["EpisodesPerTask"] = str(len(baby_floor.get("expert", {})) // 5 or 32)

    # ---------------- BabyAI model conditions (benchmark/expert unaffected by the RNG defect)
    baby_model, baby_reps = {}, {}
    for tag, model in MODELS.items():
        for pol in ("benchmark", "random_valid", "expert"):
            runs = [
                load(baby / f"results_{model}{MODEL_TAG}{sfx}_{pol}") for sfx in REPLICATE_SUFFIXES
            ]
            runs = [r for r in runs if r]
            if not runs:
                continue
            baby_reps[(tag, pol)] = runs
            m = runs[0]
            baby_model[(tag, pol)] = m
            mu, lo, hi = mean_ci(
                [v["progression"] for v in m.values()], [v["task"] for v in m.values()], True
            )
            k = f"Baby{tag}{POL[pol]}"
            M[k], M[k + "Lo"], M[k + "Hi"] = f3(mu), f3(lo), f3(hi)
            record_interval(lineage, k, mu, lo, hi)
            M[f"Baby{tag}{POL[pol]}Subs"] = thou(sum(v["subs"] for v in m.values()))
            lineage["models"][f"babyai/{model}/{pol}"] = {
                "worlds": len(m),
                "mean": mu,
                "substitutions": sum(v["subs"] for v in m.values()),
            }

    # model - expert floor, stratified, with replicate resampling where replicates exist
    ef = baby_floor.get("expert", {})
    for tag in MODELS:
        # Prospective replicates: the same condition run twice on identical worlds. This is the
        # right replicate set regardless of substitution count, unlike the retrospective use of
        # different fallback conditions as stand-ins.
        usable = baby_reps.get((tag, "expert"), [])
        if not usable or not ef:
            continue
        common = matched_keys(ef, *usable)
        tasks = [ef[k]["task"] for k in common]
        subs = sum(sum(r[k]["subs"] for k in common) for r in usable)
        A = np.array([[r[k]["progression"] for k in common] for r in usable])
        # One floor realisation: intervals are conditional on that observed floor.
        # Agreement on a second submission does not identify population run variance.
        B = np.array([[ef[k]["progression"] for k in common]])
        p, lo, hi, _info = two_stage(A, B, tasks, stratify=True)
        k = f"Baby{tag}MinusExpertFloor"
        M[k], M[k + "Lo"], M[k + "Hi"] = "%+.3f" % p, "%+.3f" % lo, "%+.3f" % hi
        record_interval(lineage, k, p, lo, hi)
        M[f"Baby{tag}Replicates"] = str(len(usable))
        lineage["models"][f"babyai/{MODELS[tag]}/minus_expert_floor"] = {
            "paired_worlds": len(common),
            "replicates": len(usable),
            "replicate_kind": "same condition, identical worlds, two runs",
            "point": p,
            "ci95": [lo, hi],
            "model_substitutions_total": int(subs),
            "fallback_executed": bool(subs),
        }

    # ---------------- expert-fallback instrumentation, and the unmodified-bot variant
    inv, exc = expert_stats(baby_floor["expert"])
    if inv:
        M["ExpertInvocations"], M["ExpertExceptions"] = thou(inv), thou(exc)
        M["ExpertExceptionPct"] = "%.1f" % (100 * exc / inv)
        lineage["floors"]["babyai/expert_instrumentation"] = {"invocations": inv, "exceptions": exc}

    VIS0_TAG = f"__ep32__seed{SEEDBASE}r0"  # pre-fix tag; expert never uses the fallback RNG
    vis0 = load(baby / f"results_null-agent{VIS0_TAG}__vis0_expert")
    if vis0:
        mu, lo, hi = mean_ci(
            [v["progression"] for v in vis0.values()], [v["task"] for v in vis0.values()], True
        )
        M["BabyNullExpertUnmod"] = f3(mu)
        M["BabyNullExpertUnmodLo"], M["BabyNullExpertUnmodHi"] = f3(lo), f3(hi)
        record_interval(lineage, "BabyNullExpertUnmod", mu, lo, hi)
        i0, e0 = expert_stats(vis0)
        M["ExpertUnmodInvocations"], M["ExpertUnmodExceptions"] = thou(i0), thou(e0)
        lineage["floors"]["babyai/expert_unmodified_bot"] = {
            "worlds": len(vis0),
            "mean": mu,
            "invocations": i0,
            "exceptions": e0,
        }

    # ---------------- null-policy reproducibility across two independent job submissions
    a_run = load(baby / f"results_null-agent__ep32__seed{SEEDBASE}r0_expert")
    b_run = baby_floor.get("expert", {})
    if a_run and b_run:
        common = matched_keys(a_run, b_run)
        same = sum(1 for k in common if a_run[k]["progression"] == b_run[k]["progression"])
        M["ReproIdentical"], M["ReproWorlds"] = str(same), str(len(common))
    # Live-pipeline reproducibility, measured prospectively on identical worlds.
    for tag in MODELS:
        runs = baby_reps.get((tag, "expert"), [])
        if len(runs) == 2:
            keys = matched_keys(runs[0], runs[1])
            same_p = sum(1 for k in keys if runs[0][k]["progression"] == runs[1][k]["progression"])
            with_acts = [k for k in keys if runs[0][k].get("actions") and runs[1][k].get("actions")]
            same_a = sum(1 for k in with_acts if runs[0][k]["actions"] == runs[1][k]["actions"])
            M[f"Live{tag}ReproProg"] = str(same_p)
            M[f"Live{tag}ReproWorlds"] = str(len(keys))
            M[f"Live{tag}DisagreeProg"] = str(len(keys) - same_p)
            M[f"Live{tag}DisagreeActions"] = str(len(with_acts) - same_a)
            M[f"Live{tag}ActionWorlds"] = str(len(with_acts))
        lineage["floors"]["babyai/null_policy_reproducibility"] = {
            "identical": same,
            "worlds": len(common),
            "note": "two independent submissions of the expert floor, different jobs and hosts; "
            "this is a null-policy statement and does not extend to the live pipeline",
        }

    # ---------------- Crafter model conditions, now measurable on the corrected harness
    # These macros were deliberately withheld while the Crafter conditions were unpaired, so that a
    # stale reference would fail the build. They are emitted now because the underlying defect is
    # fixed and the conditions were re-measured prospectively at the preregistered size.
    craft_model, craft_reps = {}, {}
    for tag, model in MODELS.items():
        for pol in ("benchmark", "random_valid"):
            runs = [
                load(craft / f"results_{model}__ep128__seed{SEEDBASE}r0__rngv2__cfix{sfx}_{pol}")
                for sfx in REPLICATE_SUFFIXES
            ]
            runs = [r for r in runs if len(r) == 128]
            if not runs:
                continue
            craft_reps[(tag, pol)] = runs
            craft_model[(tag, pol)] = runs[0]
            allv = [v["progression"] for r in runs for v in r.values()]
            mu, lo, hi = mean_ci(allv, [v["task"] for r in runs for v in r.values()], False)
            k = f"Craft{tag}{POL[pol]}"
            M[k], M[k + "Lo"], M[k + "Hi"] = f3(mu), f3(lo), f3(hi)
            record_interval(lineage, k, mu, lo, hi)
            M[f"Craft{tag}{POL[pol]}Subs"] = thou(sum(v["subs"] for r in runs for v in r.values()))

    # Floor replicates, so the interval can carry floor variance instead of assuming it is zero.
    floor_runs = [craft_floor.get("random_valid", {})]
    for i in (1, 2, 3, 4):
        extra = load(
            craft / f"results_null-agent__ep128__seed{SEEDBASE}r0__rngv2__cfix__fr{i}_random_valid"
        )
        if len(extra) == 128:
            floor_runs.append(extra)
    floor_runs = [f for f in floor_runs if f]
    rf = floor_runs[0] if floor_runs else {}
    M["CraftFloorReplicates"] = str(len(floor_runs))
    for tag in MODELS:
        usable = craft_reps.get((tag, "random_valid"), [])
        if not usable or not rf:
            continue
        common = matched_keys(rf, *usable, *floor_runs)
        A = np.array([[r[k]["progression"] for k in common] for r in usable])
        B = np.array(
            [[f[k]["progression"] for k in common] for f in floor_runs if set(common) <= set(f)]
        )
        pnt, lo, hi, _info = two_stage(A, B, [rf[k]["task"] for k in common], stratify=False)
        k = f"Craft{tag}MinusRandomFloor"
        M[k], M[k + "Lo"], M[k + "Hi"] = "%+.3f" % pnt, "%+.3f" % lo, "%+.3f" % hi
        record_interval(lineage, k, pnt, lo, hi)
        M[f"Craft{tag}Replicates"] = str(len(usable))
        lineage["models"][f"crafter/{MODELS[tag]}/minus_random_valid_floor"] = {
            "paired_worlds": len(common),
            "replicates": len(usable),
            "replicate_kind": "same condition, identical worlds, two runs",
            "point": pnt,
            "ci95": [lo, hi],
            "model_substitutions_total": int(sum(r[k]["subs"] for r in usable for k in common)),
            "harness": "fallback RNG v2, configured seed delivered to crafter.Env",
        }
    M["PairedCrafterWorldsModel"] = str(len(rf))

    lineage["withdrawn"] = [
        "The PRE-CORRECTION Crafter model-versus-floor contrasts remain withdrawn: those "
        "conditions never shared worlds, because crafter.Env was constructed without a seed. They "
        "are not restated, and the figures reported now come from the re-measurement on the "
        "corrected harness, not from those runs.",
        "Crafter trajectories still do not reproduce within a world (identity-hashed set "
        "iteration in the environment's dynamics); the pairing that the contrast needs is at "
        "reset, which the seed fix does establish, and run-to-run variation is carried in the "
        "interval by resampling replicates.",
    ]

    a.out_macros.parent.mkdir(parents=True, exist_ok=True)
    a.out_macros.write_text(
        "% Generated by evidence_audit.paper_assets from the corrected harness. Do not edit.\n"
        + "\n".join("\\newcommand{\\%s}{%s}" % (k, v) for k, v in sorted(M.items()))
        + "\n"
    )

    # ---------------- tables
    a.out_tables.mkdir(parents=True, exist_ok=True)
    label = {"Qwen": "Qwen3.5-9B", "Llama": "Llama-3.1-8B"}
    rows = []
    for tag in ("Qwen", "Llama"):
        for pol in ("benchmark", "random_valid", "expert"):
            if (tag, pol) not in baby_model:
                continue
            m = baby_model[(tag, pol)]
            mu, lo, hi = mean_ci(
                [v["progression"] for v in m.values()], [v["task"] for v in m.values()], True
            )
            rows.append(
                "%s & %s & %d & %d & %.3f & [%.3f, %.3f] \\\\"
                % (
                    label[tag],
                    pol.replace("_", "-"),
                    len(m),
                    sum(v["subs"] for v in m.values()),
                    mu,
                    lo,
                    hi,
                )
            )
    for pol in ("benchmark", "random_valid", "sticky", "expert"):
        if pol not in baby_floor:
            continue
        m = baby_floor[pol]
        mu, lo, hi = mean_ci(
            [v["progression"] for v in m.values()], [v["task"] for v in m.values()], True
        )
        rows.append(
            "null agent (floor) & %s & %d & %d & %.3f & [%.3f, %.3f] \\\\"
            % (pol.replace("_", "-"), len(m), sum(v["subs"] for v in m.values()), mu, lo, hi)
        )
    (a.out_tables / "babyai_paired.tex").write_text(
        r"""\begin{table}[t]
\centering\small
\caption{BabyAI on %s per-episode-seeded worlds, every condition on the same worlds. Intervals
resample worlds \emph{stratified within task}, the correct unit for this fixed, equally weighted
five-task design. \emph{Subs.} is the number of executed actions the fallback chose: where it is
zero the fallback never ran, so differences between those rows are live-pipeline run-to-run
variation and not a fallback effect.}
\label{tab:babyai_paired}
\begin{tabular}{llrrrl}
\toprule
Agent & Harness default & Worlds & Subs. & Progress & 95\%% CI \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
"""
        % (M["PairedBabyAIWorlds"], "\n".join(rows))
    )

    # Whether a Crafter model-versus-floor comparison exists is a fact about the data, not a
    # standing assertion. The caption is built from what is actually present, so it cannot keep
    # claiming the model side is unavailable after it has been measured.
    craft_model_present = {}
    for tag, model in MODELS.items():
        runs = [
            load(craft / f"results_{model}__ep128__seed{SEEDBASE}r0__rngv2__cfix{sfx}_random_valid")
            for sfx in REPLICATE_SUFFIXES
        ]
        runs = [r for r in runs if len(r) == 128]
        if len(runs) == len(REPLICATE_SUFFIXES):
            craft_model_present[tag] = runs
    if craft_model_present:
        craft_note = (
            "The model side has since been re-measured on this corrected harness at the "
            "preregistered size and is reported in \\S\\ref{sec:results}; the earlier Crafter "
            "model-versus-floor claim, which rested on conditions that never shared worlds, "
            "remains withdrawn and is not restated from the old runs."
        )
    else:
        craft_note = (
            "The model side has not been re-measured at the preregistered size on this harness, "
            "so every Crafter model-versus-floor claim is withdrawn and none is restated."
        )

    crows = []
    for pol in ("benchmark", "random_valid", "sticky"):
        if pol not in craft_floor:
            continue
        m = craft_floor[pol]
        mu, lo, hi = mean_ci(
            [v["progression"] for v in m.values()], [v["task"] for v in m.values()], False
        )
        crows.append(
            "null agent (floor) & %s & %d & %.3f & [%.3f, %.3f] \\\\"
            % (pol.replace("_", "-"), len(m), mu, lo, hi)
        )
    (a.out_tables / "crafter_paired.tex").write_text(
        r"""\begin{table}[t]
\centering\small
\caption{Crafter floors on the corrected harness, over %s episodes. These are \textbf{unpaired
means}, and no model comparison is drawn. Validating the pairing showed that \texttt{crafter.Env}
is constructed without a seed and draws its world from the global RNG at construction, so the
episode seeds this harness recorded never reached the environment and each condition ran on its own
worlds; supplying the seed fixes that, but Crafter trajectories still do not reproduce under an
identical seed and RNG stream because its dynamics iterate over identity-hashed sets of objects.
%s}
\label{tab:crafter}
\begin{tabular}{llrrl}
\toprule
Agent & Harness default & Episodes & Progress & 95\%% CI \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
"""
        % (M["PairedCrafterWorlds"], craft_note, "\n".join(crows))
    )

    # ---------------- per-task floor, generated from the episode records
    # The aggregate expert floor is a mean over five task families with very different outcomes.
    # Reporting only the aggregate invited the claim that exactly three families are solved and the
    # other two always fail; the data say one of the other two is solved occasionally.
    per_task_floor = defaultdict(list)
    for (task, _), v in baby_floor.get("expert", {}).items():
        per_task_floor[task].append(v["progression"])
    if per_task_floor:
        trows, solved_all, partial = [], 0, 0
        for task, vals in sorted(per_task_floor.items()):
            short = task.split("/")[-1].replace("_", "\\_")
            arr = np.asarray(vals, float)
            full = int((arr >= 1.0).sum())
            if arr.mean() == 1.0:
                solved_all += 1
            elif arr.mean() > 0:
                partial += 1
            trows.append("\\texttt{%s} & %d & %d & %.3f \\\\" % (short, len(arr), full, arr.mean()))
        M["FloorTasksSolvedOutright"] = str(solved_all)
        M["FloorTasksPartly"] = str(partial)
        M["FloorTasksNever"] = str(len(per_task_floor) - solved_all - partial)
        (a.out_tables / "floor_by_task.tex").write_text(
            r"""\begin{table}[t]
\centering\small
\caption{The expert floor by BabyAI task family, computed from the episode records. The aggregate
$\BabyNullExpert$ is a mean over families whose outcomes differ completely: %s are solved in every
seeded world, %s is solved occasionally, and %s is never solved. ``Solved outright'' counts worlds
reaching full progression.}
\label{tab:floor_by_task}
\begin{tabular}{lrrr}
\toprule
Task family & Worlds & Solved outright & Mean progression \\
\midrule
%s
\bottomrule
\end{tabular}
\end{table}
"""
            % (
                M["FloorTasksSolvedOutright"],
                M["FloorTasksPartly"],
                M["FloorTasksNever"],
                "\n".join(trows),
            )
        )
        lineage["floors"]["babyai/expert_by_task"] = {
            t: float(np.mean(v)) for t, v in sorted(per_task_floor.items())
        }

    # ---------------- leaderboard audit: each shipped fallback's own score, no model
    lrows = []
    for env, floors, strat in (("babyai", baby_floor, True), ("crafter", craft_floor, False)):
        for pol in ("benchmark", "random_valid", "sticky", "expert"):
            if pol not in floors:
                continue
            m = floors[pol]
            mu, lo, hi = mean_ci(
                [v["progression"] for v in m.values()], [v["task"] for v in m.values()], strat
            )
            lrows.append(
                "%s & %s & %s & %d & %.3f & [%.3f, %.3f] \\\\"
                % (
                    ENV_DISPLAY.get(env, env),
                    pol.replace("_", "-"),
                    "yes" if pol == "benchmark" else "--",
                    len(m),
                    mu,
                    lo,
                    hi,
                )
            )
    (a.out_tables / "leaderboard_audit.tex").write_text(
        r"""\begin{table}[t]
\centering\small
\caption{Auditing a public leaderboard for its own floor, on the corrected harness: %s
per-episode-seeded BabyAI worlds and %s Crafter episodes. Each row is the score of the harness's
fallback alone, with no model, from running the benchmark's own code against a client that never
emits a valid action. \emph{Own default} marks the policy the benchmark ships. Under its own default
the floor is near zero but not exactly zero on BabyAI ($\BabyNullBench$), visible only once episodes
were seeded individually. Under other equally reasonable fallbacks it is far from zero. BabyAI
intervals resample worlds stratified within task; the Crafter rows are unpaired means (see
Table~\ref{tab:crafter}).}
\label{tab:audit}
\begin{tabular}{lllrrl}
\toprule
Environment & Fallback & Own default & Episodes & Floor & 95\%% CI \\
\midrule
%s
\bottomrule
\end{tabular}
\vspace{2pt}\\ \footnotesize The audit is one CPU run per environment and requires no model.
\end{table}
"""
        % (M["PairedBabyAIWorlds"], M["PairedCrafterWorlds"], "\n".join(lrows))
    )

    # Table construction adds lineage too; serialize only after it is complete.
    a.lineage.parent.mkdir(parents=True, exist_ok=True)
    a.lineage.write_text(json.dumps(lineage, indent=1, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "macros": len(M),
                "babyai_floors": list(baby_floor),
                "crafter_floors": list(craft_floor),
                "babyai_model_conditions": len(baby_model),
            },
            indent=1,
        )
    )
    for k in sorted(M):
        print(f"  \\{k} = {M[k]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
