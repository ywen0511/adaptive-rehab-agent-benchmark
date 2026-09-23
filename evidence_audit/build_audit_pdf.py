"""Build the revised audit draft separately, preserving the historical committed PDF."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path


def main():
    repo = Path(__file__).resolve().parents[1]
    output = repo / "outputs/local_review_20260923/paper_build"
    output.mkdir(parents=True, exist_ok=True)
    source = output / "source"
    shutil.copytree(
        repo / "paper2",
        source,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("main.pdf", "*.aux", "*.log", "*.bbl", "*.blg", "*.out"),
    )
    # Layout-only transformations of historical generated tables. Never alter cells
    # or overwrite the canonical assets; long tables need page breaks, not tiny fonts.
    for name in (
        "rank_stability",
        "balrog_models",
        "balrog_sweep",
        "harness_survey",
        "published_rates",
    ):
        path = source / "tables" / f"{name}.tex"
        text = path.read_text()
        match = re.search(r"\\begin\{tabular\}\{([^\n]+)\}\n", text)
        if match is None:
            raise ValueError(f"unrecognized table layout: {name}")
        heading = text[text.index(r"\caption") : match.start()]
        body = text[match.end() : text.index(r"\end{tabular}")]
        columns = match.group(1)
        if name == "harness_survey":
            columns = (
                r"p{.37\linewidth}p{.24\linewidth}p{.13\linewidth}p{.07\linewidth}p{.10\linewidth}"
            )
        elif name == "published_rates":
            columns = r"p{.12\linewidth}p{.17\linewidth}p{.18\linewidth}p{.20\linewidth}p{.07\linewidth}p{.17\linewidth}"
        header, data = body.split(r"\midrule", 1)
        note = text[
            text.index(r"\end{tabular}") + len(r"\end{tabular}") : text.index(r"\end{table}")
        ]
        rendered = (
            r"\begingroup\footnotesize\setlength{\tabcolsep}{3pt}"
            + "\n"
            + r"\begin{longtable}{"
            + columns
            + "}\n"
            + heading
            + r"\\"
            + "\n"
            + header
            + r"\midrule\endfirsthead"
            + "\n"
            + header
            + r"\midrule\endhead"
            + "\n"
            + data
            + r"\end{longtable}"
            + "\n"
            + note.replace(r"\vspace{2pt}\\", "")
            + r"\endgroup"
            + "\n"
        )
        # Exact numeric/body rows are retained after the one header split.
        assert data in rendered
        path.write_text(rendered)
    latex = shutil.which("pdflatex")
    bibtex = shutil.which("bibtex")
    if not latex or not bibtex:
        raise RuntimeError(
            "pdflatex and bibtex required; do not install system packages automatically"
        )
    command = [
        latex,
        "-interaction=nonstopmode",
        "-halt-on-error",
        f"-output-directory={output}",
        "main.tex",
    ]
    subprocess.run(command, cwd=source, check=True)
    env = dict(os.environ, BIBINPUTS=str(source) + os.pathsep)
    subprocess.run([bibtex, "main"], cwd=output, env=env, check=True)
    for _ in range(3):
        subprocess.run(command, cwd=source, check=True)
    final = repo / "reports/local_review_20260923/paper"
    final.mkdir(parents=True, exist_ok=True)
    shutil.copy2(output / "main.pdf", final / "main.pdf")
    shutil.copy2(output / "main.log", final / "build.log")
    print(final / "main.pdf")


if __name__ == "__main__":
    main()
