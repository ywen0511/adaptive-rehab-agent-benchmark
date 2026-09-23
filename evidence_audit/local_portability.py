"""Copy allowlisted current sources and test a fresh offline environment on this Mac.

This is not another-machine/Linux acceptance and does not hydrate private inputs.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from rehab_benchmark.delivery import code_files, copy_files


def main():
    repo = Path(__file__).resolve().parents[1]
    dest = repo / "outputs/local_review_20260923/portable_checkout"
    if dest.exists():
        raise FileExistsError("preserve the previous acceptance; choose a new versioned directory")
    selected = code_files(repo)
    copy_files(repo, dest, selected)
    uv = repo / ".bootstrap_local/bin/uv"
    subprocess.run(
        [
            str(uv),
            "sync",
            "--offline",
            "--locked",
            "--all-groups",
            "--extra",
            "audit",
            "--extra",
            "hub",
            "--python",
            sys.executable,
            "--cache-dir",
            str(repo / ".cache_local/uv"),
        ],
        cwd=dest,
        check=True,
    )
    unrelated = dest.parent / "unrelated_cwd"
    unrelated.mkdir(exist_ok=True)
    env = dict(
        os.environ,
        PYTHONPATH=str(dest) + os.pathsep + str(dest / "src"),
        MPLCONFIGDIR=str(dest.parent / "matplotlib_cache"),
    )
    python = dest / ".venv/bin/python"
    checks = [
        [
            str(python),
            "-c",
            "import rehab_benchmark, evidence_audit.harness_closed_validator; print('isolated imports passed')",
        ],
        [
            str(python),
            "-m",
            "pytest",
            str(dest / "evidence_audit/tests/test_local_acceptance.py"),
            "-q",
            "--basetemp",
            str(dest.parent / "portable_test_tmp"),
        ],
        [
            str(python),
            "-m",
            "evidence_audit.reproduce",
            "--repo",
            str(dest),
            "--run-id",
            "portable_fixture",
            "--fixture",
            "--out",
            str(dest.parent / "portable_fixture"),
            "--seconds-limit",
            "60",
            "--mem-gib-limit",
            "2",
        ],
    ]
    for command in checks:
        subprocess.run(command, cwd=unrelated, env=env, check=True)
    report = dict(
        status="passed",
        platform=sys.platform,
        python=sys.version,
        source_files=len(selected),
        copy=str(dest),
        cwd=str(unrelated),
        checks=checks,
        private_inputs_hydrated=False,
        scope="same-Mac copied source and new locked offline virtual environment; not Linux/remote acceptance",
    )
    (repo / "reports/local_review_20260923/portability.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
