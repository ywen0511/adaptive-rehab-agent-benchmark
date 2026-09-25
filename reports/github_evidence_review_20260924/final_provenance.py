"""Seal local review hashes; not an empirical acceptance or publication receipt."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    a = ap.parse_args()
    root = Path.cwd()
    receipt = json.loads((a.report / "RECEIVING_CHECK.json").read_text())
    tracked = receipt["all_tracked_file_sha256"]
    for rel, digest in tracked.items():
        if sha(a.evidence / rel) != digest:
            raise ValueError("Original evidence changed: " + rel)
    clean = subprocess.check_output(
        ["git", "-C", str(a.evidence), "status", "--porcelain"], text=True
    )
    if clean:
        raise ValueError("Original evidence checkout is not clean")
    resources = [
        json.loads(x) for x in (a.report / "checks/resources.jsonl").read_text().splitlines()
    ]
    seconds = sum(x["seconds"] for x in resources)
    peak = max(x["peak_tree_rss_bytes"] for x in resources)
    if seconds > 1200 or peak > 2 * 1024**3 or any(x["seconds"] > 600 for x in resources):
        raise ValueError("Review resource budget exceeded")
    modified = subprocess.check_output(["git", "diff", "--name-only"], text=True).splitlines()
    if set(modified) != {".gitignore", "AGENTS.md", "README.md"}:
        raise ValueError("Unexpected tracked source modification")
    files = [root / n for n in modified]
    files += [root / "docs/GITHUB_EVIDENCE_RECEIVING.md"]
    files += [
        p
        for p in a.report.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".lock"
    ]
    outputs = root / "outputs/github_evidence_review_20260924"
    files += [p for p in outputs.rglob("*") if p.is_file()]
    out = a.report / "FINAL_PROVENANCE.json"
    result = dict(
        schema="local_review_provenance_v1",
        code_base=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        branch=subprocess.check_output(["git", "branch", "--show-current"], text=True).strip(),
        source_changes="uncommitted",
        publication="none",
        original_evidence_commit=receipt["evidence_commit"],
        original_tracked_files_rechecked=len(tracked),
        original_checkout_clean=True,
        protected_code_and_historical_paths_unchanged=True,
        supervised_seconds=seconds,
        maximum_sampled_tree_rss_bytes=peak,
        budget_seconds=1200,
        budget_rss_bytes=2 * 1024**3,
        ledger_scope="Completed supervised checks before this lightweight sealing step",
        sampled_rss_limit_is_not_hard_kernel_cap=True,
        file_sha256={
            p.resolve().relative_to(root).as_posix(): sha(p)
            for p in sorted(set(files))
            if p.resolve() != out.resolve()
        },
        limitations=[
            "Hash record only; not independent raw-study acceptance.",
            "Does not authenticate the historical runtime or missing inputs.",
            "Self hash excluded; environments and caches deliberately excluded.",
        ],
    )
    with out.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "original_tracked_files_rechecked",
                    "supervised_seconds",
                    "maximum_sampled_tree_rss_bytes",
                    "publication",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
