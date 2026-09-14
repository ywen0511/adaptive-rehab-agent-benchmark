"""Paths, deterministic seeds, atomic artifacts and provenance for the GM full study."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import uuid
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
REPO = Path(
    os.environ.get(
        "REHAB_REPO",
        "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark",
    )
)
RUNS = Path(os.environ.get("REHAB_RUNS", str(STUDY / "runs")))
MODEL_ID = "Qwen/Qwen3-8B"
HF_HUB = Path("/data/rtxw01/nbak/robot_intel/hf_cache/hub")

if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def dumps(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def json_hash(value) -> str:
    return hashlib.sha256(dumps(value).encode()).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def derive_seed(*parts) -> int:
    """64-bit seed from a typed identifier tuple; never Python hash()."""
    return int.from_bytes(hashlib.sha256(dumps(list(parts)).encode()).digest()[:8], "little")


def hash_unit(*parts) -> float:
    """Uniform [0,1) value from an identifier, for outcome-blind assignment."""
    return derive_seed(*parts) / 2**64


def write_json(path: Path, value, indent: int | None = 2) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + f".tmp{uuid.uuid4().hex[:6]}")
    tmp.write_text(json.dumps(value, indent=indent, sort_keys=True, allow_nan=False) + "\n")
    tmp.replace(path)


def append_jsonl(path: Path, rows) -> None:
    with Path(path).open("a") as handle:
        for row in rows:
            handle.write(dumps(row) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def read_jsonl(path: Path) -> list:
    path = Path(path)
    if not path.exists():
        return []
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def file_inventory(root: Path, exclude=("manifest.json",)) -> list:
    root = Path(root)
    rows = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name not in exclude and ".tmp" not in p.name:
            rows.append(
                {
                    "path": p.relative_to(root).as_posix(),
                    "size_bytes": p.stat().st_size,
                    "sha256": sha256_file(p),
                }
            )
    return rows


def git_commit(path: Path) -> dict:
    def run(*args):
        try:
            return subprocess.run(
                ["git", "-C", str(path), *args], capture_output=True, text=True, timeout=20
            ).stdout.strip()
        except Exception:  # noqa: BLE001 - provenance only
            return None

    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(run("status", "--porcelain"))}


def code_hashes() -> dict:
    files = sorted(
        p
        for p in STUDY.rglob("*")
        if p.is_file()
        and p.suffix in {".py", ".json", ".md", ".sh", ".txt", ".yaml"}
        and "runs" not in p.relative_to(STUDY).parts
        and "__pycache__" not in p.parts
    )
    return {p.relative_to(STUDY).as_posix(): sha256_file(p) for p in files}


def provenance() -> dict:
    import numpy

    info = {
        "utc": utc_now(),
        "host": platform.node(),
        "python": sys.version,
        "platform": platform.platform(),
        "numpy": numpy.__version__,
        "owner_repo": {"path": str(REPO), **git_commit(REPO)},
        "study_code": {"path": str(STUDY), **git_commit(STUDY), "files": code_hashes()},
        "lsf_job": os.environ.get("LSB_JOBID"),
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
    }
    for name in ("pandas", "vllm", "torch", "transformers"):
        try:
            module = __import__(name)
            info[name] = module.__version__
        except Exception:  # noqa: BLE001 - optional in CPU stages
            info[name] = None
    return info


def new_run_dir(stage: str) -> Path:
    run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + f"_{stage}_{uuid.uuid4().hex[:6]}"
    path = RUNS / run_id
    path.mkdir(parents=True, exist_ok=False)
    return path
