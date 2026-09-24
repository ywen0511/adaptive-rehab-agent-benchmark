"""One-off same-Mac clean-copy check; no network, credentials or model execution."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from evidence_audit.report_manifest import digest  # noqa: E402
from rehab_benchmark.delivery import code_files, copy_files  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--uv", required=True, type=Path)
    ap.add_argument("--cache", required=True, type=Path)
    a = ap.parse_args()
    receipt_path = REPORT / "PORTABILITY.json"
    if receipt_path.exists():
        raise ValueError("Do not overwrite earlier checks")
    staging = ROOT / "outputs/artifact_acceptance"
    staging.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="clean_", dir=staging))
    checkout, outside = base / "checkout", base / "outside"
    outside.mkdir()
    files = code_files(ROOT)
    copy_files(ROOT, checkout, files)
    source = [{"path": p, "sha256": digest(ROOT / p)} for p in files]
    with (REPORT / "COPY_MANIFEST.json").open("x") as f:
        json.dump(source, f, indent=2)
    env = dict(
        PATH="/usr/bin:/bin:/usr/sbin:/sbin",
        LANG="C",
        LC_ALL="C",
        UV_NO_CONFIG="1",
        UV_PROJECT_ENVIRONMENT=str(checkout / ".venv"),
        GIT_CEILING_DIRECTORIES=str(base),
        PYTHONNOUSERSITE="1",
        HF_HUB_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        PYTHONPATH=str(checkout) + os.pathsep + str(checkout / "src"),
        MPLCONFIGDIR=str(base / "mplcache"),
    )
    for key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "BLIS_NUM_THREADS",
    ):
        env[key] = "1"
    result = dict(
        status="failed",
        checkout=str(checkout.relative_to(ROOT)),
        checks=[],
        model_calls=0,
        gpu_jobs=0,
        remote_transfers=0,
        limitation="Same Mac; fresh venv with cached dependencies and existing exact Python runtime, not Linux/another computer/hermetic acceptance.",
    )

    def run(label, command, expected=0, contains=None, cwd=outside):
        path = REPORT / "checks" / (label + ".log")
        with path.open("x") as f:
            p = subprocess.run(
                [str(v) for v in command],
                cwd=cwd,
                env=env,
                stdout=f,
                stderr=subprocess.STDOUT,
                timeout=180,
            )
        ok = p.returncode == expected and (contains is None or contains in path.read_text())
        result["checks"].append(
            dict(
                label=label,
                returncode=p.returncode,
                expected_returncode=expected,
                expected_text=contains,
                passed=ok,
                log_sha256=digest(path),
            )
        )
        if not ok:
            raise ValueError("Check failed; see retained log: " + label)

    try:
        assert not (checkout / ".git").exists() and not (checkout / ".venv").exists()
        run(
            "copy_install",
            [
                a.uv.resolve(),
                "sync",
                "--offline",
                "--locked",
                "--all-groups",
                "--extra",
                "audit",
                "--extra",
                "hub",
                "--python",
                Path(sys.executable).resolve(),
                "--cache-dir",
                a.cache.resolve(),
            ],
            cwd=checkout,
        )
        py = checkout / ".venv/bin/python"
        run(
            "copy_import",
            [
                py,
                "-c",
                "import sys; from pathlib import Path; "
                "from evidence_audit import evidence_bundle, manuscript_acceptance; "
                "root=Path(sys.argv[1]); "
                "assert Path(sys.prefix)==root/'.venv'; "
                "assert sys.version_info[:3]==(3,12,14); "
                "assert all(Path(m.__file__).is_relative_to(root) for m in "
                "(evidence_bundle,manuscript_acceptance)); print('copied imports pass')",
                checkout,
            ],
            contains="copied imports pass",
        )
        run(
            "copy_new_tests",
            [
                py,
                "-m",
                "pytest",
                checkout / "evidence_audit/tests/test_artifact_acceptance.py",
                "-q",
                "--basetemp",
                base / "pytest",
            ],
        )
        run(
            "copy_preflight",
            [
                py,
                checkout / "scripts/replay_evidence.py",
                "--out-dir",
                checkout / "outputs/artifact_acceptance/preflight",
            ],
            contains="preflight_pass_not_empirical_acceptance",
        )
        run(
            "copy_missing_paper",
            [
                py,
                checkout / "scripts/replay_evidence.py",
                "--tool",
                "paper-check",
                "--out-dir",
                checkout / "outputs/artifact_acceptance/missing",
            ],
            expected=1,
            contains="refused",
        )
        missing = json.loads(
            (checkout / "outputs/artifact_acceptance/missing/entry_receipt.json").read_text()
        )
        assert "requires --panel-root" in missing["error"]
        run(
            "copy_missing_bundle",
            [
                py,
                "-m",
                "evidence_audit.evidence_bundle",
                "build",
                "--root",
                base / "missing",
                "--selection",
                base / "missing.json",
                "--out",
                base / "missing_receipt.json",
            ],
            expected=1,
            contains="failed",
        )
        assert (
            json.loads((base / "missing_receipt.json").read_text())["error_type"]
            == "FileNotFoundError"
        )
        assert all(digest(checkout / r["path"]) == r["sha256"] for r in source)
        result.update(status="passed", copied_files=len(source), copied_source_unchanged=True)
    except Exception as exc:
        result.update(error_type=type(exc).__name__, error=str(exc))
    with receipt_path.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["status"])
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
