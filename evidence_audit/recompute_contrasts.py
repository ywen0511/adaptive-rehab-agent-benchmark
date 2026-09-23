"""Portable, manifest-gated sensitivity analysis; never overwrites historical estimates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from evidence_audit.conditional_inference import interval
from evidence_audit.endpoints_v2 import MODELS, TAG, floor_replicates
from evidence_audit.paired_inference import two_stage
from evidence_audit.public_panel import PublicStudy, require_identity_match


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--panel-manifest", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    study = PublicStudy(a.root, a.panel_manifest)
    out = {
        "kind": "exploratory_uncertainty_sensitivity",
        "validation": study.receipt(),
        "contrasts": [],
    }
    for env, base, ep, policy, expected, reps in (
        ("babyai", a.root, 32, "expert", 160, 1),
        ("crafter", a.root / "crafter", 128, "random_valid", 128, 5),
    ):
        reference = study.load(base / f"results_null-agent__ep{ep}{TAG}_{policy}")
        require_identity_match(env, reference, None, expected)
        keys = sorted(reference)
        tasks = [reference[k]["task"] for k in keys]
        F = floor_replicates(
            base, ep, TAG, policy, keys, loader=study.load, expected_replicates=reps
        )
        for label, model in MODELS.items():
            panels = [
                study.load(base / f"results_{model}__ep{ep}{TAG}{suffix}_{policy}")
                for suffix in ("", "__rep1")
            ]
            for panel in panels:
                require_identity_match(label, panel, reference, expected)
            M = np.array([[panel[k]["progression"] for k in keys] for panel in panels])
            p, lo, hi, info = two_stage(M, F, tasks, stratify=env == "babyai")
            out["contrasts"].append(
                {
                    "environment": env,
                    "model": label,
                    "historical_algorithm_not_calibration_certified": {
                        "point": p,
                        "ci95": [lo, hi],
                        "info": info,
                    },
                    **{
                        method: interval(M, F, tasks, stratify=env == "babyai", method=method)
                        for method in ("world_cluster", "crossed_run")
                    },
                }
            )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.out.exists():
        raise FileExistsError("use a new output path; preserve previous analyses")
    a.out.write_text(json.dumps(out, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
