# Receiving-environment acceptance, part 2 (final): GM Warren gc213 (Linux)

Generated: 2026-09-12T21:36:01Z
**Status: PASSED.** Together with part 1 (`reports/receiving_acceptance_20260912_warren_gc213/`),
every receiving check in the verification prompt passed on Linux x86-64. No model call, GPU job,
training, upload, commit or push occurred during verification.

## Revisions used
- Git `ywen0511/adaptive-rehab-agent-benchmark` `main` @ `1beeeff791f9fdaa758a57c74555476de1550055`
- Inputs `adaptive-rehab-research/adaptive-rehab-inputs` @ `ba9e1b0b9551f31f19f8ca5a54a3a675bc06a9bd` (private=true, SHA matched)
- Runs `adaptive-rehab-research/adaptive-rehab-runs` @ `01850577ba60388cd5e76da8428129dd69b2bb4b` (private=true, SHA matched)

## Environment
Same as part 1: dcwipphhgc213, Ubuntu 24.04.4 LTS, 2x AMD EPYC 7543, 1007 GiB RAM, GPUs present but
unused (`CUDA_VISIBLE_DEVICES=""`), no LSF job. Project venv from `uv.lock` (uv 0.12.13, CPython 3.11.16,
35 locked packages). Hugging Face: receiving account `zhengtaoyao`, organization membership
`adaptive-rehab-research` accepted by the operator, existing official stored login with **read** role.
The token was passed only to the fetch/download child processes and was not printed or logged.

## Attempt history (preserved)
- `reports/receiving_acceptance_20260912_warren_gc213_part2/`: attempt 1 stopped at the access check.
  The account was not yet a member of the organization (RepositoryNotFoundError on both datasets).
  No data was fetched. Its logs are unchanged.
- This directory: attempt 2 after the operator accepted the organization invitation.

## Commands and results (logs in `logs/`, timings in `logs/steps.log`)

| # | Command | Result | Seconds |
| --- | --- | --- | ---: |
| 40 | authenticated `HfApi.whoami` + `repo_info` at both pinned revisions | PASS: private, immutable SHA matches registry | 0.9 |
| 41 | `python -I scripts/fetch_inputs.py` | PASS: `INPUT FETCH VERIFIED ... bundles=3 files=628` | 82.3 |
| 42 | `python -I scripts/verify_bundle.py` | PASS: `BUNDLE VERIFICATION PASS version=adaptive_rehab_handoff_20260910_v5 files=624 bytes=961668502` | 0.9 |
| 43 | `hf download adaptive-rehab-research/adaptive-rehab-runs --repo-type dataset --revision 01850577... --include 'runs/20260911_runtime_workflow_demo_v1/*' --local-dir outputs` | PASS | 5.0 |
| 44 | size + SHA-256 of the 6 runtime-fixture files against `reports/org_copy_20260912/runs_upload_receipt.json` (receipt `verified_remote`, revision matched, no extra files) | PASS 6/6 | 0.04 |
| 45 | `python -I scripts/runtime_workflow.py replay --run-dir outputs/runs/20260911_runtime_workflow_demo_v1` | PASS: `semantic_replay_passed`, 4 attempts, **0 new model calls** | 1.6 |
| 46 | `python -I -m pytest -q -p no:cacheprovider -rs` with hydrated inputs | **218 passed, 13 skipped, 0 failed** | 8.7 |

Replay and metric consistency: the owner's semantic replay re-derives the runtime result from the saved
SQLite journal copy and compares it with the saved `result.json` and event export. It passed with no transport
invoked. With inputs hydrated, the golden frozen-NumPy agreement and restricted-input tests now run
(skips fell from 17 to 13). Remaining skips: 4 need historical night evidence that is not part of this handoff;
9 need the owner's `scripts/pilot_offline.py` supervisor fixtures.

Integrity: SHA-256 of all tracked files before and after is identical. The untracked additions are only
the hydrated `reference/` payloads (961 MB, gitignored), `outputs/runs/20260911_runtime_workflow_demo_v1/`
(gitignored) and the three acceptance report directories.

## Blockers
None for receiving verification.

## Paths
- Checkout: `/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark`
- Part 1 report: `reports/receiving_acceptance_20260912_warren_gc213/ACCEPTANCE_REPORT.md`
- This report: `reports/receiving_acceptance_20260912_warren_gc213_part2_attempt2/ACCEPTANCE_REPORT.md` (+ `acceptance.json`, `logs/`)
- Helper checks: `/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/ops/hf_access_check.py`, `verify_runtime_fixture.py`

## Proposed next steps (NOT executed)
1. Send parts 1 and 2 to the project owner.
2. Any model/GPU run needs the owner's release under `docs/ZERO_COST_HANDOFF.md`, starting with the
   synthetic representation pilot (`docs/REPRESENTATION_PILOT_PROTOCOL.md`, at most 1,112 attempts),
   a local open-weight model on already-allocated GPUs, then the gated closed-loop stage.
3. Result-write permissions (HF organization write vs owner-mediated upload) need a separate owner decision.
