#!/usr/bin/env python3
"""Maintainer utility to inventory the copied adaptive-SSM bundle.

Do not run this to conceal a verification failure. Rebuilding the manifest is appropriate
only when intentionally creating a new, reviewed source-bundle version.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "reference" / "adaptive_visit_ssm"
MANIFEST = BUNDLE / "BUNDLE_MANIFEST.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True, help="New reviewed bundle version")
    parser.add_argument("--force", action="store_true", help="Replace an existing manifest")
    args = parser.parse_args()
    if MANIFEST.exists() and not args.force:
        raise SystemExit(f"Refusing to replace {MANIFEST}; pass --force for a reviewed update")

    files = []
    aggregate = hashlib.sha256()
    for path in sorted(p for p in BUNDLE.rglob("*") if p.is_file() and p != MANIFEST):
        relative = path.relative_to(BUNDLE).as_posix()
        size = path.stat().st_size
        digest = sha256(path)
        restricted_suffixes = {".csv", ".gz", ".joblib", ".parquet", ".pt"}
        restricted = (
            relative.startswith("data/")
            or "patient" in relative.lower()
            or (relative.startswith("results/") and path.suffix.lower() in restricted_suffixes)
        )
        record = {
            "path": relative,
            "size_bytes": size,
            "sha256": digest,
            "access": "restricted_pending_review" if restricted else "project_internal",
        }
        files.append(record)
        aggregate.update(f"{relative}\0{size}\0{digest}\n".encode())

    payload = {
        "schema_version": "adaptive_ssm_bundle_manifest_v1",
        "bundle_version": args.version,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_policy": "copied_read_only_no_source_modification",
        "redistribution_approved": False,
        "file_count": len(files),
        "total_size_bytes": sum(item["size_bytes"] for item in files),
        "aggregate_sha256": aggregate.hexdigest(),
        "files": files,
    }
    MANIFEST.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {MANIFEST.relative_to(ROOT)} with {len(files)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
