"""Static manuscript evidence index. This does not accept any empirical claim or PDF."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from evidence_audit.fixed_history_validator import digest

GENERATORS = {
    "macros.tex": "harness_attr.paper (legacy aggregate assets)",
    "macros_corrected.tex": "evidence_audit.corrected_assets (corrected selection and observed flips)",
    "macros_paired.tex": "evidence_audit.paper_assets (public-panel historical estimators)",
}


def inventory(paper):
    paper = Path(paper).resolve()
    sources = {p.relative_to(paper).as_posix(): p for p in sorted(paper.rglob("*.tex"))}
    if "main.tex" not in sources:
        raise ValueError("main.tex required")
    macros, assets, hashes = [], [], {}
    lines = {}
    for name, path in sources.items():
        hashes[name] = digest(path)
        lines[name] = path.read_text().splitlines()
        for lineno, text in enumerate(lines[name], 1):
            text = re.split(r"(?<!\\)%", text, maxsplit=1)[0]
            definition = re.search(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", text)
            if definition:
                macros.append(
                    dict(
                        name=definition[1],
                        literal=definition[2],
                        source=name,
                        line=lineno,
                        generator_hint=GENERATORS.get(Path(name).name, "unmapped"),
                        evidence_status="historical_value_not_empirically_accepted",
                    )
                )
            for match in re.finditer(r"\\(input|includegraphics)(?:\[[^\]]*\])?\{([^}]+)\}", text):
                kind, target = match.groups()
                choices = [paper / target]
                if not Path(target).suffix:
                    choices = [
                        paper / (target + ext)
                        for ext in ((".tex",) if kind == "input" else (".pdf", ".png", ".jpg"))
                    ]
                if any(not p.resolve().is_relative_to(paper) for p in choices):
                    raise ValueError("manuscript asset escapes source root")
                found = next((p for p in choices if p.is_file()), None)
                assets.append(
                    dict(
                        source=name,
                        line=lineno,
                        kind=kind,
                        target=target,
                        resolved=found.relative_to(paper).as_posix() if found else None,
                        sha256=digest(found) if found else None,
                    )
                )
    reachable = {"main.tex"}
    while True:
        expanded = reachable | {
            r["resolved"]
            for r in assets
            if r["source"] in reachable and r["kind"] == "input" and r["resolved"] is not None
        }
        if expanded == reachable:
            break
        reachable = expanded
    for macro in macros:
        macro["reachable_definition"] = macro["source"] in reachable
        pattern = re.compile(r"\\" + re.escape(macro["name"]) + r"(?![A-Za-z])")
        macro["uses"] = [
            dict(source=name, line=i)
            for name, body in lines.items()
            if name in reachable
            for i, text in enumerate(body, 1)
            if pattern.search(re.split(r"(?<!\\)%", text, maxsplit=1)[0])
            and not (name == macro["source"] and i == macro["line"])
        ]
    active = [m["name"] for m in macros if m["reachable_definition"]]
    duplicate = sorted({n for n in active if active.count(n) > 1})
    missing = [r for r in assets if r["source"] in reachable and r["resolved"] is None]
    return dict(
        schema="manuscript_static_inventory_v1",
        structural_status="fail" if missing or duplicate else "pass",
        empirical_acceptance="not_performed",
        pdf_layout="not_inspected",
        source_sha256=hashes,
        reachable_tex=sorted(reachable),
        unreachable_tex=sorted(set(sources) - reachable),
        macros=macros,
        assets=assets,
        missing_reachable_assets=missing,
        duplicate_reachable_macros=duplicate,
        limitations=[
            "Source index only; generator hints are not validated data lineage.",
            "Regex supports this repository's literal inputs/macros, not arbitrary TeX expansion.",
            "Hard-coded prose claims need the separate human-reviewed CLAIM_EVIDENCE_MAP.md.",
            "Original source/PDF files are read only; no empirical numbers are regenerated.",
        ],
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--paper", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.out.resolve().is_relative_to(a.paper.resolve()):
        raise ValueError("output must be outside historical manuscript")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x") as f:
        result = inventory(a.paper)
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {k: result[k] for k in ("structural_status", "empirical_acceptance", "pdf_layout")}
        )
    )
    return 0 if result["structural_status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
