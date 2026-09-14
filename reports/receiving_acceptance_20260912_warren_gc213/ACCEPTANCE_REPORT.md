# Receiving-environment acceptance: GM Warren HPC node gc213 (Linux)

Generated: 2026-09-12T19:21:16Z
**Status: PARTIAL, BLOCKED at Hugging Face authentication.** Checks 1-2 passed. Checks 3-6
(pinned input fetch, input hash verification, runtime-fixture download/verification, saved
replay) were NOT executed. No study, model call, GPU job, upload, commit or push occurred.

## 1. Revisions

| Item | Value | Used? |
| --- | --- | --- |
| GitHub `ywen0511/adaptive-rehab-agent-benchmark` | `main` @ `1beeeff791f9fdaa758a57c74555476de1550055` | yes (fresh clone over SSH, receiving account `zhengtaoyao`) |
| HF inputs `adaptive-rehab-research/adaptive-rehab-inputs` | `ba9e1b0b9551f31f19f8ca5a54a3a675bc06a9bd` (from `configs/remotes.json`) | NOT fetched (blocked) |
| HF runs `adaptive-rehab-research/adaptive-rehab-runs` | `01850577ba60388cd5e76da8428129dd69b2bb4b` (from `configs/remotes.json`) | NOT fetched (blocked) |

Integrity: SHA-256 of all 249 tracked files was recorded before any command and again after all
checks; they are identical (`tracked_files_before.sha256.txt`, `tracked_files_after_rerun.sha256.txt`).
`git status` shows only this new untracked report directory (plus ignored `.venv/`, `__pycache__/`).

## 2. Receiving environment and execution limits

- Host: `dcwipphhgc213` (GM Warren HPC, IBM LSF cluster). Ubuntu 24.04.4 LTS, kernel 6.8.0-137, x86-64.
- CPU: 2x AMD EPYC 7543 (128 logical CPUs). RAM 1007 GiB. GPUs present: 4x NVIDIA A100-SXM4-80GB.
  **GPUs were listed only; none were used.** Every Python command ran with `CUDA_VISIBLE_DEVICES=""`.
- Execution context: interactive direct SSH session; **no LSF job and no GPU reservation** (`LSB_JOBID` unset).
  Shared multi-user cluster; operator rule: never hold idle GPUs.
- Limits observed: no cgroup memory/CPU cap on the SSH session (cgroup v1, `ssh.service`), `ulimit -n` 16384,
  memory/CPU-time unlimited. `$HOME` has a 10 GB site quota, so all installs/caches live on the project filer
  `/data/rtxw01` (100 T, ~88 T free). Thread env vars were set to 1 for the checks.
- Network: PyPI, GitHub and huggingface.co reachable from the node.

### Isolated dependency environment

- The existing system Python (3.12.3) and all existing Conda environments were not modified.
- Bootstrap: a NEW Conda env `/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_bench` (conda-forge only, no
  Anaconda `defaults` channel) containing only Python 3.11.16, pip, and `uv==0.12.13` installed via pip. This
  plays the role of the `.bootstrap` venv in `docs/ZERO_COST_HANDOFF.md`. It was requested by the operator.
  **Project dependencies are NOT installed in Conda.**
- Project environment: `uv python install 3.11` (uv-managed CPython 3.11.16) then
  `uv sync --locked --managed-python --all-groups --extra hub` -> `.venv/` in the checkout. It has 35 packages
  that match the versions in the owner's `reports/org_copy_20260912/accept_install.log` (for example
  numpy 2.4.6, pandas 2.3.3, pyarrow 23.0.1, huggingface-hub 1.31.0, hf-xet 1.6.0, pytest 9.1.1, ruff 0.16.7).
  Full list: `logs/14_dependency_environment.log`. No torch, model SDK, weights or GPU library installed.
- Caches: `UV_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/uv_cache`,
  `UV_PYTHON_INSTALL_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/uv_python`, `UV_LINK_MODE=copy`.

## 3. Commands executed and results

All run from the checkout root on gc213. Logs are under `logs/`; timings are in `logs/steps.log`.

| # | Command | Result | Seconds |
| --- | --- | --- | ---: |
| 10 | `conda create -p .../envs/rehab_bench --override-channels -c conda-forge python=3.11 pip` | PASS | 34.2 |
| 11 | `.../rehab_bench/bin/python -m pip install uv==0.12.13` | PASS | 1.6 |
| 12 | `uv python install 3.11` | PASS | 20.9 |
| 13 | `uv sync --locked --managed-python --all-groups --extra hub` | PASS (35 pkgs) | 14.1 |
| 30 | isolated import: `.venv/bin/python -I -c` assert `rehab_benchmark.data.ROOT` == checkout and `sys.prefix` == `.venv` | PASS | 2.9 |
| 31 | `python -I scripts/prepare_delivery.py status` | PASS: `offline_only_live_locked`, network_requests 0, gpu_probed_or_used false | 0.5 |
| 32 | `python -I scripts/runtime_workflow.py preflight` | PASS: `not_released`, all release fields null | 1.0 |
| 33 | `python -I scripts/verify_bundle.py` before inputs exist | EXPECTED FAIL-CLOSED STOP (payload files missing, verified bytes 0) | 0.05 |
| 34 | `python -I scripts/fetch_inputs.py` without `HF_TOKEN` | EXPECTED FAIL-CLOSED STOP: "HF_TOKEN must be provided by the execution environment's secret manager" | 0.04 |
| 35 | `python -I -m pytest -q -p no:cacheprovider -rs` | 1 failed, 213 passed, 17 skipped. See note | 9.7 |
| 36 | `ruff check --no-cache .` | PASS | 0.1 |
| 37 | same pytest command, rerun | **214 passed, 17 skipped, 0 failed** | 8.4 |

