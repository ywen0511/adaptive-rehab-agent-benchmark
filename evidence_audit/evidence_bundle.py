"""Offline minimal manuscript-evidence inventory. Never copies or uploads payloads."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import stat
import subprocess
from pathlib import Path

from evidence_audit.report_manifest import digest
from rehab_benchmark.delivery import SECRET_PATTERNS, checked, safe_relative

REQUIRED = {
    "paper_source",
    "paper_pdf",
    "environment",
    "input_provenance",
    "fixed_acceptance",
    "closed_acceptance",
    "aggregate_acceptance",
    "asset_acceptance",
}
OPTIONAL = {"build_log", "visual_review", "raw_evidence", "other_evidence"}
FORBIDDEN = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "site-packages",
    "node_modules",
    "venv",
    "virtualenv",
    "env",
    ".ssh",
    ".huggingface",
}
SUFFIXES = {
    ".json",
    ".jsonl",
    ".csv",
    ".parquet",
    ".sqlite",
    ".db",
    ".txt",
    ".log",
    ".sha256",
    ".md",
    ".tex",
    ".bib",
    ".sty",
    ".cls",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
}
MAX_BYTES = 2 * 1024**3
MAX_FILES = 20000
CONTROL_JSON_BYTES = 8 * 1024**2
ROLE_RECEIPT_JSON_BYTES = 16 * 1024**2
MAX_JSON_DEPTH = 128
ROLE_SUFFIXES = {".bbl": {"paper_source"}, ".py": {"other_evidence"}}
LIMITATION = (
    "Minimal local evidence bundle only. Hashes bind bytes to the separately trusted manifest; "
    "not scientific acceptance, authentication of the generating process, complete raw-study delivery, "
    "visual inspection, remote delivery, or upload authorization. Pattern scans are not a privacy proof."
)


def read_json(path, *, role_receipt=False):
    limit = ROLE_RECEIPT_JSON_BYTES if role_receipt else CONTROL_JSON_BYTES
    kind = "role receipt" if role_receipt else "control file"
    before = path.stat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("JSON input must be a regular file")
    if before.st_size > limit:
        raise ValueError(f"JSON {kind} exceeds {limit // 1024**2} MiB")

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    def nonfinite(value):
        raise ValueError("Non-finite JSON value refused")

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            nonfinite(value)
        return number

    # Bound the actual read too, including a file growing after the first stat.
    with path.open("rb") as stream:
        content = stream.read(limit + 1)
    after = path.stat()
    if len(content) > limit:
        raise ValueError(f"JSON {kind} exceeds {limit // 1024**2} MiB")
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
        after.st_size,
        after.st_mtime_ns,
        after.st_ino,
    ):
        raise ValueError("JSON input changed while reading")
    if any(pattern.search(content) for pattern in SECRET_PATTERNS):
        raise ValueError("Credential-shaped control content refused; content not logged")
    # Explicit depth bound, independent of Python's changing C-parser recursion behavior.
    depth, in_string, escaped = 0, False, False
    for byte in content:
        if in_string:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                in_string = False
        elif byte == 34:
            in_string = True
        elif byte in (91, 123):
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise ValueError("JSON nesting exceeds 128 levels")
        elif byte in (93, 125):
            depth -= 1
    try:
        return json.loads(
            content, object_pairs_hook=unique, parse_constant=nonfinite, parse_float=finite_float
        )
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds parser safety limit") from exc


def forbidden(name):
    parts = Path(name).parts
    return (
        any(
            p in FORBIDDEN or p.startswith((".venv", ".cache", ".bootstrap", ".env")) for p in parts
        )
        or Path(name).suffix in {".token", ".pem", ".key", ".pyc"}
        or Path(name).name == "pyvenv.cfg"
    )


def fingerprint(path, roles=()):
    suffix = path.suffix.lower()
    if suffix not in SUFFIXES and not (set(roles) & ROLE_SUFFIXES.get(suffix, set())):
        raise ValueError("Unsupported artifact type; archives/executables are not accepted")
    before = path.stat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("Only regular files are accepted")
    if before.st_size > MAX_BYTES:
        raise ValueError("Artifact exceeds byte budget")
    sha, tail = hashlib.sha256(), b""
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024**2), b""):
            if any(pattern.search(tail + chunk) for pattern in SECRET_PATTERNS):
                raise ValueError("Credential-shaped content refused; content not logged")
            sha.update(chunk)
            tail = chunk[-512:]
    after = path.stat()
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
        after.st_size,
        after.st_mtime_ns,
        after.st_ino,
    ):
        raise ValueError("Artifact changed while hashing")
    return dict(size_bytes=before.st_size, sha256=sha.hexdigest())


def provenance(source):
    if not isinstance(source, dict) or not re.fullmatch(r"[0-9a-f]{40}", source.get("commit", "")):
        raise ValueError("Full producer commit required")
    for name in ("branch", "basis"):
        value = source.get(name)
        if (
            not isinstance(value, str)
            or not value.strip()
            or value.strip().lower().strip("<>") in {"unavailable", "unknown", "pending"}
        ):
            raise ValueError("Producer branch and provenance basis must be explicit")
    if type(source.get("dirty")) is not bool:
        raise ValueError("Producer dirty status must be an actual boolean, not unknown")
    if source["dirty"] and not re.fullmatch(
        r"[0-9a-f]{64}", source.get("code_snapshot_sha256", "")
    ):
        raise ValueError(
            "Dirty producer source needs an independently retained code snapshot digest"
        )


def packaging_source(repo):
    def git(*args):
        return (
            subprocess.check_output(
                ["git", "-C", str(repo), *args], stderr=subprocess.DEVNULL, timeout=10
            )
            .decode()
            .strip()
        )

    commit = git("rev-parse", "HEAD")
    branch = git("branch", "--show-current") or "detached@" + commit
    return dict(
        commit=commit,
        branch=branch,
        dirty=bool(git("status", "--porcelain")),
        role="packager checkout only, not retrospective producer provenance",
    )


def inspect_role_files(root, rows):
    roles = {role for row in rows for role in row["roles"]}
    if REQUIRED - roles:
        raise ValueError("Missing required artifact roles: " + ", ".join(sorted(REQUIRED - roles)))
    if not any("paper_source" in r["roles"] and Path(r["path"]).name == "main.tex" for r in rows):
        raise ValueError("Manuscript main.tex required")
    for role in REQUIRED - {"paper_source"}:
        members = [r for r in rows if role in r["roles"]]
        if len(members) != 1:
            raise ValueError("Each PDF/environment/acceptance role requires one explicit file")
        path = checked(root, members[0]["path"])
        if role == "paper_pdf":
            with path.open("rb") as f:
                if path.suffix != ".pdf" or not f.read(8).startswith(b"%PDF-"):
                    raise ValueError("Paper PDF header missing (header is not layout acceptance)")
        else:
            value = read_json(path, role_receipt=True)
            if path.suffix != ".json" or not isinstance(value, dict) or not value:
                raise ValueError("Machine-readable nonempty JSON object required for " + role)
    # Retain failed receipts too: presence/hash checking must not turn their status into pass.


def build(root, selection, repo):
    root = Path(root).resolve()
    if (
        not isinstance(selection, dict)
        or selection.get("schema") != "manuscript_evidence_selection_v1"
    ):
        raise ValueError("Unknown selection schema")
    provenance(selection.get("generation_source"))
    rows, excluded, selections, total = {}, [], set(), 0
    for item in selection.get("artifacts", []):
        name, role = item["path"], item["role"]
        safe_relative(name)
        if forbidden(name) or role not in REQUIRED | OPTIONAL or (name, role) in selections:
            raise ValueError("Forbidden, duplicate or unknown artifact selection")
        selections.add((name, role))
        selected = root / name
        for parent in (selected, *selected.parents):
            if parent == root.parent:
                break
            if parent.is_symlink():
                raise ValueError("Symlinks are forbidden")
        if not selected.exists():
            raise ValueError("Selected artifact is missing: " + name)
        paths = []
        if selected.is_dir():
            if (selected / "pyvenv.cfg").exists():
                raise ValueError("Selected directory is a virtual environment")
            for directory, dirs, files in os.walk(selected, followlinks=False):
                for child in list(dirs) + files:
                    p = Path(directory) / child
                    rel = p.relative_to(root).as_posix()
                    if p.is_symlink():
                        raise ValueError("Symlinks are forbidden")
                    if forbidden(rel) or (p.is_dir() and (p / "pyvenv.cfg").exists()):
                        excluded.append(dict(path=rel, reason="environment/cache/credential path"))
                        if child in dirs:
                            dirs.remove(child)
                        continue
                    if p.is_file():
                        paths.append(p)
                    if len(paths) > MAX_FILES:
                        raise ValueError("File count budget exceeded")
        else:
            paths = [selected]
        for p in paths:
            rel = p.relative_to(root).as_posix()
            if rel not in rows:
                if total + p.stat().st_size > MAX_BYTES:
                    raise ValueError("Bundle byte budget exceeded")
                rows[rel] = dict(path=rel, roles=[], **fingerprint(p, (role,)))
                total += rows[rel]["size_bytes"]
            rows[rel]["roles"].append(role)
            rows[rel]["roles"] = sorted(set(rows[rel]["roles"]))
            if len(rows) > MAX_FILES or total > MAX_BYTES:
                raise ValueError("Bundle count/byte budget exceeded")
    entries = sorted(rows.values(), key=lambda r: r["path"])
    inspect_role_files(root, entries)
    return dict(
        schema="manuscript_evidence_bundle_v1",
        status="local_inventory_not_semantic_acceptance",
        generation_source=selection["generation_source"],
        packaging_source=packaging_source(repo),
        entries=entries,
        excluded=excluded,
        file_count=len(entries),
        total_size_bytes=sum(r["size_bytes"] for r in entries),
        destination="private HF adaptive-rehab-research/adaptive-rehab-runs; transfer requires separate approval",
        remote_revision=None,
        json_read_limits_bytes=dict(
            control=CONTROL_JSON_BYTES, role_receipt=ROLE_RECEIPT_JSON_BYTES
        ),
        provenance_verification="declared_only_not_runtime_authentication",
        limitation=LIMITATION,
    )


def validate(root, manifest, expected):
    root = Path(root).resolve()
    if not re.fullmatch(r"[0-9a-f]{64}", expected) or digest(manifest) != expected:
        raise ValueError("Separately trusted manifest SHA-256 is missing or mismatched")
    value = read_json(manifest)
    if not isinstance(value, dict) or value.get("schema") != "manuscript_evidence_bundle_v1":
        raise ValueError("Unknown manifest schema")
    provenance(value.get("generation_source"))
    rows, seen, total = value["entries"], set(), 0
    if not isinstance(rows, list) or not rows or len(rows) > MAX_FILES:
        raise ValueError("Empty or excessive file inventory")
    for row in rows:
        name = row["path"]
        if (
            type(row.get("size_bytes")) is not int
            or row["size_bytes"] < 0
            or not isinstance(row.get("roles"), list)
        ):
            raise ValueError("Invalid file metadata types")
        if (
            name in seen
            or forbidden(name)
            or not row["roles"]
            or set(row["roles"]) - REQUIRED - OPTIONAL
        ):
            raise ValueError("Duplicate, forbidden or unknown artifact role/path")
        seen.add(name)
        path = checked(root, name)
        for parent in path.parents:
            if (parent / "pyvenv.cfg").exists():
                raise ValueError("Virtual environment payload refused")
            if parent == root:
                break
        if fingerprint(path, row["roles"]) != {k: row[k] for k in ("sha256", "size_bytes")}:
            raise ValueError("Artifact size/hash mismatch: " + name)
        total += row["size_bytes"]
        if total > MAX_BYTES:
            raise ValueError("Bundle exceeds byte budget")
    if (
        type(value["file_count"]) is not int
        or type(value["total_size_bytes"]) is not int
        or value["file_count"] != len(rows)
        or value["total_size_bytes"] != total
    ):
        raise ValueError("Inventory counts disagree")
    inspect_role_files(root, rows)
    return dict(
        status="listed_bytes_verified_not_semantic_acceptance",
        files=len(rows),
        manifest_sha256=expected,
        provenance_verification="declared_only_not_runtime_authentication",
        limitation=LIMITATION,
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("operation", choices=("build", "validate"))
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--selection", type=Path)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--expected-manifest-sha256")
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    a = ap.parse_args(argv)
    if a.out.resolve().is_relative_to(a.root.resolve()) or a.out.exists():
        raise ValueError("Use a new output outside all selected source artifacts")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        if a.operation == "build":
            if a.selection is None:
                raise ValueError("--selection required")
            result = build(a.root, read_json(a.selection), a.repo)
        else:
            if a.manifest is None or a.expected_manifest_sha256 is None:
                raise ValueError(
                    "--manifest and independently trusted --expected-manifest-sha256 required"
                )
            result = validate(a.root, a.manifest, a.expected_manifest_sha256)
        ok = True
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        result = dict(
            status="failed", error_type=type(exc).__name__, error=str(exc), limitation=LIMITATION
        )
        ok = False
    with a.out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(result["status"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
