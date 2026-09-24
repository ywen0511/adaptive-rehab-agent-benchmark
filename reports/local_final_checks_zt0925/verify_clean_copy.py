"""One-off bounded local acceptance. No study, upload or credential operations."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from rehab_benchmark.delivery import code_files, copy_files  # noqa: E402


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--uv", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    a = ap.parse_args()
    receipt_path = REPORT / "PORTABILITY.json"
    if receipt_path.exists():
        raise ValueError("Preserve earlier attempt; use a separately versioned report")
    files = code_files(ROOT)
    (ROOT / ".handoff_checks").mkdir(exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="final_zt0925_", dir=ROOT / ".handoff_checks"))
    checkout, outside = base / "checkout", base / "unrelated"
    outside.mkdir()
    receipt = dict(
        status="started",
        scope="same Mac; fresh venv; cached public dependencies; not Linux/remote acceptance",
        checkout=str(checkout.relative_to(ROOT)),
        files_copied=len(files),
        checks=[],
        model_calls=0,
        gpu_jobs=0,
        uploads=0,
        private_inputs_hydrated=False,
    )
    try:
        copy_files(ROOT, checkout, files)
        inventory = [
            dict(path=p, sha256=sha(ROOT / p), size_bytes=(ROOT / p).stat().st_size) for p in files
        ]
        assert all(sha(checkout / r["path"]) == r["sha256"] for r in inventory)
        with (REPORT / "COPY_MANIFEST.json").open("x") as f:
            json.dump(inventory, f, indent=2)
        assert not (checkout / ".git").exists()
        assert not (checkout / ".venv").exists()
        assert not (checkout / "outputs").exists()
        uv = checkout / ".bootstrap_local/bin/uv"
        uv.parent.mkdir(parents=True)
        shutil.copy2(a.uv.resolve(), uv)
        env = dict(
            PATH="/usr/bin:/bin:/usr/sbin:/sbin",
            LANG="C",
            LC_ALL="C",
            TMPDIR=os.environ.get("TMPDIR", "/tmp"),
            UV_NO_CONFIG="1",
            UV_PYTHON_INSTALL_DIR=str(checkout / ".bootstrap_local/python"),
            UV_PROJECT_ENVIRONMENT=str(checkout / ".venv-replay312"),
            GIT_CEILING_DIRECTORIES=str(base),
            PYTHONNOUSERSITE="1",
            HF_HUB_OFFLINE="1",
            HF_HUB_DISABLE_TELEMETRY="1",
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

        def run(label, command, cwd=outside, expected=0, contains=None, extra_env=None):
            log = REPORT / "checks" / (label + ".log")
            log.parent.mkdir(exist_ok=True)
            with log.open("x") as stream:
                proc = subprocess.run(
                    [str(x) for x in command],
                    cwd=cwd,
                    env=env | (extra_env or {}),
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    timeout=180,
                    check=False,
                )
            text = log.read_text()
            ok = proc.returncode == expected and (contains is None or contains in text)
            receipt["checks"].append(
                dict(
                    label=label,
                    returncode=proc.returncode,
                    expected_returncode=expected,
                    expected_message=contains,
                    passed=ok,
                    log_sha256=sha(log),
                )
            )
            if not ok:
                raise ValueError(f"{label} failed; retained log (no log content echoed)")

        run(
            "python_install",
            [
                uv,
                "python",
                "install",
                "3.12.14",
                "--install-dir",
                checkout / ".bootstrap_local/python",
                "--no-bin",
                "--cache-dir",
                a.cache.resolve(),
            ],
            cwd=checkout,
        )
        run(
            "locked_install",
            [
                uv,
                "sync",
                "--offline",
                "--locked",
                "--all-groups",
                "--extra",
                "audit",
                "--extra",
                "hub",
                "--python",
                "3.12.14",
                "--cache-dir",
                a.cache.resolve(),
            ],
            cwd=checkout,
        )
        py = checkout / ".venv-replay312/bin/python"
        run(
            "isolated_import",
            [
                py,
                "-I",
                "-c",
                "import sys; from pathlib import Path; from rehab_benchmark.data import ROOT; "
                "assert ROOT == Path(sys.argv[1]); assert Path(sys.prefix) == ROOT / '.venv-replay312'; "
                "assert sys.version_info[:3] == (3,12,14); print('copied isolated import pass')",
                checkout,
            ],
            contains="copied isolated import pass",
        )
        run(
            "outside_preflight",
            [
                py,
                checkout / "scripts/replay_evidence.py",
                "--out-dir",
                checkout / "outputs/replay312_preflight_01",
            ],
            contains="preflight_pass_not_empirical_acceptance",
        )
        run(
            "missing_inputs",
            [py, "-I", checkout / "scripts/verify_bundle.py"],
            expected=1,
            contains="BUNDLE VERIFICATION FAILED",
        )
        run(
            "unlocked_revision",
            [
                py,
                "-I",
                "-c",
                "import json,runpy,sys; from pathlib import Path; p=Path(sys.argv[1]); ns=runpy.run_path(str(p/'scripts/fetch_inputs.py')); "
                "c=json.loads((p/'configs/remotes.json').read_text()); c['hugging_face']['input_dataset']['revision']=None; ns['input_destination'](c)",
                checkout,
            ],
            expected=1,
            contains="immutable 40-character",
        )
        run(
            "offline_suite",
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
                base / "pytest_tmp",
            ],
            extra_env={"PYTHONPATH": str(checkout) + os.pathsep + str(checkout / "src")},
            contains="passed",
        )
        run(
            "report_original_failure",
            [
                py,
                "-m",
                "evidence_audit.report_manifest",
                "--manifest",
                checkout
                / "reports/receiving_acceptance/receiving_acceptance_20260923T195439Z/MANIFEST.sha256",
                "--out-dir",
                checkout / "reports/clean_copy_report_snapshot",
            ],
            expected=1,
            contains='"mismatch": 2',
            extra_env={"PYTHONPATH": str(checkout)},
        )
        assert all(sha(checkout / r["path"]) == r["sha256"] for r in inventory)
        # No secret environment or original virtualenv was passed to subprocesses.
        receipt.update(
            status="passed",
            copied_source_bytes_unchanged=True,
            copied_uv_sha256=sha(uv),
            total_source_bytes=sum(r["size_bytes"] for r in inventory),
            cache_reuse="public wheel/build cache only; exact Python installed into copied checkout",
            environment=json.loads(
                (checkout / "outputs/replay312_preflight_01/entry_receipt.json").read_text()
            ),
        )
    except Exception as exc:
        receipt.update(status="failed", error_type=type(exc).__name__, error=str(exc))
    finally:
        with receipt_path.open("x") as f:
            json.dump(receipt, f, indent=2)
            f.write("\n")
    print(receipt["status"])
    return 0 if receipt["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
