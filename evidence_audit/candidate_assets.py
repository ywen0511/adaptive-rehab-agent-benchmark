"""Generate new empirical assets without overwriting a manuscript or old evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from evidence_audit.paper_assets import main as generate
from evidence_audit.report_manifest import digest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "panel-manifest", "paper", "out-dir"):
        ap.add_argument("--" + name, required=True, type=Path)
    a = ap.parse_args(argv)
    root, manifest, paper, out = (
        p.resolve() for p in (a.root, a.panel_manifest, a.paper, a.out_dir)
    )
    if any(out.is_relative_to(p) for p in (root, paper, manifest.parent)):
        raise ValueError("Output must be outside all source evidence/manuscript directories")
    if not root.is_dir() or not paper.is_dir() or not manifest.is_file():
        raise ValueError("Real panel, frozen panel manifest and source manuscript are required")
    if not (paper / "macros_paired.tex").is_file():
        raise ValueError("Source manuscript lacks macros_paired.tex")
    out.mkdir(parents=True, exist_ok=False)
    receipt = dict(
        schema="candidate_assets_v1",
        status="failed",
        source_panel_manifest_sha256=digest(manifest),
        candidate_tool_sha256=digest(__file__),
        generator_sha256=digest(Path(__file__).with_name("paper_assets.py")),
        limitation="New generated assets only: not a revised/compiled manuscript, independent empirical acceptance, or approval to publish.",
    )
    try:
        code = generate(
            [
                "--root",
                str(root),
                "--panel-manifest",
                str(manifest),
                "--out-macros",
                str(out / "macros_paired.tex"),
                "--out-tables",
                str(out / "tables"),
                "--lineage",
                str(out / "lineage.json"),
            ]
        )
        if code:
            raise ValueError("Asset generator failed")
        lineage = json.loads((out / "lineage.json").read_text())
        required = (
            "BabyLlamaBenchLo",
            "BabyLlamaExpertHi",
            "BabyLlamaRandomHi",
            "BabyNullExpertUnmodHi",
            "BabyQwenRandomLo",
            "CraftLlamaBenchHi",
            "CraftQwenRandomHi",
        )
        receipt["seven_boundaries_unrounded"] = {
            k: lineage["unrounded_macro_values"][k] for k in required
        }
        rows = []
        for path in sorted(out.rglob("*.tex")):
            rel = path.relative_to(out)
            old = paper / rel
            rows.append(
                dict(
                    path=str(rel),
                    generated_sha256=digest(path),
                    source_sha256=digest(old) if old.is_file() else None,
                    matches_source=old.is_file() and digest(old) == digest(path),
                )
            )
        receipt.update(
            status="generated_not_manuscript_acceptance",
            assets=rows,
            lineage_sha256=digest(out / "lineage.json"),
        )
    except Exception as exc:
        receipt.update(error_type=type(exc).__name__, error=str(exc))
    with (out / "candidate_receipt.json").open("x") as f:
        f.write(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    return 0 if receipt["status"] == "generated_not_manuscript_acceptance" else 1


if __name__ == "__main__":
    raise SystemExit(main())
