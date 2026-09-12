#!/usr/bin/env python3
"""Validate complete CPU run artifacts, schemas, tables and SHA-256 inventory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]


def validate(instance_path: Path, schema_path: Path) -> list[str]:
    instance = json.loads(instance_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [error.message for error in sorted(validator.iter_errors(instance), key=str)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    sys.path.insert(0, str(ROOT / "src"))
    from rehab_benchmark.artifacts import validate_run

    validate_run(run_dir)
    print(f"RUN VALIDATION PASS: {run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
