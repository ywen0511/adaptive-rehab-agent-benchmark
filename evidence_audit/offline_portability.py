"""Fresh copied-checkout acceptance on the SAME machine, no network or live model."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from rehab_benchmark.delivery import code_files, copy_files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--uv", required=True, type=Path)
    ap.add_argument("--cache", required=True, type=Path)
    a = ap.parse_args(argv)
    repo = Path(__file__).resolve().parents[1]
    out = a.out.resolve()
    if not out.is_relative_to(repo / "outputs"):
        raise ValueError("new portability staging must be inside this project's outputs")
    out.mkdir(parents=True, exist_ok=False)
    checkout, unrelated = out / "checkout", out / "unrelated_cwd"
    unrelated.mkdir()
    selected = code_files(repo)
    copy_files(repo, checkout, selected)
    env = dict(
        os.environ,
        PYTHONPATH=str(checkout) + os.pathsep + str(checkout / "src"),
        MPLCONFIGDIR=str(out / "mpl_cache"),
        TMPDIR=str(out),
    )
    records = []

    def command(label, args, cwd=unrelated, expected=0, override=None):
        with (out / f"{label}.log").open("x") as f:
            result = subprocess.run(
                args,
                cwd=cwd,
                env=env if override is None else override,
                stdout=f,
                stderr=subprocess.STDOUT,
                timeout=300,
            )
        records.append(
            dict(label=label, returncode=result.returncode, expected_returncode=expected)
        )
        if result.returncode != expected:
            raise RuntimeError(f"{label}: unexpected exit; preserve log and investigate")

    try:
        command(
            "install",
            [
                str(a.uv.resolve()),
                "sync",
                "--offline",
                "--locked",
                "--all-groups",
                "--extra",
                "audit",
                "--extra",
                "hub",
                "--python",
                str(Path(sys.executable).resolve()),
                "--cache-dir",
                str(a.cache.resolve()),
            ],
            cwd=checkout,
        )
        python = str(checkout / ".venv/bin/python")
        command(
            "imports",
            [
                python,
                "-c",
                "from pathlib import Path; import rehab_benchmark, evidence_audit.fixed_history_validator as f; "
                "import sys; root=Path(sys.argv[1]); "
                "assert Path(rehab_benchmark.__file__).is_relative_to(root); "
                "assert Path(f.__file__).is_relative_to(root); print('copied-checkout imports passed')",
                str(checkout),
            ],
        )
        command(
            "regressions",
            [
                python,
                "-m",
                "pytest",
                str(checkout / "evidence_audit/tests/test_fixed_history_validator.py"),
                str(checkout / "evidence_audit/tests/test_offline_completion.py"),
                str(checkout / "evidence_audit/tests/test_local_acceptance.py"),
                str(checkout / "evidence_audit/tests/test_aggregate_acceptance.py"),
                str(checkout / "evidence_audit/tests/test_manuscript_inventory.py"),
                "-q",
                "--basetemp",
                str(out / "pytest"),
            ],
        )
        command("missing_inputs", [python, str(checkout / "scripts/verify_bundle.py")], expected=1)
        command(
            "unlocked_revision_refused",
            [
                python,
                "-c",
                "import json,sys; from pathlib import Path; from scripts.fetch_inputs import input_destination; "
                "cfg=json.loads((Path(sys.argv[1])/'configs/remotes.json').read_text()); "
                "cfg['hugging_face']['input_dataset']['revision']=None; input_destination(cfg)",
                str(checkout),
            ],
            expected=1,
        )
        # A real synthetic CPU rollout/replay with Git absent from PATH. It must
        # retain truthful unknown Git provenance, not crash or invent a commit.
        no_git = dict(env, PATH=str(out / "empty_path"))
        command(
            "no_git_rollout_replay",
            [
                python,
                "-c",
                "import json,sys; from pathlib import Path; from rehab_benchmark.evaluation import run,replay; "
                "from rehab_benchmark.artifacts import environment_provenance; "
                "root=Path(sys.argv[1]); cfg=json.loads((root/'configs/experiments/cpu_smoke.json').read_text()); "
                "cfg['episodes']=1; cfg['seeds']=[101]; "
                "p=environment_provenance(); assert p['git']['commit']=='UNCOMMITTED_NO_GIT'; "
                "assert p['git']['dirty']; dest=run(cfg,Path(sys.argv[2])); "
                "print(replay(dest)); print('synthetic no-Git rollout and replay passed')",
                str(checkout),
                str(out / "synthetic_runs"),
            ],
            override=no_git,
        )
        # Check error reasons, not just that some unrelated error happened.
        if "BUNDLE VERIFICATION FAILED" not in (out / "missing_inputs.log").read_text():
            raise RuntimeError("missing-input failure reason not verified")
        if (
            "immutable 40-character commit SHA"
            not in (out / "unlocked_revision_refused.log").read_text()
        ):
            raise RuntimeError("revision refusal reason not verified")
        status = "passed"
    except Exception:
        status = "failed"
        raise
    finally:
        (out / "receipt.json").write_text(
            json.dumps(
                dict(
                    status=status,
                    files_copied=len(selected),
                    checks=records,
                    scope="same-Mac copied checkout, separate venv, cached packages, unrelated cwd; not Linux or remote delivery",
                    gpu_jobs=0,
                    model_calls=0,
                    uploads=0,
                    private_inputs_hydrated=False,
                ),
                indent=2,
            )
            + "\n"
        )
    print(json.dumps(dict(status=status, files_copied=len(selected), checks=len(records))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
