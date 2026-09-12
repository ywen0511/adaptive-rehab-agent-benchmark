#!/usr/bin/env python3
"""Upload a validated run to immutable Hugging Face commits.

The command is a dry run unless ``--execute`` is supplied. Destinations must match
the owner-approved registry, and actual remote visibility must be private.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.execute:
        raise SystemExit(
            "ZERO-COST LOCK: remote upload is not released. Use the prepared local "
            "payloads and docs/ZERO_COST_HANDOFF.md; no credentials were consulted."
        )
    run_dir = args.run_dir.resolve()
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_run.py"), str(run_dir)],
        check=True,
    )
    config = json.loads((ROOT / "configs/remotes.json").read_text(encoding="utf-8"))
    remote = config["hugging_face"]
    if remote["visibility"] != "private":
        raise SystemExit("Only private output publication is approved")
    dataset_repo = remote["output_dataset"]["repo_id"]
    model_repo = remote["output_model"]["repo_id"]
    if not dataset_repo or not model_repo:
        raise SystemExit("Configure the confirmed HF output repository IDs before publication")
    for env_name, repo_id in (
        ("HF_OUTPUT_DATASET_REPO_ID", dataset_repo),
        ("HF_OUTPUT_MODEL_REPO_ID", model_repo),
    ):
        if os.environ.get(env_name) and os.environ[env_name] != repo_id:
            raise SystemExit(f"{env_name} disagrees with configs/remotes.json")
    plan = {
        "run_dir": str(run_dir),
        "dataset_repo": dataset_repo,
        "model_repo": model_repo,
        "private": True,
        "execute": args.execute,
    }
    print(json.dumps(plan, indent=2))
    if not args.execute:
        print("DRY RUN: pass --execute after reviewing repositories and data permissions")
        return 0

    from huggingface_hub import HfApi

    api = HfApi(token=required_env("HF_TOKEN"))
    # Verify both pre-created destinations before sending any potentially sensitive bytes.
    for repo_id, repo_type in ((dataset_repo, "dataset"), (model_repo, "model")):
        if not api.repo_info(repo_id=repo_id, repo_type=repo_type).private:
            raise SystemExit(f"Refusing to upload to a non-private {repo_type} repository")
    data_commit = api.upload_folder(
        repo_id=dataset_repo,
        repo_type="dataset",
        folder_path=run_dir,
        path_in_repo=f"runs/{run_dir.name}",
        commit_message=f"Publish benchmark run {run_dir.name}",
    )
    model_commit = None
    checkpoint_dir = run_dir / "checkpoints"
    if checkpoint_dir.is_dir() and any(checkpoint_dir.rglob("*")):
        model_commit = api.upload_folder(
            repo_id=model_repo,
            repo_type="model",
            folder_path=checkpoint_dir,
            path_in_repo=f"runs/{run_dir.name}/checkpoints",
            commit_message=f"Publish checkpoints for {run_dir.name}",
        )
    print(
        json.dumps(
            {
                "dataset_repo": dataset_repo,
                "dataset_commit": getattr(data_commit, "oid", None),
                "model_repo": model_repo if model_commit else None,
                "model_commit": getattr(model_commit, "oid", None) if model_commit else None,
            },
            indent=2,
        )
    )
    print("Verify remote downloads and hashes before setting run status to complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
