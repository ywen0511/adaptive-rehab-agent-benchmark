"""Local copied-checkout/isolated-env acceptance; no remote or credential operations."""

import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from .artifacts import environment_provenance, write_json
from .data import ROOT, sha256
from .night_resources import require_supervisor


def run():
    require_supervisor(memory_limit_mib=256)
    tool = Path(os.environ.get("REHAB_UV_EXECUTABLE", ""))
    if not tool.is_file():
        raise ValueError("Set REHAB_UV_EXECUTABLE to the isolated uv executable (not a token)")
    identity = uuid.uuid4().hex[:12]
    base = ROOT / f".handoff_checks/portable_{identity}"
    checkout, elsewhere = base / "checkout", base / "unrelated_cwd"
    checkout.mkdir(parents=True)
    elsewhere.mkdir()
    (base / "tmp").mkdir()
    receipt_path = ROOT / f"reports/night_20260911/portability_{identity}.json"
    receipt = {
        "status": "running",
        "scope": "same_machine_macos_copied_checkout_cached_dependencies",
        "not_linux_or_remote_validation": True,
        "checks": [],
        "environment": environment_provenance(),
        "directory": base.relative_to(ROOT).as_posix(),
    }
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("VIRTUAL_ENV", None)
    env.update(
        UV_CACHE_DIR=str(base / "cache"),
        UV_LINK_MODE="copy",
        TMPDIR=str(base / "tmp"),
        PYTHONDONTWRITEBYTECODE="1",
        REHAB_NIGHT_RSS_LIMIT_MIB="1792",
    )
    counter = 0

    def command(name, args, cwd, expect_success=True):
        nonlocal counter
        counter += 1
        start = time.monotonic()
        # Put the same passive RSS guard inside every substantive Python child.
        # -I import-only probe intentionally bypasses hooks and does no computation.
        original_args = list(args)
        if (checkout / ".venv/bin/python").exists() and "-I" not in args and args[0] != str(tool):
            bootstrap = (
                "import sys,runpy; from rehab_benchmark.night_resources import require_supervisor; "
                "require_supervisor(); mode=sys.argv[1]; target=sys.argv[2]; sys.argv=sys.argv[2:]; "
                "runpy.run_module(target,run_name='__main__',alter_sys=True) if mode=='module' "
                "else runpy.run_path(target,run_name='__main__')"
            )
            if Path(args[0]).name == "python":
                module = args[1] == "-m"
                target, rest = (args[2], args[3:]) if module else (args[1], args[2:])
            else:
                module, target, rest = False, args[0], args[1:]
            args = [
                str(checkout / ".venv/bin/python"),
                "-c",
                bootstrap,
                "module" if module else "script",
                target,
                *rest,
            ]
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=180)
        log = base / f"{counter:02d}_{name}.log"
        log.write_text(result.stdout + result.stderr)
        passed = (result.returncode == 0) == expect_success
        expected_error = {
            "missing_payload_stops": "BUNDLE VERIFICATION FAILED",
            "unlocked_revision_stops": "full immutable 40-character commit SHA",
        }.get(name)
        if expected_error is not None:
            passed = passed and expected_error in result.stdout + result.stderr
        receipt["checks"].append(
            {
                "name": name,
                "passed": passed,
                "returncode": result.returncode,
                "elapsed_seconds": time.monotonic() - start,
                "log": log.relative_to(ROOT).as_posix(),
                "log_sha256": sha256(log),
                "expected_success": expect_success,
                "expected_error": expected_error,
                "command": original_args,
                "rss_guard_wrapper": args != original_args,
            }
        )
        write_json(receipt_path, receipt)
        if not passed:
            raise ValueError(f"Portability check failed: {name}; see saved log")
        return result.stdout

    try:
        # No source tree, virtualenv, output or symlink reuse. Only named active content.
        for name in ("src", "scripts", "tests", "docs", "configs", "schemas"):
            shutil.copytree(
                ROOT / name, checkout / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
            )
        for name in (
            "README.md",
            "AGENTS.md",
            "LICENSE",
            "pyproject.toml",
            "uv.lock",
            ".python-version",
        ):
            shutil.copy2(ROOT / name, checkout / name)
        (checkout / "reports/night_20260911").mkdir(parents=True)
        for name in ("PLAN.md", "AMENDMENT_01.md"):
            shutil.copy2(
                ROOT / "reports/night_20260911" / name, checkout / "reports/night_20260911" / name
            )
        for name, manifest in (
            ("adaptive_visit_ssm", "BUNDLE_MANIFEST.json"),
            ("supplemental_stage33_34", "MANIFEST.json"),
            ("supplemental_manuscript_20260911", "MANIFEST.json"),
        ):
            destination = checkout / "reference" / name
            destination.mkdir(parents=True)
            shutil.copy2(ROOT / "reference" / name / manifest, destination / manifest)
        # Copy public dependency cache, not HF/account state. Dereference cache links so
        # installed packages cannot depend on the old project or its editable .pth file.
        source_cache = Path(
            subprocess.run(
                [str(tool), "cache", "dir"], capture_output=True, text=True, check=True
            ).stdout.strip()
        )
        shutil.copytree(source_cache, base / "cache", symlinks=False)
        command(
            "locked_offline_install",
            [
                str(tool),
                "sync",
                "--offline",
                "--locked",
                "--all-groups",
                "--python",
                sys.executable,
            ],
            checkout,
        )
        python = checkout / ".venv/bin/python"
        code = (
            "from pathlib import Path; import sys, rehab_benchmark; "
            "p=Path(rehab_benchmark.__file__).resolve(); "
            "assert Path(sys.prefix).parent in p.parents, (sys.prefix,p); "
            "print('ISOLATED_IMPORT_PASS',sys.prefix,p)"
        )
        command("isolated_import_nonproject_cwd", [str(python), "-I", "-c", code], elsewhere)
        command(
            "code_only_tests",
            [
                str(python),
                "-m",
                "pytest",
                str(checkout / "tests"),
                "-q",
                "--basetemp",
                str(base / "pytest_code_only"),
            ],
            elsewhere,
        )
        command(
            "missing_payload_stops", [str(checkout / ".venv/bin/rehab-verify")], elsewhere, False
        )
        # fetch_inputs checks null immutable revision BEFORE looking up authentication.
        command(
            "unlocked_revision_stops",
            [str(python), str(checkout / "scripts/fetch_inputs.py")],
            elsewhere,
            False,
        )
        output = command(
            "synthetic_nonproject_cwd",
            [
                str(checkout / ".venv/bin/rehab-eval"),
                "--config",
                str(checkout / "configs/experiments/cpu_smoke.json"),
            ],
            elsewhere,
        )
        run_path = Path(output.strip().splitlines()[-1])
        command(
            "synthetic_replay_nonproject_cwd",
            [str(checkout / ".venv/bin/rehab-replay"), "--run-dir", str(run_path)],
            elsewhere,
        )
        # Full local payload copy is authorized; manifest and original files unchanged.
        for bundle in (
            "adaptive_visit_ssm",
            "supplemental_stage33_34",
            "supplemental_manuscript_20260911",
        ):
            shutil.copytree(
                ROOT / "reference" / bundle,
                checkout / "reference" / bundle,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        command(
            "full_input_integrity_nonproject_cwd",
            [str(checkout / ".venv/bin/rehab-verify")],
            elsewhere,
        )
        output = command(
            "atlas_nonproject_cwd",
            [
                str(checkout / ".venv/bin/rehab-eval"),
                "--config",
                str(checkout / "configs/experiments/cpu_atlas_diagnostic.json"),
            ],
            elsewhere,
        )
        command(
            "atlas_replay_nonproject_cwd",
            [
                str(checkout / ".venv/bin/rehab-replay"),
                "--run-dir",
                output.strip().splitlines()[-1],
            ],
            elsewhere,
        )
        for kind in ("atlas", "priors", "language", "decomposition"):
            command(
                f"night_{kind}_independent_reproduction",
                [str(python), "-m", f"rehab_benchmark.night_{kind}"],
                elsewhere,
            )
            reproduced = sorted(
                (checkout / "outputs/runs").glob(f"*_night_{kind}_*/manifest.json")
            )[-1].parent
            original = sorted((ROOT / "outputs/runs").glob(f"*_night_{kind}_*/manifest.json"))[
                -1
            ].parent
            artifact = {
                "atlas": "results.json",
                "priors": "trajectories.jsonl",
                "language": "materials.jsonl",
                "decomposition": "results.json",
            }[kind]
            if sha256(reproduced / artifact) != sha256(original / artifact):
                raise ValueError(f"Independent-directory output differs: {kind}/{artifact}")
            receipt["checks"].append(
                {
                    "name": f"{kind}_bitwise_output_match",
                    "passed": True,
                    "artifact": artifact,
                    "sha256": sha256(reproduced / artifact),
                }
            )
            env["REHAB_NIGHT_RUN_DIR"] = str(reproduced)
            command(
                f"night_{kind}_independent_replay",
                [str(python), "-m", "rehab_benchmark.night_replay"],
                elsewhere,
            )
        receipt.update(
            status="passed",
            portable_lock_sha256=sha256(checkout / "uv.lock"),
            original_lock_sha256=sha256(ROOT / "uv.lock"),
            publication_performed=False,
        )
    except Exception as exc:
        receipt.update(status="failed", error=repr(exc))
        write_json(receipt_path, receipt)
        raise
    write_json(receipt_path, receipt)
    print(f"PORTABILITY {receipt_path} passed={len(receipt['checks'])}")


if __name__ == "__main__":
    run()
