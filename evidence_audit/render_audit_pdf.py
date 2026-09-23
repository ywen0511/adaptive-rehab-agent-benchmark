"""Render every audit PDF page and create contact sheets for visual QA."""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    repo = Path(__file__).resolve().parents[1]
    out = repo / "outputs/local_review_20260923/pdf_qa"
    out.mkdir(parents=True, exist_ok=True)
    pdf = repo / "reports/local_review_20260923/paper/main.pdf"
    subprocess.run(["pdftoppm", "-r", "90", "-png", str(pdf), str(out / "page")], check=True)
    pages = sorted(out.glob("page-*.png"))
    sheets = []
    for start in range(0, len(pages), 8):
        sheet = Image.new("RGB", (860, 2440), "#dddddd")
        draw = ImageDraw.Draw(sheet)
        for i, page in enumerate(pages[start : start + 8]):
            with Image.open(page) as im:
                im.thumbnail((410, 570))
                x, y = 10 + (i % 2) * 430, 30 + (i // 2) * 610
                sheet.paste(im, (x, y))
                draw.text((x, y - 20), f"Page {start + i + 1}", fill="black")
        target = out / f"contact-{start // 8 + 1}.png"
        sheet.save(target)
        sheets.append(str(target))
    print(json.dumps(dict(pages=len(pages), contact_sheets=sheets)))


if __name__ == "__main__":
    main()
