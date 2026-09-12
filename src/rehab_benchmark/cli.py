"""Stable command entry points for the coding-agent implementation."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def verify() -> None:
    """Verify the frozen source bundle without importing historical pipeline code."""
    command = [sys.executable, str(ROOT / "scripts" / "verify_bundle.py")]
    subprocess.run(command, cwd=ROOT, check=True)
    from .data import verify_supplement

    manifest = verify_supplement()
    print(f"SUPPLEMENT VERIFICATION PASS version={manifest['bundle_version']}")
    from .data import verify_manuscript_supplement

    manifest = verify_manuscript_supplement()
    print(f"MANUSCRIPT SUPPLEMENT PASS version={manifest['bundle_version']}")


def evaluate() -> None:
    """Run only bounded offline CPU configurations; never a full evaluation."""
    from .evaluation import run

    parser = argparse.ArgumentParser(description="Bounded offline CPU development evaluator")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument(
        "--preflight-only",
        action="store_true",
        help="Validate and estimate without creating outputs or running experiments",
    )
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text())
        if args.preflight_only:
            from .evaluation import validate_config
            from .feasibility import validate_study

            validate_config(config)
            print(
                json.dumps(
                    validate_study(config)
                    if config["mode"] == "feasibility"
                    else {"status": "valid_bounded_cpu_config"},
                    indent=2,
                )
            )
            return
        print(run(config))
    except (ValueError, KeyError) as error:
        raise SystemExit(f"Configuration/evaluation rejected: {error}") from None


def replay() -> None:
    from .evaluation import replay as replay_run

    parser = argparse.ArgumentParser(
        description="Offline action/outcome replay with hash verification"
    )
    parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args()
    count = replay_run(args.run_dir)
    print(f"REPLAY PASS transitions={count}")


def publish() -> None:
    """Placeholder until schema validation and remote hash verification are implemented."""
    raise SystemExit(
        "rehab-publish is not implemented. Implement output validation and explicit "
        "Hugging Face authorization before enabling publication."
    )
