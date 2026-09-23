"""Create a NEW local integrity receipt; no credential access or publication."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from evidence_audit.environment_snapshot import snapshot


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--report", type=Path, required=True)
    a = ap.parse_args(argv)
    repo = Path(__file__).resolve().parents[1]
    out = a.report.resolve()
    if not out.is_relative_to(repo / "reports") or not out.is_dir():
        raise ValueError("existing local report directory required")
    target = out / "FINAL_VERIFICATION.json"
    if target.exists():
        raise FileExistsError("preserve prior verification; choose a new report version")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, timeout=30).decode().strip()

    base = git("rev-parse", "HEAD")
    unchanged = []
    protected = git("ls-files", "reference").splitlines()
    protected += ["uv.lock", "configs/execution_policy.json", "configs/remotes.json"]
    # Every historical report and manuscript file must remain byte-identical.
    protected += git("ls-files", "reports", "paper2").splitlines()
    for name in protected:
        data = (repo / name).read_bytes()
        original = subprocess.check_output(["git", "show", f"HEAD:{name}"], cwd=repo, timeout=30)
        if data != original:
            raise ValueError(f"protected historical file changed: {name}")
        unchanged.append(dict(path=name, sha256=hashlib.sha256(data).hexdigest()))
    ledger = [
        json.loads(line) for line in (out / "checks/resources.jsonl").read_text().splitlines()
    ]
    if sum(r["seconds"] for r in ledger) > 3600 or any(
        r["peak_tree_rss_bytes"] > 2 * 1024**3 for r in ledger
    ):
        raise ValueError("local planned resource boundary exceeded")
    names = set(git("diff", "--name-only").splitlines())
    names.update(git("ls-files", "--others", "--exclude-standard").splitlines())
    files = []
    for name in sorted(names):
        path = repo / name
        if path.name == "supervisor.lock" or not path.is_file():
            continue
        data = path.read_bytes()
        files.append(dict(path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
    receipt = dict(
        schema="local_completion_integrity_v1",
        base_commit=base,
        branch=git("branch", "--show-current"),
        code_state="uncommitted local changes",
        environment=snapshot(repo),
        protected_files=unchanged,
        changed_and_new_files=files,
        resource_summary=dict(
            commands=len(ledger),
            seconds=sum(r["seconds"] for r in ledger),
            peak_tree_rss_bytes=max(r["peak_tree_rss_bytes"] for r in ledger),
            failed_labels=[r["label"] for r in ledger if r["returncode"] != 0],
        ),
        gpu_jobs=0,
        real_model_calls=0,
        paid_services=0,
        uploads=0,
        commits=0,
        pushes=0,
        limitations=[
            "Self-generated integrity receipt, not original evidence authentication.",
            "Private payloads absent; reference manifests, not all reference payloads, verified.",
            "Real fixed-history/closed-loop numerical acceptance still requires producer evidence.",
            "This receipt excludes itself to avoid a recursive hash.",
        ],
    )
    with target.open("x") as f:
        f.write(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(
        json.dumps(
            dict(files=len(files), protected=len(unchanged), resource=receipt["resource_summary"])
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
