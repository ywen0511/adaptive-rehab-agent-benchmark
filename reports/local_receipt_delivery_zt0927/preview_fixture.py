"""Generate a labeled synthetic layout fixture and render its actual PDF; never empirical."""

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from evidence_audit.default_swap_figure import DEFAULTS, MODELS, main  # noqa: E402
from evidence_audit.report_manifest import digest  # noqa: E402


def run():
    base = ROOT / "outputs/receipt_delivery/synthetic_preview_01"
    base.mkdir(parents=True, exist_ok=False)
    source = base / "input"
    source.mkdir()
    with (source / "closed_loop_summary.csv").open("x") as f:
        writer = csv.DictWriter(
            f, fieldnames=["model_id", "condition", "agent", "view", "measured_regret"]
        )
        writer.writeheader()
        for i, model in enumerate(MODELS):
            for j, default in enumerate(DEFAULTS):
                writer.writerow(
                    dict(
                        model_id=model,
                        condition="nolist_free_" + default,
                        agent="direct",
                        view="json",
                        measured_regret=[
                            0.00003 * (i + 1),
                            0.0001 * (i + 1),
                            0.007 + i * 0.0005,
                            0.1 + i * 0.00001,
                        ][j],
                    )
                )
    out = base / "candidate"
    assert main(["--report", str(source), "--out-dir", str(out), "--synthetic"]) == 0
    pdf = out / "fig_default_swap.pdf"
    subprocess.run(
        ["pdftoppm", "-png", "-singlefile", "-r", "180", str(pdf), str(base / "rendered_pdf")],
        check=True,
        timeout=60,
    )
    info = subprocess.check_output(["pdfinfo", str(pdf)], text=True, timeout=10)
    renderer = subprocess.run(["pdftoppm", "-v"], capture_output=True, text=True, check=True)
    result = dict(
        synthetic=True,
        empirical_acceptance="not_performed",
        pdf=str(pdf.relative_to(ROOT)),
        pdf_sha256=digest(pdf),
        rendered_png=str((base / "rendered_pdf.png").relative_to(ROOT)),
        rendered_png_sha256=digest(base / "rendered_pdf.png"),
        source_summary_sha256=digest(source / "closed_loop_summary.csv"),
        candidate_receipt_sha256=digest(out / "receipt.json"),
        pdfinfo=info,
        renderer_version=renderer.stderr.strip(),
        visual_review="pending actual image inspection; rendering alone is not inspection",
    )
    with (REPORT / "SYNTHETIC_RENDER.json").open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print("synthetic fixture and actual PDF raster saved")


if __name__ == "__main__":
    run()
