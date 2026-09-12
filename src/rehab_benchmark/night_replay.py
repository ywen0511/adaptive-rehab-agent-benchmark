"""Replay a selected night artifact without starting a new scientific experiment."""

import json
import os
from pathlib import Path

from .data import ROOT
from .night_resources import require_supervisor


def run():
    require_supervisor()
    path = Path(os.environ.get("REHAB_NIGHT_RUN_DIR", "")).resolve()
    if not path.is_relative_to(ROOT / "outputs/runs"):
        raise ValueError("Select a local run under this checkout's outputs/runs")
    from .night_atlas import validate as atlas
    from .night_decomposition import validate as decomposition
    from .night_language import validate as language
    from .night_priors import validate as priors

    validators = {
        "night_analytic_coverage_v1": atlas,
        "night_prior_rollout_v1": priors,
        "no_llm_controlled_language_materials_v1": language,
        "exploratory_multiset_decomposition_v1": decomposition,
    }
    kind = json.loads((path / "manifest.json").read_text())["artifact_type"]
    print(f"NIGHT REPLAY PASS {kind} rows={validators[kind](path)}")


if __name__ == "__main__":
    run()
