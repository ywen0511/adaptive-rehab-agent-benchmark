"""Recompute the floor contrasts under the specified estimand, with floor variance identified."""
from __future__ import annotations
import json, os, sys
from pathlib import Path
import numpy as np

REPO = Path(os.environ.get("ARB_REPO", "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark"))
sys.path.insert(0, str(REPO))
from evidence_audit.endpoints_v2 import load                      # strict loader
from evidence_audit.paired_inference import single_replicate_legacy, two_stage

ROOT = REPO / "outputs/runs/harness_attr_20260916T034836Z/balrog"
CR = ROOT / "crafter"
TAG = "__seedc20260921r0__rngv2__cfix"
MODELS = {"Qwen3.5-9B": "Qwen-Qwen3.5-9B", "Llama-3.1-8B": "meta-llama-Llama-3.1-8B-Instruct"}
out = {"estimand": "difference in expected progression over worlds and run-level generation "
                   "randomness; see STATISTICAL_SPECIFICATION.md", "contrasts": []}

def stack(dirs):
    panels = [load(d) for d in dirs]
    keys = sorted(set(panels[0]))
    for p in panels[1:]:
        if set(p) != set(keys):
            raise SystemExit(f"world identity sets differ across replicates: {d}")
    return np.array([[p[k]["progression"] for k in keys] for p in panels]), \
           [panels[0][k]["task"] for k in keys], keys

# ---------------- Crafter: 2 model replicates, 5 floor replicates
floor_dirs = [CR / f"results_null-agent__ep128{TAG}_random_valid"] + \
             [CR / f"results_null-agent__ep128{TAG}__fr{i}_random_valid" for i in (1, 2, 3, 4)]
F, ftasks, fkeys = stack(floor_dirs)
print(f"crafter floor realisations: {F.shape[0]} x {F.shape[1]} worlds")
print(f"  per-realisation means: {np.round(F.mean(axis=1), 4).tolist()}")
print(f"  mean within-world sd across floor runs: {F.std(axis=0, ddof=1).mean():.4f}")
for label, model in MODELS.items():
    dirs = [CR / f"results_{model}__ep128{TAG}_random_valid",
            CR / f"results_{model}__ep128{TAG}__rep1_random_valid"]
    M, tasks, keys = stack(dirs)
    if keys != fkeys:
        raise SystemExit("model and floor worlds differ")
    p1, lo1, hi1, i1 = two_stage(M, F[:1], tasks, stratify=False)          # single floor
    p5, lo5, hi5, i5 = two_stage(M, F, tasks, stratify=False)              # all 5 floors
    pl, lol, hil = single_replicate_legacy(M, F[:1], tasks, stratify=False)
    out["contrasts"].append({
        "environment": "crafter", "model": label, "worlds": M.shape[1],
        "model_replicates": M.shape[0], "floor_replicates": F.shape[0],
        "legacy_reported": {"point": pl, "ci95": [lol, hil]},
        "corrected_single_floor": {"point": p1, "ci95": [lo1, hi1], "info": i1},
        "corrected_five_floors": {"point": p5, "ci95": [lo5, hi5], "info": i5},
        "detected_with_floor_variance": bool(hi5 < 0 or lo5 > 0)})
    print(f"\n{label}")
    print(f"  legacy (as published)          {pl:+.4f} [{lol:+.4f}, {hil:+.4f}]")
    print(f"  corrected, 1 floor realisation {p1:+.4f} [{lo1:+.4f}, {hi1:+.4f}]")
    print(f"  corrected, 5 floor realisations{p5:+.4f} [{lo5:+.4f}, {hi5:+.4f}]  "
          f"detected={bool(hi5 < 0 or lo5 > 0)}")

o = Path(os.environ["ARB_OUT"]); o.parent.mkdir(parents=True, exist_ok=True)
o.write_text(json.dumps(out, indent=1, default=str))
print("\nwrote", o)
