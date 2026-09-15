"""Snapshot the exact follow-up source into the restricted run bundle with provenance.

The snapshot is uncommitted working-tree source: it is identified by its SHA-256 inventory, not by
the base Git commit.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.metadata as md
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from followup24.audit_evidence import sha256_file, write_json


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--dest", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.dest.exists():
        raise SystemExit("snapshot destination exists; never overwrite")
    src = args.repo / "followup24"
    files = sorted(p for p in src.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    for p in files:
        target = args.dest / "followup24" / p.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)

    def git(*cmd):
        return subprocess.run(["git", "-C", str(args.repo), *cmd], capture_output=True, text=True).stdout

    write_json(args.dest / "SOURCE_MANIFEST.json", {
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "identity": "uncommitted working-tree snapshot identified by SHA-256 inventory, NOT by base_commit",
        "base_commit": git("rev-parse", "HEAD").strip(),
        "git_status_porcelain": git("status", "--porcelain").splitlines(),
        "tracked_diff_stat": git("diff", "--stat").splitlines(),
        "files": {str(p.relative_to(args.repo)): sha256_file(p) for p in files},
        "plan_sha256": sha256_file(args.repo / "NEXT_STEP_PLAN.md"),
        "uv_lock_sha256": sha256_file(args.repo / "uv.lock"),
        "python": sys.version, "platform": platform.platform(),
        "distributions": sorted(f"{d.metadata['Name']}=={d.version}" for d in md.distributions()),
        "input_revision": "adaptive-rehab-research/adaptive-rehab-inputs@ba9e1b0b9551f31f19f8ca5a54a3a675bc06a9bd",
        "model_revisions": None, "remote_revision": None,
    })
    print(json.dumps({"files": len(files)}))


if __name__ == "__main__":
    main()
