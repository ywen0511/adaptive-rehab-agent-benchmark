"""Record non-secret local provenance and changed-file hashes; no network or publication."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from pathlib import Path


def main():
    repo = Path(__file__).resolve().parents[1]
    out = repo / "reports/local_review_20260923"

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    frozen = git("ls-files", "reference").splitlines()
    reference = []
    for name in frozen:
        original = subprocess.check_output(["git", "show", f"HEAD:{name}"], cwd=repo)
        current = (repo / name).read_bytes()
        if current != original:
            raise ValueError(f"Frozen reference changed: {name}")
        reference.append(dict(path=name, sha256=hashlib.sha256(current).hexdigest()))
    packages = {
        name: importlib.metadata.version(name)
        for name in (
            "adaptive-rehab-agent-benchmark",
            "numpy",
            "pandas",
            "pyarrow",
            "scipy",
            "matplotlib",
            "pillow",
            "pytest",
            "ruff",
            "huggingface-hub",
        )
    }
    ledger = [
        json.loads(line) for line in (out / "checks/resources.jsonl").read_text().splitlines()
    ]
    receipt = dict(
        base_commit=git("rev-parse", "HEAD"),
        branch=git("branch", "--show-current"),
        code_state="uncommitted local changes; file digests in FILE_MANIFEST.json",
        platform=platform.platform(),
        python=sys.version,
        packages=packages,
        reference_files_unchanged=reference,
        gpu_jobs=0,
        live_model_calls=0,
        uploads=0,
        commits=0,
        pushes=0,
        incremental_paid_services=0,
        supervised_commands=len(ledger),
        supervised_total_seconds=sum(r["seconds"] for r in ledger),
        peak_tree_rss_bytes=max(r["peak_tree_rss_bytes"] for r in ledger),
        scope="Existing Git-tracked reference manifests checked byte-for-byte; absent private payloads are not verified.",
    )
    (out / "provenance.json").write_text(json.dumps(receipt, indent=2) + "\n")
    names = set(git("diff", "--name-only").splitlines())
    names.update(git("ls-files", "--others", "--exclude-standard").splitlines())
    names.update(["uv.lock", "configs/execution_policy.json", "configs/remotes.json"])
    rows = []
    for name in sorted(names):
        path = repo / name
        if name.endswith(("FILE_MANIFEST.json", "supervisor.lock")) or not path.is_file():
            continue
        data = path.read_bytes()
        rows.append(dict(path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
    (out / "FILE_MANIFEST.json").write_text(
        json.dumps(
            dict(
                purpose="Local change/output integrity, NOT an independently trusted original-input anchor",
                files=rows,
            ),
            indent=2,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "files": len(rows),
                "supervised_seconds": receipt["supervised_total_seconds"],
                "reference_manifests_unchanged": len(reference),
            }
        )
    )


if __name__ == "__main__":
    main()
