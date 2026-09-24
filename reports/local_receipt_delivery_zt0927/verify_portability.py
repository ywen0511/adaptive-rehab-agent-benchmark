"""Same-Mac independent-copy check, offline and without inherited user configuration."""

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
    receipt = REPORT / "PORTABILITY.json"
    if receipt.exists():
        raise ValueError("Preserve previous attempt")
    staging = ROOT / "outputs/receipt_delivery"
    staging.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="clean_", dir=staging))
    checkout, outside = base / "checkout", base / "unrelated"
    outside.mkdir()
    selected = code_files(ROOT)
    copy_files(ROOT, checkout, selected)
    files = [dict(path=p, sha256=digest(ROOT / p)) for p in selected]
    with (REPORT / "COPY_MANIFEST.json").open("x") as f:
        json.dump(files, f, indent=2)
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
        uploads=0,
        limitation="Same Mac and cached public dependencies; fresh copied code/venv, existing exact Python runtime; not Linux, remote delivery or a hermetic build.",
    )

    def run(label, args, expected=0, contains=None, cwd=outside):
        log = REPORT / "checks" / (label + ".log")
        with log.open("x") as f:
            p = subprocess.run(
                [str(v) for v in args],
                env=env,
                cwd=cwd,
                stdout=f,
                stderr=subprocess.STDOUT,
                timeout=180,
            )
        ok = p.returncode == expected and (contains is None or contains in log.read_text())
        result["checks"].append(
            dict(
                label=label,
                passed=ok,
                returncode=p.returncode,
                expected_returncode=expected,
                expected_text=contains,
                log_sha256=digest(log),
            )
        )
        if not ok:
            raise ValueError("Failed copy check: " + label)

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
                "from evidence_audit import evidence_bundle as b, default_swap_figure as f; "
                "root=Path(sys.argv[1]); assert Path(sys.prefix)==root/'.venv'; "
                "assert sys.version_info[:3]==(3,12,14); "
                "assert all(Path(m.__file__).is_relative_to(root) for m in (b,f)); "
                "assert b.ROLE_RECEIPT_JSON_BYTES==16*1024**2; print('copied imports pass')",
                checkout,
            ],
            contains="copied imports pass",
        )
        run(
            "copy_full_suite",
            [
                py,
                "-m",
                "pytest",
                *(
                    checkout / p
                    for p in (
                        "tests",
                        "followup24/tests",
                        "harness_attr/tests",
                        "evidence_audit/tests",
                    )
                ),
                "-q",
                "-rs",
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
                checkout / "outputs/receipt_delivery/preflight",
            ],
            contains="preflight_pass_not_empirical_acceptance",
        )
        run(
            "copy_missing_figure",
            [
                py,
                checkout / "scripts/replay_evidence.py",
                "--tool",
                "figure-layout",
                "--out-dir",
                checkout / "outputs/receipt_delivery/missing",
            ],
            expected=1,
            contains="refused",
        )
        failure = json.loads(
            (checkout / "outputs/receipt_delivery/missing/entry_receipt.json").read_text()
        )
        assert "requires --report-dir" in failure["error"]
        run(
            "copy_missing_inputs",
            [py, "-I", checkout / "scripts/verify_bundle.py"],
            expected=1,
            contains="BUNDLE VERIFICATION FAILED",
        )
        assert all(digest(checkout / r["path"]) == r["sha256"] for r in files)
        result.update(status="passed", copied_files=len(files), source_bytes_unchanged=True)
    except Exception as exc:
        result.update(error_type=type(exc).__name__, error=str(exc))
    with receipt.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["status"])
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
