"""Render the candidate with installed Poppler; contact sheets are review aids only."""

import argparse
import hashlib
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("--pdf", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument(
    "--skip-bbox",
    action="store_true",
    help="Record unavailable bounding-box check; do not claim it passed",
)
a = ap.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
pdfinfo, pdftotext, pdftoppm = (shutil.which(n) for n in ("pdfinfo", "pdftotext", "pdftoppm"))
if not all((pdfinfo, pdftotext, pdftoppm)):
    raise RuntimeError("Installed Poppler tools required; no automatic installation")
info = subprocess.check_output([pdfinfo, str(a.pdf)], text=True)
text = subprocess.check_output([pdftotext, "-layout", str(a.pdf), "-"], text=True)
bbox = (
    None
    if a.skip_bbox
    else subprocess.check_output([pdftotext, "-bbox", str(a.pdf), "-"], text=True)
)
subprocess.run(
    [pdftoppm, "-r", "110", "-png", str(a.pdf), str(a.out / "page")], check=True, timeout=120
)
(a.out / "pdfinfo.txt").write_text(info)
(a.out / "paper_text.txt").write_text(text)
if bbox is not None:
    (a.out / "bbox.xml").write_text(bbox)
pages = sorted(a.out.glob("page-*.png"))
for offset in range(0, len(pages), 6):
    sheet = Image.new("RGB", (1000, 2020), "#dddddd")
    draw = ImageDraw.Draw(sheet)
    for i, p in enumerate(pages[offset : offset + 6]):
        with Image.open(p) as page:
            page.thumbnail((490, 640))
            x, y = (i % 2) * 500, (i // 2) * 670
            sheet.paste(page, (x + 5, y + 25))
            draw.text((x + 10, y + 5), f"Page {offset + i + 1}", fill="black")
    sheet.save(a.out / f"sheet-{offset // 6 + 1:02}.png")
parsed = [] if bbox is None else ET.fromstring(bbox).findall(".//{*}page")
page_checks = []
for i, page in enumerate(parsed, 1):
    w, h = float(page.attrib["width"]), float(page.attrib["height"])
    words = page.findall(".//{*}word")
    outside = [
        word.text
        for word in words
        if float(word.attrib["xMin"]) < 0
        or float(word.attrib["yMin"]) < 0
        or float(word.attrib["xMax"]) > w
        or float(word.attrib["yMax"]) > h
    ]
    page_checks.append(
        dict(page=i, words=len(words), outside_page=outside, raster=pages[i - 1].name)
    )
receipt = dict(
    pdf_sha256=hashlib.sha256(a.pdf.read_bytes()).hexdigest(),
    pages=len(pages),
    renderer="Poppler pdftoppm",
    dpi=110,
    per_page_checks=page_checks,
    bbox_status="not_performed_after_recorded_poppler_crash" if a.skip_bbox else "completed",
    limitation="Text bounding boxes and rendering only; human/agent visual review recorded separately.",
    output_sha256={
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in a.out.iterdir() if p.is_file()
    },
)
(a.out / "RENDER_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(
    json.dumps(
        dict(
            pages=len(pages),
            pdf_sha256=receipt["pdf_sha256"],
            bbox_status=receipt["bbox_status"],
            outside_page_words=None
            if a.skip_bbox
            else sum(len(x["outside_page"]) for x in page_checks),
        )
    )
)
