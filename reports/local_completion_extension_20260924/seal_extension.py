"""Record extension integrity and cumulative resources, not research acceptance."""

import hashlib
import json
import subprocess
from pathlib import Path

import reviewed_build

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PRIOR = ROOT / "reports/github_evidence_review_20260924"
OUTPUT = ROOT / "outputs/local_completion_extension_20260924"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    old = json.loads((PRIOR / "FINAL_PROVENANCE.json").read_text())
    allowed = {"README.md", "AGENTS.md", ".gitignore"}
    changed_routing, unchanged = [], 0
    for rel, expected in old["file_sha256"].items():
        actual = sha(ROOT / rel)
        if actual != expected:
            if rel not in allowed:
                raise ValueError("Sealed prior output changed: " + rel)
            changed_routing.append(dict(path=rel, before=expected, after=actual))
        else:
            unchanged += 1
    receiving = json.loads((PRIOR / "RECEIVING_CHECK.json").read_text())
    evidence = ROOT.parent / "evidence_snapshot_zt09241843"
    for rel, expected in receiving["all_tracked_file_sha256"].items():
        if sha(evidence / rel) != expected:
            raise ValueError("Original evidence changed")
    if subprocess.check_output(["git", "-C", str(evidence), "status", "--porcelain"], text=True):
        raise ValueError("Evidence checkout is dirty")
    changed = subprocess.check_output(
        ["git", "-C", str(ROOT), "diff", "--name-only"], text=True
    ).splitlines()
    if set(changed) != allowed:
        raise ValueError("Unexpected tracked code modification")
    checks = []
    for path in (
        PRIOR / "checks/resources.jsonl",
        HERE / "resources.jsonl",
        HERE / "checks/resources.jsonl",
    ):
        checks.extend(json.loads(line) for line in path.read_text().splitlines())
    total = sum(c["seconds"] for c in checks)
    peak = max(c["peak_tree_rss_bytes"] for c in checks)
    if total > 1200 or peak > 2 * 1024**3 or any(c["seconds"] > 600 for c in checks):
        raise ValueError("Cumulative review budget exceeded")
    candidate = OUTPUT / "paper_v6_candidate"
    result = reviewed_build.verify(candidate, "v6")
    rebuilt = reviewed_build.verify(OUTPUT / "rebuilt_v6_verified", "v6")
    render = json.loads((OUTPUT / "render_v6/RENDER_RECEIPT.json").read_text())
    pdf_sha = sha(candidate / "main.pdf")
    if pdf_sha != render["pdf_sha256"] or render["pages"] != 41:
        raise ValueError("Render does not bind final PDF")
    catalog = json.loads((HERE / "SOURCE_AUDIT.json").read_text())
    for finding in catalog["findings"]:
        for ref in finding["refs"]:
            if sha(ROOT / ref["local_path"]) != ref["sha256"]:
                raise ValueError("Bound public source changed")
    files = [ROOT / p for p in allowed] + [ROOT / "docs/EDITORIAL_SOURCE_HANDOFF.md"]
    for directory in (HERE, OUTPUT):
        files += [
            p
            for p in directory.rglob("*")
            if p.is_file()
            and not any(x.startswith("test_tmp_") or x == "__pycache__" for x in p.parts)
            and p.suffix != ".lock"
        ]
    dest = HERE / "FINAL_PROVENANCE.json"
    rec = dict(
        schema="local_completion_extension_v1",
        publication="none",
        code_base=old["code_base"],
        branch=old["branch"],
        source_state="uncommitted",
        prior_seal_sha256=sha(PRIOR / "FINAL_PROVENANCE.json"),
        prior_files_unchanged=unchanged,
        intentional_routing_changes=changed_routing,
        original_evidence_files_rechecked=len(receiving["all_tracked_file_sha256"]),
        candidate_source_verification=result,
        reconstructed_source_verification=rebuilt,
        candidate_pdf_sha256=pdf_sha,
        rendered_pages=render["pages"],
        total_supervised_seconds=total,
        peak_sampled_tree_rss_bytes=peak,
        budget_seconds=1200,
        budget_rss_bytes=2 * 1024**3,
        resource_scope="Prior phase plus extension; final sealing itself excluded",
        failures=[
            dict(label=x["label"], returncode=x["returncode"]) for x in checks if x["returncode"]
        ],
        new_source_findings=catalog["rows"],
        raw_empirical_acceptance=False,
        output_sha256={
            p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(files)) if p != dest
        },
        exclusions=["This self hash", "Test scratch copies", "Interpreter and caches"],
        limitations=[
            "Local macOS only",
            "Source inspection is not historical runtime recovery",
            "No fresh model runs or calibrated run-population inference",
        ],
    )
    with dest.open("x") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(
        json.dumps(
            {
                k: rec[k]
                for k in (
                    "prior_files_unchanged",
                    "original_evidence_files_rechecked",
                    "total_supervised_seconds",
                    "candidate_pdf_sha256",
                    "publication",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
