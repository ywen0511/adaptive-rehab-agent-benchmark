"""Tier A shared contexts: split priors, retrieval corpus, heuristic threshold (CPU, training pool only)."""

from __future__ import annotations

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np

from .agents import build_corpus
from .atlas_build import load_atlas
from .common import dumps, file_inventory, new_run_dir, provenance, utc_now, write_json
from .priors import build_priors, context_for, planning_prior


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--atlas-run", type=Path, required=True)
    args = parser.parse_args(argv)
    run_dir = new_run_dir("context_build")
    episodes, meta = load_atlas(args.atlas_run)
    priors = build_priors(episodes, meta)
    # Validate every evaluation context constructs a legal owner PlanningPrior.
    labels = Counter()
    for e, m in zip(episodes, meta):
        if m["eval_split"] is None:
            continue
        ctx = context_for(e, m, priors)
        planning_prior(ctx)
        labels[ctx["label"].split("/")[0] + ("+own" if ctx["includes_episode_fit"] else "")] += 1
    write_json(run_dir / "priors.json", priors)
    corpus = build_corpus(episodes, meta)
    with gzip.open(run_dir / "corpus.jsonl.gz", "wt") as handle:
        for row in corpus:
            handle.write(dumps(row) + "\n")
    uniform_outcomes = np.concatenate(
        [np.asarray(r["observed_outcomes"]) for r in corpus if r["behavior_policy"] == "uniform_budget"]
    )
    summary = {
        "created_utc": utc_now(),
        "atlas_run": str(args.atlas_run),
        "priors": {k: {"pool_size": v["pool_size"], "k": len(v["candidates"])} for k, v in priors.items()},
        "eval_context_kinds": dict(labels),
        "corpus_cases": len(corpus),
        "corpus_behavior_policies": dict(Counter(r["behavior_policy"] for r in corpus)),
        "heuristic_threshold": float(np.median(uniform_outcomes)),
        "heuristic_threshold_source": "median simulated outcome of uniform_budget rollouts on training-pool "
                                      "episodes with training seed 10000 (no evaluation episode/seed used)",
    }
    write_json(run_dir / "summary.json", summary)
    write_json(run_dir / "provenance.json", provenance())
    write_json(run_dir / "manifest.json", {"artifact_type": "gm_context_build_v1", "status": "complete", "files": file_inventory(run_dir)})
    print(json.dumps(summary, indent=1))
    print("CONTEXT_BUILD_DONE", run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
