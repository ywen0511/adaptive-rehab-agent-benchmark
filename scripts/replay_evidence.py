"""Pinned offline replay entry point. No installer, network, model or GPU route."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOLS = {
    "fixed": "evidence_audit.fixed_history_validator",
    "closed": "evidence_audit.harness_closed_validator",
    "aggregate": "evidence_audit.aggregate_acceptance",
    "assets": "evidence_audit.candidate_assets",
    "paper-check": "evidence_audit.manuscript_acceptance",
    "figure-layout": "evidence_audit.default_swap_figure",
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def preflight(repo=REPO):
    profile_path = repo / "configs/replay_environment.json"
    profile = json.loads(profile_path.read_text())
    if profile["schema"] != "historical_replay_profile_v1":
        raise ValueError("unknown replay profile schema")
    if (
        platform.python_implementation() != profile["implementation"]
        or platform.python_version() != profile["python"]
    ):
        raise ValueError(
            f"Historical replay requires {profile['implementation']} {profile['python']}; current interpreter is {platform.python_implementation()} {platform.python_version()}. Use the separate replay environment, not the root default."
        )
    if sys.prefix == sys.base_prefix:
        raise ValueError("An isolated replay virtual environment is required")
    if digest(repo / "uv.lock") != profile["uv_lock_sha256"]:
        raise ValueError("Replay profile / root lock mismatch; requalify a separate profile")
    if (profile["timeout_seconds"], profile["rss_limit_bytes"], profile["numerical_threads"]) != (
        600,
        2 * 1024**3,
        1,
    ):
        raise ValueError("Replay resource limits changed; no implicit release")
    # Policy validation occurs only after the numerical interpreter has been checked.
    from evidence_audit.environment_snapshot import snapshot
    from rehab_benchmark.delivery import require_operation

    require_operation("verify", root=repo)
    result = snapshot(repo)
    result["replay_code_sha256"] = {
        str(path.relative_to(repo)): digest(path)
        for directory in ("src/rehab_benchmark", "evidence_audit", "scripts", "harness_attr")
        for path in sorted((repo / directory).rglob("*.py"))
        if not path.is_symlink()
    }
    result.update(
        profile=profile, profile_sha256=digest(profile_path), launcher_sha256=digest(__file__)
    )
    return result


def task_arguments(a, out):
    if a.tool == "preflight":
        return []
    if a.tool == "figure-layout":
        if a.report_dir is None:
            raise ValueError("figure-layout requires --report-dir")
        return ["--report", str(a.report_dir.resolve()), "--out-dir", str(out / "figure_candidate")]
    if a.tool in {"assets", "paper-check"}:
        for key in ("panel_root", "panel_manifest", "paper"):
            if getattr(a, key) is None:
                raise ValueError(f"{a.tool} requires --{key.replace('_', '-')}")
        return [
            "--root",
            str(a.panel_root.resolve()),
            "--panel-manifest",
            str(a.panel_manifest.resolve()),
            "--paper",
            str(a.paper.resolve()),
            "--out-dir",
            str(out / ("candidate_assets" if a.tool == "assets" else "paper_acceptance")),
        ]
    if a.run_dir is None or a.atlas_run is None:
        raise ValueError("replay requires --run-dir and --atlas-run")
    args = ["--run-dir", str(a.run_dir.resolve()), "--atlas-run", str(a.atlas_run.resolve())]
    if a.tool == "aggregate":
        if a.report_dir is None:
            raise ValueError("aggregate requires --report-dir")
        args += [
            "--report-dir",
            str(a.report_dir.resolve()),
            "--scope",
            "all",
            "--out-dir",
            str(out / "aggregate"),
        ]
    else:
        args += ["--out", str(out / "acceptance.json")]
        if a.tool == "fixed":
            if a.report_dir is None:
                raise ValueError("fixed requires --report-dir for complete summary checks")
            args += [
                "--summary",
                str(a.report_dir.resolve() / "fixed_history_summary.csv"),
                "--ranking-recovery",
                str(a.report_dir.resolve() / "ranking_recovery.csv"),
            ]
    return args


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tool", choices=("preflight", *TOOLS), default="preflight")
    ap.add_argument("--out-dir", required=True, type=Path)
    for name in ("run-dir", "atlas-run", "report-dir", "panel-root", "panel-manifest", "paper"):
        ap.add_argument("--" + name, type=Path)
    a = ap.parse_args(argv)
    out = a.out_dir.resolve()
    if not out.is_relative_to(REPO / "outputs") or out == REPO / "outputs":
        raise ValueError("Use a new private output directory inside this checkout's outputs/")
    sources = [a.run_dir, a.atlas_run, a.report_dir, a.panel_root, a.paper]
    if any(out.is_relative_to(p.resolve()) for p in sources if p is not None):
        raise ValueError("Output must be outside source evidence and manuscript")
    out.mkdir(parents=True, exist_ok=False)
    receipt = dict(
        schema="replay_entry_receipt_v1",
        tool=a.tool,
        status="not_started",
        model_calls=0,
        gpu_jobs=0,
        network_requested_by_launcher=False,
    )
    try:
        sys.path[:0] = [str(REPO), str(REPO / "src")]
        receipt["environment"] = preflight()
        args = task_arguments(a, out)
        if a.tool == "preflight":
            receipt["status"] = "preflight_pass_not_empirical_acceptance"
        else:
            command = [
                sys.executable,
                "-m",
                "evidence_audit.local_check",
                "--out",
                str(out / "checks"),
                "--label",
                a.tool,
                "--timeout",
                "600",
                "--",
                sys.executable,
                "-m",
                TOOLS[a.tool],
                *args,
            ]
            env = dict(
                os.environ,
                PYTHONPATH=str(REPO) + os.pathsep + str(REPO / "src"),
                PYTHONNOUSERSITE="1",
            )
            # Prevent legacy ambient path overrides from selecting another codebase/input.
            for key in list(env):
                if key.startswith("ARB_"):
                    env.pop(key)
            result = subprocess.run(command, cwd=REPO, env=env, check=False)
            receipt.update(
                command=command,
                returncode=result.returncode,
                status="tool_pass" if result.returncode == 0 else "tool_failed",
            )
    except (OSError, ValueError, KeyError, ImportError, RuntimeError) as exc:
        receipt.update(status="refused", error_type=type(exc).__name__, error=str(exc))
    with (out / "entry_receipt.json").open("x") as f:
        f.write(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print(receipt["status"])
    return 0 if receipt["status"] in {"tool_pass", "preflight_pass_not_empirical_acceptance"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
