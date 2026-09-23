"""Structured local run artifacts and full inventory verification. Never uploads."""

from __future__ import annotations

import gzip
import importlib.metadata
import itertools
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from jsonschema import Draft202012Validator, FormatChecker

from .data import ROOT, json_hash, sha256

REQUIRED = (
    "config.resolved.yaml",
    "manifest.json",
    "metrics.json",
    "episode_metrics.parquet",
    "trajectories.parquet",
    "language_records.jsonl.gz",
    "llm_calls.jsonl.gz",
    "summary.csv",
    "summary.md",
    "stdout.log",
    "errors.jsonl",
    "episode_plan.json",
    "input_provenance.json",
    "paired_metrics.json",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def write_jsonl(path: Path, rows: list[dict], compressed: bool = False) -> None:
    contents = "".join(json.dumps(row, sort_keys=True, allow_nan=False) + "\n" for row in rows)
    if compressed:
        path.write_bytes(gzip.compress(contents.encode(), mtime=0))
    else:
        path.write_text(contents)


def environment_provenance() -> dict:
    def git(*args):
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
                timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain") if commit else None
    source_files = []
    for directory in ("src", "scripts", "schemas"):
        for path in sorted((ROOT / directory).rglob("*")):
            if path.suffix in {".py", ".json"}:
                source_files.append(
                    {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}
                )
    packages = {}
    for package in ("numpy", "pandas", "pyarrow", "pyyaml", "jsonschema"):
        packages[package] = importlib.metadata.version(package)
    return {
        "git": {
            "commit": commit or "UNCOMMITTED_NO_GIT",
            "dirty": commit is None or status is None or bool(status),
            "status_available": status is not None,
        },
        "source_files": source_files,
        "source_tree_sha256": json_hash(source_files),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "device": "cpu",
        "gpu_used": False,
        "llm_api_calls": 0,
        "packages": packages,
        "uv_lock_sha256": sha256(ROOT / "uv.lock") if (ROOT / "uv.lock").exists() else None,
    }


def file_inventory(run_dir: Path) -> list[dict]:
    if run_dir.is_symlink() or any(p.is_symlink() for p in run_dir.rglob("*")):
        raise ValueError("Run artifacts must not contain symlinks")
    return [
        {
            "path": p.relative_to(run_dir).as_posix(),
            "size_bytes": p.stat().st_size,
            "sha256": sha256(p),
            "remote_repo": None,
            "remote_revision": None,
        }
        for p in sorted(run_dir.rglob("*"))
        if p.is_file() and p != run_dir / "manifest.json"
    ]


def validate_run(run_dir: Path) -> dict:
    missing = [name for name in REQUIRED if not (run_dir / name).is_file()]
    if missing or not (run_dir / "checkpoints").is_dir():
        raise ValueError(f"Missing run files/directories: {missing}")
    for name, schema_name in (("manifest.json", "run_manifest"), ("metrics.json", "metrics")):
        schema = json.loads((ROOT / f"schemas/{schema_name}.schema.json").read_text())
        instance = json.loads((run_dir / name).read_text())
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(instance)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    if manifest["files"] != file_inventory(run_dir):
        raise ValueError("Run file inventory/hash mismatch")
    if manifest["status"] not in {"complete_local_unpublished", "failed"}:
        raise ValueError("CPU foundation cannot certify remote publication")
    resolved = yaml.safe_load((run_dir / "config.resolved.yaml").read_text())
    if json_hash(resolved) != manifest["config_sha256"]:
        raise ValueError("Resolved config hash mismatch")
    plan = json.loads((run_dir / "episode_plan.json").read_text())["episodes"]
    if json_hash(plan) != manifest["episode_plan_sha256"]:
        raise ValueError("Episode plan hash mismatch")
    metrics = json.loads((run_dir / "metrics.json").read_text())
    if metrics["run_id"] != manifest["run_id"]:
        raise ValueError("Metrics run ID mismatch")
    for name in ("episode_metrics.parquet", "trajectories.parquet"):
        frame = pd.read_parquet(run_dir / name)
        if frame.empty or set(frame.run_id) != {manifest["run_id"]}:
            raise ValueError(f"Empty or wrong-run table: {name}")
    trajectories = pd.read_parquet(run_dir / "trajectories.parquet")
    config = resolved["execution"]
    from .evaluation import validate_config

    validate_config(config)
    keys = ["episode_id", "seed", "policy_id", "representation"]
    expected = set(
        itertools.product(
            [e["key"] for e in plan], config["seeds"], config["policies"], config["representations"]
        )
    )
    actual = set(trajectories[keys].drop_duplicates().itertuples(index=False, name=None))
    episodes = pd.read_parquet(run_dir / "episode_metrics.parquet")
    episode_keys = list(episodes[keys].itertuples(index=False, name=None))
    if actual != expected or set(episode_keys) != expected or len(episode_keys) != len(expected):
        raise ValueError("Missing, duplicate or unexpected evaluation cells")
    horizons = {e["key"]: len(e["gaps"]) for e in plan}
    for column in ("outcome", "executed_action", "reward", "budget_before", "budget_after"):
        if not np.isfinite(trajectories[column]).all():
            raise ValueError(f"Nonfinite trajectory column: {column}")
    for _, g in trajectories.groupby(["episode_id", "seed", "policy_id", "representation"]):
        g = g.sort_values("step")
        if (
            g.step.tolist() != list(range(len(g)))
            or not bool(g.terminated.iloc[-1])
            or g.terminated.iloc[:-1].any()
            or g.truncated.any()
            or len(g) != horizons[g.episode_id.iloc[0]]
        ):
            raise ValueError("Incomplete trajectory")
        if (g.budget_after < 0).any() or (g.budget_before < g.budget_after).any():
            raise ValueError("Invalid budget trace")
        if g.budget_after.iloc[:-1].tolist() != g.budget_before.iloc[1:].tolist():
            raise ValueError("Discontinuous budget trace")
        if not np.allclose(g.reward, g.outcome / len(g), rtol=0, atol=1e-12):
            raise ValueError("Reward/utility timing mismatch")
    with gzip.open(run_dir / "language_records.jsonl.gz", "rt") as stream:
        language = [json.loads(line) for line in stream]
    expected_language = [
        {
            "episode_id": row.episode_id,
            "seed": row.seed,
            "policy_id": row.policy_id,
            "step": row.step,
            **json.loads(row.observation_before_action),
            "canonical_record_sha256": row.canonical_record_sha256,
        }
        for row in trajectories[trajectories.representation == "language_track_a"].itertuples()
    ]
    if language != expected_language:
        raise ValueError("Language cache does not match complete trajectory observations")
    with gzip.open(run_dir / "llm_calls.jsonl.gz", "rt") as stream:
        if stream.read().strip():
            raise ValueError("CPU-only run cannot contain LLM calls")
    from .planning import PLANNERS

    for row in trajectories[["policy_id", "information_condition"]].drop_duplicates().itertuples():
        expected_access = (
            "privileged_schedule_parameters"
            if row.policy_id == "privileged_oracle"
            else "privileged_parameters_only"
            if row.policy_id == "known_parameters_unknown_schedule"
            else "privileged_schedule_only"
            if row.policy_id in {"prior_known_schedule", "posterior_known_schedule"}
            else "observable_history_and_fixed_prior"
            if row.policy_id in PLANNERS
            else "observable_history_only"
        )
        if row.information_condition != expected_access:
            raise ValueError("Policy information-condition label mismatch")
    from .metric_audit import audit_metrics

    audit_metrics(run_dir, config)
    return manifest
