"""Local scope/privacy/link/protected-byte review; no Git mutations or remote operations."""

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
        raise ValueError("Never overwrite an earlier review")
    names = set(git("diff", "--name-only", "-z", "HEAD").decode().split("\0"))
    names |= set(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"))
    names.discard("")
    expected = {
        ".gitignore",
        "AGENTS.md",
        "README.md",
        "docs/README.md",
        "docs/RECEIPT_DELIVERY_ZT0927.md",
        "PROMPT_RECEIPT_FINISH_ZT0927.md",
        "evidence_audit/evidence_bundle.py",
        "evidence_audit/default_swap_figure.py",
        "evidence_audit/tests/test_receipt_delivery.py",
        "scripts/replay_evidence.py",
    }
    failures = []
    allowlisted = set(code_files(ROOT))
    unexpected = sorted(
        n
        for n in names
        if n not in expected and not n.startswith("reports/local_receipt_delivery_zt0927/")
    )
    if unexpected or names - allowlisted:
        failures.append(dict(unexpected=unexpected, not_allowlisted=sorted(names - allowlisted)))
    protected = {}
    for name in git("ls-files", "-z").decode().split("\0"):
        if name and (
            name.startswith(
                (
                    "reference/",
                    "reports/",
                    "paper2/",
                    "src/rehab_benchmark/",
                    "harness_attr/",
                    "configs/",
                    ".github/",
                )
            )
            or name in {"uv.lock", "pyproject.toml", ".python-version"}
        ):
            protected[name] = (
                digest(ROOT / name) == hashlib.sha256(git("show", "HEAD:" + name)).hexdigest()
            )
    if not all(protected.values()):
        failures.append(dict(protected_changes=[n for n, ok in protected.items() if not ok]))
    check_policy(ROOT)
    links = []
    for name in sorted(names):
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
    ledger = [
        json.loads(line) for line in (REPORT / "checks/resources.jsonl").read_text().splitlines()
    ]
    # Retain the genuine first failure and explicitly require its corrected successor.
    expected_failed = {"targeted_01"}
    actual_failed = {r["label"] for r in ledger if r["returncode"] != 0}
    seconds = sum(r["seconds"] for r in ledger)
    if actual_failed != expected_failed or not any(
        r["label"] == "targeted_02" and r["returncode"] == 0 for r in ledger
    ):
        failures.append(dict(unexpected_failed_checks=sorted(actual_failed)))
    if seconds > 1200 or any(r["status"] != "completed" for r in ledger):
        failures.append(dict(reason="resource limit or incomplete supervised check"))
    result = dict(
        status="passed" if not failures else "failed",
        failures=failures,
        base=git("rev-parse", "HEAD").decode().strip(),
        branch=git("branch", "--show-current").decode().strip(),
        candidate_files=[
            dict(path=p, size_bytes=(ROOT / p).stat().st_size, sha256=digest(ROOT / p))
            for p in sorted(names)
        ],
        protected_files=protected,
        relative_links=links,
        environment=snapshot(ROOT),
        supervised_seconds=seconds,
        peak_tree_rss_bytes=max(r["peak_tree_rss_bytes"] for r in ledger),
        preserved_failed_attempts=sorted(actual_failed),
        limitation="Current bytes/privacy-pattern/scope checks only, not a privacy proof, runtime provenance authentication, empirical acceptance or remote delivery. Receipt excludes its own hash.",
    )
    with a.out.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(
        json.dumps(
            {
                k: result[k]
                for k in ("status", "failures", "supervised_seconds", "peak_tree_rss_bytes")
            }
        )
    )
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
