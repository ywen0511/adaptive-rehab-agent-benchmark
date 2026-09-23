"""Record the current numerical environment without credentials, GPU probes or changes.

This is a provenance inventory, NOT a solver lock or proof that historical floats replay.
Run with the actual producer interpreter and the receiving interpreter separately.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as metadata
import json
import platform
import shutil
import sys
from pathlib import Path


def snapshot(repo):
    repo = Path(repo)
    packages = {}
    for dist in metadata.distributions():
        name = dist.metadata.get("Name")
        if name:
            packages[name.lower().replace("_", "-")] = dist.version
    return dict(
        schema="numerical_environment_inventory_v1",
        python=platform.python_version(),
        implementation=platform.python_implementation(),
        system=platform.system(),
        release=platform.release(),
        machine=platform.machine(),
        byteorder=sys.byteorder,
        packages=dict(sorted(packages.items())),
        git_available=shutil.which("git") is not None,
        source_sha256={
            str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
            for name in (
                "uv.lock",
                "pyproject.toml",
                ".python-version",
                "src/rehab_benchmark/model.py",
                "src/rehab_benchmark/environment.py",
                "src/rehab_benchmark/representations.py",
            )
            if (p := repo / name).is_file()
        },
        scope="Current installed package metadata only; no environment variables, credentials, GPU or network probes.",
        limitation="Not a dependency lock, BLAS/build fingerprint, original-run provenance or replay acceptance.",
    )


def differences(current, expected):
    changed = {}
    for key in (
        "python",
        "implementation",
        "system",
        "machine",
        "byteorder",
        "packages",
        "source_sha256",
    ):
        if current[key] != expected[key]:
            changed[key] = dict(expected=expected[key], observed=current[key])
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--compare", type=Path)
    ap.add_argument(
        "--require-git",
        action="store_true",
        help="Only for tasks actually needing Git; not numerical replay.",
    )
    a = ap.parse_args(argv)
    result = snapshot(a.repo)
    ok = not a.require_git or result["git_available"]
    if a.compare:
        expected = json.loads(a.compare.read_text())
        if expected.get("schema") != result["schema"]:
            raise ValueError("environment inventory schema mismatch")
        result["differences"] = differences(result, expected)
        ok = ok and not result["differences"]
    result["status"] = (
        "inventory_recorded" if not a.compare and ok else "match" if ok else "mismatch"
    )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x") as f:
        f.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(result["status"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
