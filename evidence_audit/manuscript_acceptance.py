"""Independent new-draft asset gate; never accepts PDF layout or the whole paper."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from evidence_audit.candidate_assets import main as generate
from evidence_audit.manuscript_inventory import inventory
from evidence_audit.report_manifest import digest

ASSETS = (
    "macros_paired.tex",
    "tables/babyai_paired.tex",
    "tables/crafter_paired.tex",
    "tables/floor_by_task.tex",
    "tables/leaderboard_audit.tex",
)
HISTORICAL = Path(__file__).resolve().parents[1] / "paper2"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "panel-manifest", "paper", "out-dir"):
        ap.add_argument("--" + name, required=True, type=Path)
    a = ap.parse_args(argv)
    root, manifest, paper, out = (
        p.resolve() for p in (a.root, a.panel_manifest, a.paper, a.out_dir)
    )
    if paper.is_relative_to(HISTORICAL.resolve()):
        raise ValueError("Select a separate new manuscript, not historical paper2")
    if any(out.is_relative_to(p) for p in (root, paper, manifest.parent)):
        raise ValueError("Output must be outside all source directories")
    out.mkdir(parents=True, exist_ok=False)
    receipt = dict(
        schema="new_manuscript_asset_acceptance_v1",
        status="failed",
        checker_sha256=digest(__file__),
        pdf_visual_acceptance="not_performed",
        manuscript_claim_acceptance="not_performed",
        limitation="Exact regenerated equality of five paired-panel assets and limited literal-TeX structural checks only. Not acceptance of all tables, prose, estimates, PDF layout, or publication readiness.",
    )
    try:
        if any(p.is_symlink() for p in paper.rglob("*")):
            raise ValueError("Manuscript symlinks refused")
        before = inventory(paper)
        receipt["structure"] = before
        if before["structural_status"] != "pass":
            raise ValueError("Missing reachable asset or duplicate reachable macro")
        generated = out / "regenerated"
        if generate(
            [
                "--root",
                str(root),
                "--panel-manifest",
                str(manifest),
                "--paper",
                str(paper),
                "--out-dir",
                str(generated),
            ]
        ):
            raise ValueError("Independent asset generation failed; see regenerated receipt")
        generated_set = {p.relative_to(generated).as_posix() for p in generated.rglob("*.tex")}
        if generated_set != set(ASSETS):
            raise ValueError("Generated asset set is incomplete or unexpected")
        rows = []
        for name in ASSETS:
            source = paper / name
            rows.append(
                dict(
                    path=name,
                    regenerated_sha256=digest(generated / name),
                    manuscript_sha256=digest(source) if source.is_file() else None,
                )
            )
        receipt["assets"] = rows
        if any(r["regenerated_sha256"] != r["manuscript_sha256"] for r in rows):
            raise ValueError("New manuscript assets do not exactly match regeneration")
        if inventory(paper) != before:
            raise ValueError("Manuscript source/assets changed during acceptance")
        receipt.update(
            status="paired_assets_pass_not_full_manuscript_acceptance",
            generator_receipt_sha256=digest(generated / "candidate_receipt.json"),
            lineage_sha256=digest(generated / "lineage.json"),
            panel_manifest_sha256=digest(manifest),
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        receipt.update(error_type=type(exc).__name__, error=str(exc))
    with (out / "acceptance.json").open("x") as f:
        f.write(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print(receipt["status"])
    return 0 if receipt["status"] == "paired_assets_pass_not_full_manuscript_acceptance" else 1


if __name__ == "__main__":
    raise SystemExit(main())
