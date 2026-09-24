"""Final local scope/hash/link review; never stages, commits or uploads."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from evidence_audit.environment_snapshot import snapshot  # noqa: E402
from evidence_audit.report_manifest import digest  # noqa: E402
from rehab_benchmark.delivery import check_policy, code_files  # noqa: E402


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        raise ValueError("Do not overwrite a review receipt")
    changed = set(git("diff", "--name-only", "-z", "HEAD").decode().split("\0"))
    changed |= set(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"))
    changed.discard("")
    allowed = set(code_files(ROOT))  # Includes credential-pattern and size scans.
    expected = {
        ".gitignore",
        "README.md",
        "AGENTS.md",
        "docs/README.md",
        "docs/ARTIFACT_ACCEPTANCE_ZT0926.md",
        "PROMPT_ARTIFACT_FINISH_ZT0926.md",
        "evidence_audit/evidence_bundle.py",
        "evidence_audit/manuscript_acceptance.py",
        "evidence_audit/tests/test_artifact_acceptance.py",
        "evidence_audit/tests/test_local_acceptance.py",
        "scripts/replay_evidence.py",
    }
    unexpected = sorted(
        p
        for p in changed
        if p not in expected and not p.startswith("reports/local_artifact_acceptance_zt0926/")
    )
    failures = []
    if unexpected or changed - allowed:
        failures.append(
            dict(unexpected_paths=unexpected, not_allowlisted=sorted(changed - allowed))
        )
    protected = {}
    for name in git("ls-files", "-z").decode().split("\0"):
        if not name:
            continue
        if name.startswith(
            ("reference/", "paper2/", "src/rehab_benchmark/", "configs/", ".github/", "reports/")
        ) or name in {"uv.lock", "pyproject.toml", ".python-version"}:
            protected[name] = hashlib.sha256(git("show", "HEAD:" + name)).hexdigest() == digest(
                ROOT / name
            )
    if not all(protected.values()):
        failures.append(dict(protected_changes=[k for k, v in protected.items() if not v]))
    check_policy(ROOT)
    links = []
    for name in sorted(changed):
        if not name.endswith(".md"):
            continue
        path = ROOT / name
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if "://" in target or target.startswith("#"):
                continue
            dest = (path.parent / target.split("#")[0]).resolve()
            exists = dest.exists() or dest == a.out.resolve()
            links.append(dict(source=name, target=target, exists=exists))
            if not exists:
                failures.append(dict(broken_link=name, target=target))
    records = [
        json.loads(line) for line in (REPORT / "checks/resources.jsonl").read_text().splitlines()
    ]
    seconds = sum(r["seconds"] for r in records)
    if seconds > 1200 or any(r["status"] != "completed" or r["returncode"] for r in records):
        failures.append(dict(reason="resource ledger exceeded or failed command remains"))
    result = dict(
        status="passed" if not failures else "failed",
        failures=failures,
        base=git("rev-parse", "HEAD").decode().strip(),
        branch=git("branch", "--show-current").decode().strip(),
        candidate_files=[
            dict(path=p, sha256=digest(ROOT / p), size_bytes=(ROOT / p).stat().st_size)
            for p in sorted(changed)
        ],
        protected_files=protected,
        relative_link_checks=links,
        environment=snapshot(ROOT),
        supervised_seconds=seconds,
        peak_sampled_tree_rss_bytes=max(r["peak_tree_rss_bytes"] for r in records),
        limitation="Current local bytes only. Not authentication, visual review, remote delivery, privacy proof or new authority. This receipt cannot hash itself.",
    )
    with a.out.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(
        json.dumps(
            dict(
                status=result["status"],
                candidate_files=len(changed),
                protected_files=len(protected),
                supervised_seconds=seconds,
                failures=failures,
            )
        )
    )
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
