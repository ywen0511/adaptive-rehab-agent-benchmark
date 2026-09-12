#!/usr/bin/env python3
"""Verify every copied adaptive-SSM bundle file against its frozen manifest."""

from __future__ import annotations

import hashlib
import json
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
    if not MANIFEST.is_file():
        raise SystemExit(f"MISSING MANIFEST: {MANIFEST}")
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    failures: list[str] = []
    aggregate = hashlib.sha256()
    total = 0
    for item in payload["files"]:
        path = BUNDLE / item["path"]
        if not path.is_file():
            failures.append(f"missing: {item['path']}")
            continue
        size = path.stat().st_size
        if size != item["size_bytes"]:
            failures.append(f"size: {item['path']} expected={item['size_bytes']} actual={size}")
            continue
        digest = sha256(path)
        if digest != item["sha256"]:
            failures.append(f"sha256: {item['path']}")
            continue
        total += size
        aggregate.update(f"{item['path']}\0{size}\0{digest}\n".encode())

    if total != payload["total_size_bytes"]:
        failures.append(f"total size expected={payload['total_size_bytes']} verified={total}")
    if aggregate.hexdigest() != payload["aggregate_sha256"]:
        failures.append("aggregate sha256 mismatch")
    if failures:
        print("BUNDLE VERIFICATION FAILED")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(
        "BUNDLE VERIFICATION PASS "
        f"version={payload['bundle_version']} files={payload['file_count']} bytes={total}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
