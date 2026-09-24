"""Local candidate review; inventories only, never stages or publishes Git files."""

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
from rehab_benchmark.delivery import (  # noqa: E402
    MANIFESTS,
    SECRET_PATTERNS,
    check_policy,
    code_files,
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-name", default="DELIVERY_REVIEW.json")
    a = ap.parse_args()
    if Path(a.output_name).name != a.output_name or not a.output_name.endswith(".json"):
        raise ValueError("Use a simple JSON receipt filename")
    output = REPORT / a.output_name
    if output.exists():
        raise ValueError("Do not overwrite prior review")
    names = set(git("diff", "--name-only", "-z", "HEAD").decode().split("\0"))
    names |= set(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"))
    names.discard("")
    failures = []
    allowed = set(code_files(ROOT))
    rows = []
    for name in sorted(names):
        p = ROOT / name
        if not p.is_file() or p.is_symlink() or name not in allowed:
            failures.append(dict(path=name, reason="not in code-only delivery allowlist"))
            continue
        if any(pattern.search(p.read_bytes()) for pattern in SECRET_PATTERNS):
            failures.append(dict(path=name, reason="credential-shaped content; not printed"))
        if name.startswith(("outputs/", "reference/", "paper2/", "src/rehab_benchmark/")):
            failures.append(dict(path=name, reason="protected or restricted path changed"))
        rows.append(dict(path=name, sha256=sha(p), size_bytes=p.stat().st_size))
    link_checks = []
    for name in (
        "README.md",
        "docs/README.md",
        "docs/REPLAY_HANDOFF_ZT0925.md",
        "PROMPT_FINALIZE_DELIVERY_ZT0925.md",
        "reports/local_final_checks_zt0925/FINAL_REPORT.md",
    ):
        source = ROOT / name
        for target in re.findall(r"\]\(([^)]+)\)", source.read_text()):
            if "://" in target or target.startswith("#"):
                continue
            path = (source.parent / target.split("#")[0]).resolve()
            if path == output:
                link_checks.append(
                    dict(
                        source=name, target=target, receipt_self_link="created by this review write"
                    )
                )
                continue
            present = path.exists()
            link_checks.append(dict(source=name, target=target, exists=present))
            if not present:
                failures.append(dict(path=name, reason="broken local link", target=target))
    protected = [
        *MANIFESTS,
        "uv.lock",
        ".python-version",
        "pyproject.toml",
        "configs/execution_policy.json",
        "configs/remotes.json",
    ]
    protected_result = {}
    for name in protected:
        old = git("show", "HEAD:" + name)
        protected_result[name] = hashlib.sha256(old).hexdigest() == sha(ROOT / name)
    check_policy(ROOT)
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    # Inspect strings only; PyYAML's YAML 1.1 boolean `on` interpretation is avoided.
    manual_ci = (
        "  workflow_dispatch:" in workflow
        and "runs-on: [self-hosted, rehab-zero-cost]" in workflow
        and not re.search(r"^\s+(push|pull_request|schedule):", workflow, re.M)
    )
    ignored = [".venv-replay312/bin/python", "outputs/replay312_preflight_01/entry_receipt.json"]
    ignored_result = {
        p: subprocess.run(["git", "check-ignore", "-q", p], cwd=ROOT).returncode == 0
        for p in ignored
    }
    prior = []
    for line in (
        (ROOT / "reports/local_replay_handoff_zt0925/SOURCE_SHA256.txt").read_text().splitlines()
    ):
        old, name = line.split("  ", 1)
        current = sha(ROOT / name)
        if old != current:
            prior.append(dict(path=name, old_sha256=old, current_sha256=current))
    expected_prior = {
        ".gitignore",
        "README.md",
        "docs/REPLAY_HANDOFF_ZT0925.md",
        "evidence_audit/tests/test_local_acceptance.py",
    }
    if {r["path"] for r in prior} != expected_prior:
        failures.append(dict(reason="unexpected drift from prior source snapshot"))
    if not all(protected_result.values()) or not manual_ci or not all(ignored_result.values()):
        failures.append(dict(reason="protected bytes, CI or ignore gate failed"))
    result = dict(
        status="passed" if not failures else "failed",
        candidate_files=rows,
        file_count=len(rows),
        failures=failures,
        relative_link_checks=link_checks,
        protected_files=protected_result,
        manual_owner_gated_ci=manual_ci,
        ignored_staging=ignored_result,
        earlier_snapshot_intentional_differences=prior,
        limitation="Static secret patterns and manual review are not a proof that no sensitive content exists. Local paths/software metadata are included; no new private raw panels are intended. Inventory is pre-publication, not remote delivery.",
        authority="No commit, push, upload, credential lookup or remote permission change.",
    )
    with output.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(dict(status=result["status"], files=len(rows), failures=failures)))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
