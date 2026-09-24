"""Audit report bytes and add a new snapshot; never rewrite old manifests or evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath


def digest(path):
    sha = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def audit(repo, manifest):
    repo, manifest = Path(repo).resolve(), Path(manifest).resolve()
    rows, restricted, seen = [], [], set()
    for line in manifest.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            raise ValueError("Invalid manifest line")
        expected, name = match.groups()
        if name.startswith(("RESTRICTED:", "RESTRICTED-TREE:")):
            restricted.append(dict(reference=name, sha256=expected, status="not_verified"))
            continue
        rel = PurePosixPath(name)
        if (
            rel.is_absolute()
            or ".." in rel.parts
            or not rel.parts
            or rel.parts[0] != "reports"
            or str(rel) != name
            or name in seen
        ):
            raise ValueError("Unsafe, non-report or duplicate manifest path")
        seen.add(name)
        path = repo / name
        if not path.resolve().is_relative_to(repo / "reports") or path.is_symlink():
            raise ValueError("Report path escapes allowed root or is a symlink")
        actual = digest(path) if path.is_file() else None
        rows.append(
            dict(
                path=name,
                expected_sha256=expected,
                actual_sha256=actual,
                status="missing"
                if actual is None
                else "match"
                if actual == expected
                else "mismatch",
            )
        )
    if not rows:
        raise ValueError("No sanitized report entries; cannot pass empty evidence")
    return dict(
        schema="report_byte_audit_v1",
        scope="sanitized report bytes only",
        source_manifest_sha256=digest(manifest),
        entries=rows,
        restricted_references=restricted,
        counts={
            status: sum(r["status"] == status for r in rows)
            for status in ("match", "mismatch", "missing")
        },
        verdict="pass" if all(r["status"] == "match" for r in rows) else "fail",
        limitation="A new byte snapshot is not original-data authentication, scientific acceptance or resolution of restricted evidence.",
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    a = ap.parse_args(argv)
    repo, out, manifest = a.repo.resolve(), a.out_dir.resolve(), a.manifest.resolve()
    if (
        not out.is_relative_to(repo / "reports")
        or out == repo / "reports"
        or out.is_relative_to(manifest.parent)
    ):
        raise ValueError("Use a separate NEW report supplement directory")
    result = audit(repo, manifest)
    if any(out.is_relative_to((repo / r["path"]).parent) for r in result["entries"]):
        raise ValueError("Output would alter an input report directory")
    out.mkdir(parents=True, exist_ok=False)
    with (out / "ORIGINAL_AUDIT.json").open("x") as f:
        f.write(json.dumps(result, indent=2) + "\n")
    # Only complete current-byte inventories qualify for a snapshot.
    if not result["counts"]["missing"]:
        with (out / "CURRENT_BYTES.sha256").open("x") as f:
            f.write(
                "# Current sanitized report bytes, NOT repair/authentication of original evidence.\n"
            )
            f.write("# Original manifest SHA-256: " + result["source_manifest_sha256"] + "\n")
            for row in result["entries"]:
                f.write(f"{row['actual_sha256']}  {row['path']}\n")
    print(
        json.dumps(
            dict(verdict=result["verdict"], counts=result["counts"], restricted="not_verified")
        )
    )
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
