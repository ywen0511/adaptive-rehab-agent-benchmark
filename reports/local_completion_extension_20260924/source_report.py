"""Bind human source findings to retained downloads; no upstream code execution."""

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / "outputs/local_completion_extension_20260924"


def main():
    sources, receipts = {}, []
    for folder in ("public_sources", "public_sources_followup", "public_sources_targeted"):
        base = OUTPUT / folder
        raw = (base / "SOURCE_RECEIPT.json").read_bytes()
        rec = json.loads(raw)
        receipts.append(
            dict(
                path=(base / "SOURCE_RECEIPT.json").relative_to(ROOT).as_posix(),
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        )
        for e in rec["events"]:
            if "path" not in e:
                continue
            data = (base / e["path"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != e["sha256"]:
                raise ValueError("Downloaded byte mismatch")
            if not e["url"].startswith("https://raw.githubusercontent.com/"):
                continue
            parts = e["url"].removeprefix("https://raw.githubusercontent.com/").split("/")
            repo, commit, path = "/".join(parts[:2]), parts[2], "/".join(parts[3:])
            sources[repo, path] = dict(
                commit=commit,
                sha256=e["sha256"],
                bytes=e["bytes"],
                local_path=(base / e["path"]).relative_to(ROOT).as_posix(),
                lines=len(data.decode().splitlines()),
            )
    findings = json.loads((HERE / "SOURCE_FINDINGS.json").read_text())
    bound = []
    text = [
        "# Source-path audit supplement",
        "",
        "Twenty catalog rows were inspected at explicitly recorded snapshots. Seven original",
        "abbreviations resolve to six unique repository commits; the TextWorld engine is a",
        "separately unpinned dependency. New snapshots do not recover missing historical pins.",
        "",
        "This is static source inspection, not execution, runtime authentication, an exhaustive",
        "literature review or proof that a metric was never published. Historical reporting",
        "labels are not newly verified here. The original CSV remains unchanged.",
        "",
    ]
    for finding in findings:
        refs = []
        text += [
            "## " + finding["harness"],
            "",
            "Status: `" + finding["status"] + "`.",
            "",
            finding["finding"],
            "",
        ]
        for ref in finding["refs"]:
            meta = sources[ref["repo"], ref["path"]]
            if not 1 <= ref["start"] <= ref["end"] <= meta["lines"]:
                raise ValueError("Invalid inspected line range: " + str(ref))
            url = f"https://github.com/{ref['repo']}/blob/{meta['commit']}/{ref['path']}#L{ref['start']}-L{ref['end']}"
            refs.append({**ref, **meta, "url": url})
            text += [
                f"- [{ref['repo']}: {ref['path']}, lines {ref['start']}-{ref['end']}]({url})",
                f"  SHA-256: `{meta['sha256']}`.",
            ]
        bound.append({**finding, "refs": refs})
        text.append("")
    result = dict(
        schema="source_findings_bound_v1",
        rows=len(bound),
        findings=bound,
        status_counts=dict(Counter(f["status"] for f in bound)),
        source_receipts=receipts,
        unique_source_files=len(sources),
        source_execution=False,
        historical_reporting_audit=False,
        prevalence_estimation=False,
    )
    with (HERE / "SOURCE_AUDIT.json").open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    with (HERE / "SOURCE_AUDIT.md").open("x") as f:
        f.write("\n".join(text) + "\n")
    print(json.dumps({k: result[k] for k in ("rows", "unique_source_files", "status_counts")}))


if __name__ == "__main__":
    main()
