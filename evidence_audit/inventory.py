"""Inventory the audit's inputs by role, source, revision, size, hash, sensitivity and availability.

Restricted artefacts are recorded by repository-relative path and hash only; their contents are
never copied into the small reviewed report directory, and absolute machine paths stay out of it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

# role -> (glob patterns, sensitivity). "restricted" means patient-derived or raw per-episode
# material that stays in private staging; "aggregate" is publication-reviewable.
ROLES = {
    "harness_attr_aggregate": (["reports/harness_attr/*/*.csv", "reports/harness_attr/*/*.json",
                                "reports/harness_attr/*/*.md", "reports/harness_attr/*/*.jsonl"],
                               "aggregate"),
    "followup24_reports": (["reports/followup24/*/FINAL_REPORT.md", "reports/followup24/*/*.csv"],
                           "aggregate"),
    "analysis_code": (["harness_attr/*.py", "harness_attr/ops/*.sh", "followup24/*.py"], "code"),
    "manuscript": (["paper2/*.tex", "paper2/*.bib", "paper2/tables/*.tex", "paper2/results.txt"],
                   "aggregate"),
    "journals_restricted": (["outputs/runs/*/journals/*.sqlite"], "restricted"),
    "records_restricted": (["outputs/runs/*/*.restricted.json", "outputs/runs/*/*.restricted.csv"],
                           "restricted"),
    "public_env_episodes": (["outputs/runs/*/balrog/**/*_run_*.json"], "public_env_raw"),
    "policy": (["configs/execution_policy.json", "AGENTS.md", "NEXT_STEP_PLAN_20260920.md"],
               "aggregate"),
}


def sha256(path: Path, cap_bytes: int = 512 * 1024 * 1024) -> tuple[str, int]:
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            n += len(chunk)
            if n > cap_bytes:
                return "sha256-skipped-oversize", n
            h.update(chunk)
    return h.hexdigest(), n


def git_revision(repo: Path) -> dict:
    def run(args):
        try:
            return subprocess.run(args, cwd=repo, capture_output=True, text=True,
                                  timeout=30).stdout.strip()
        except Exception:
            return ""
    return {"head": run(["git", "rev-parse", "HEAD"]),
            "branch": run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
            "origin_zt_0917": run(["git", "rev-parse", "origin/zt_0917"]),
            "dirty_files": [l for l in run(["git", "status", "--porcelain"]).splitlines() if l]}


def build(repo: Path, run_id: str, out: Path, sample_limit: int = 400) -> dict:
    repo = Path(repo)
    entries, counts = [], {}
    for role, (patterns, sensitivity) in ROLES.items():
        files = []
        for pat in patterns:
            files.extend(sorted(repo.glob(pat)))
        counts[role] = {"matched": len(files), "sensitivity": sensitivity, "hashed": 0,
                        "total_bytes": 0}
        # Large per-episode collections are sampled for hashing; the count is still exact, and the
        # sampling is recorded so a reader knows the coverage of the integrity check.
        to_hash = files if len(files) <= sample_limit else files[:sample_limit]
        for f in files:
            try:
                counts[role]["total_bytes"] += f.stat().st_size
            except OSError:
                pass
        for f in to_hash:
            try:
                digest, size = sha256(f)
            except OSError as exc:
                entries.append({"role": role, "path": str(f.relative_to(repo)),
                                "sensitivity": sensitivity, "available": False,
                                "error": type(exc).__name__})
                continue
            counts[role]["hashed"] += 1
            entries.append({"role": role, "path": str(f.relative_to(repo)),
                            "sensitivity": sensitivity, "available": True,
                            "bytes": size, "sha256": digest})
    inv = {"run_id": run_id, "repository_revision": git_revision(repo),
           "roles": counts, "hash_sample_limit": sample_limit,
           "note": ("Restricted and public_env_raw entries are referenced by repository-relative "
                    "path and hash only; contents remain in private staging."),
           "entries": entries}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(inv, indent=1, sort_keys=True))
    return inv


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    inv = build(a.repo, a.run_id, a.out)
    print(json.dumps({"roles": {k: {"matched": v["matched"], "hashed": v["hashed"],
                                    "MiB": round(v["total_bytes"] / 1048576, 1),
                                    "sensitivity": v["sensitivity"]}
                                for k, v in inv["roles"].items()},
                      "dirty": len(inv["repository_revision"]["dirty_files"])}, indent=1))


if __name__ == "__main__":
    main()