Note on 35 vs 37: the single failure was `tests/test_delivery.py::test_code_allowlist_excludes_data_and_caches`.
It was caused by THIS acceptance directory: `delivery.code_files` scans `reports/` and rejects suffixes outside
`{.py,.md,.json,.yaml,.yml,.txt,.csv,.log}`, and this report had initially written `steps.tsv` and `*.sha256`.
Only this report's own new files were renamed (`.log` / `.sha256.txt`). No repository file changed.
Observation for the owner: any receiving report placed in `reports/` must use those suffixes, or this test fails.

Test skips (17) are for absent private inputs/night evidence or for fixtures that require the owner's
`scripts/pilot_offline.py` supervisor. They are disclosed, not counted as evidence validation.

`prepare_delivery.py tests` was deliberately NOT used: it appends to the historical ledger
`reports/delivery_20260911/resource_ledger.json`, and existing reports and ledgers must not be modified.

## 4. Input verification and replay results

NOT PERFORMED, because Hugging Face authentication for the receiving account was not available (section 5).
- Pinned input fetch/hydration (`scripts/fetch_inputs.py`): not run.
- Full bundle verification (`scripts/verify_bundle.py` after hydration): not run. The pre-fetch run only shows fail-closed behavior.
- Runtime fixture `runs/20260911_runtime_workflow_demo_v1/*` download at the pinned run revision, size/SHA-256
  check against `reports/org_copy_20260912/runs_upload_receipt.json`, and `runtime_workflow.py replay`: not run.
- Replay/metric consistency: not checked. No substitute, public or synthetic data was used.

## 5. Blockers and exact decisions/access needed

1. **HF organization membership (operator).** Confirm that the operator's own HF account has accepted the
   invitation to `adaptive-rehab-research` with the read role. Not verified here, because verification needs an
   authenticated call.
2. **HF credential for the fetch (operator).** `scripts/fetch_inputs.py` requires `HF_TOKEN` in the process
   environment. The node already has a token stored by an earlier official `hf auth login`, but its account and
   scope are unknown. The coding agent did not read or use it, because the session's permission policy blocked
   credential access. One of these is needed:
   a. The operator explicitly authorizes the agent to pass the existing official login (`huggingface_hub.get_token()`)
      to the fetch/download child processes only, without printing or storing it. This is the same mechanism as
      `reports/org_copy_20260912/ACCEPTANCE_DRIVER.py.txt`. Before that, the operator confirms that account is the
      one that accepted the organization invitation. Or:
   b. The operator runs `hf auth login` on the cluster in their own terminal with a new fine-grained read-only token
      scoped to the two organization datasets, as recommended in `docs/ORGANIZATION_ACCESS.md`, then authorizes (a).
   The token value must never be pasted into chat, commands, files or logs.
3. **GitHub**: no blocker. The receiving account `zhengtaoyao` has read access. The laptop's other GitHub account
   (`KZTRGG_gme`) gets HTTP 404 and was not used.

## 6. Paths

- Checkout: `/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark`
- This report: `reports/receiving_acceptance_20260912_warren_gc213/ACCEPTANCE_REPORT.md` (+ `acceptance.json`)
- Logs: `reports/receiving_acceptance_20260912_warren_gc213/logs/` (`steps.log`, `00`-`37_*.log`)
- Bootstrap Conda env: `/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_bench` (287 MB)
- Project venv: `<checkout>/.venv` (318 MB); uv Python: `/data/rtxw01/nbak/robot_intel/kztrgg/uv_python` (88 MB)
- Same bytes from the laptop CIFS mount: `/mnt/warren/rtxw01/nbak/robot_intel/kztrgg/projs/code/...`

## 7. Proposed next steps (NOT executed; require operator authorization of section 5)

Estimated time after authorization is about 5-15 minutes, CPU only, no GPU. The owner's Mac fetch of the same
~1.0 GB took 160 s; this node writes to an NFS filer, so allow more.

1. `HF_TOKEN` from the operator-approved official login, passed to child processes only (never logged).
2. `python -I scripts/fetch_inputs.py`: pinned `ba9e1b0b...`, privacy + SHA check, 3 bundles, 628 payloads, hydrates only absent files.
3. `python -I scripts/verify_bundle.py`: expect `BUNDLE VERIFICATION PASS ... files=624 bytes=961668502`.
4. `hf download adaptive-rehab-research/adaptive-rehab-runs --repo-type dataset --revision 01850577ba60388cd5e76da8428129dd69b2bb4b --include 'runs/20260911_runtime_workflow_demo_v1/*' --local-dir outputs`
   then check the 6 files' size/SHA-256 against `runs_upload_receipt.json` (require `status == verified_remote` and matching revision).
5. `python -I scripts/runtime_workflow.py replay --run-dir outputs/runs/20260911_runtime_workflow_demo_v1`: expect
   `semantic_replay_passed`, 4 attempts, 0 new model calls.
6. Rerun offline pytest with hydrated inputs (fewer skips), then re-hash tracked files to confirm nothing changed.
7. Append results to a NEW sibling report (this one is not overwritten), send it to the project owner, and STOP.

Not proposed without separate owner approval: real-model evaluation, GPU use, training, uploads, study runs,
new-result publication, or any change to the execution policy.
