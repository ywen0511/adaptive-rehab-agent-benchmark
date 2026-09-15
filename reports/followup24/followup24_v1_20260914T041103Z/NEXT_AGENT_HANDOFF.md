# Next-agent handoff: followup24_v1 (local, unpublished)

Read `FINAL_REPORT.md` first, then `AUDIT_REPORT.md`, `DATA_PERMISSIONS.md`, `TEST_REPORT.md` and `REPLAY_REPORT.md`.

## State at handoff

- Run `followup24_v1_20260914T041103Z`. Deadline 2026-09-15T04:11:03Z has been reached or is imminent. This plan's
  budgets are closed and must not be reset or reused. Any further work needs a new owner plan and a new ledger.
- Code: `followup24/` (untracked working tree; not committed or pushed). Restricted evidence:
  `outputs/runs/followup24_v1_20260914T041103Z/` (gitignored). Reports: `reports/followup24/followup24_v1_20260914T041103Z/`.
- Completed: Stage A (evidence audit) and Stage B (permission fixes, invariant tests, CPU feedback diagnostic with
  semantic replay).
- Not attempted: Stage C (fixed-history GPU interface experiment) and Stage D (closed loop). No GPU job was
  submitted; 0 live model attempts; 0 tokens.

## What a Stage C implementation still needs (not started)

1. A narrow phase-specific live-release path that checks, before model loading: the recorded owner instruction and
   plan SHA-256, the operator zero-charge confirmation record (already in `LEDGER.jsonl` for this run, but a new plan
   needs its own), the exact device/allocation, the model revision (explicit snapshot directory, never `refs/main`),
   full-file SHA-256, runtime versions, the request-plan hash, isolation, remaining budgets and passing A/B receipts.
   It must allow only the two allowed model IDs and fixed stages. Do not edit or monkey-patch
   `configs/execution_policy.json` or `require_operation`.
2. Reuse `rehab_benchmark.runtime.Journal` (durable reserve-before-dispatch, uncertain-dispatch stop) with
   token-based reservations. Test interruption at each persistence boundary with an injected fake backend.
3. Build the 16-episode / 16-patient selection and 64 uniform-history records with the typed seed namespace
   `followup24_v1`/`2026091301`. Reuse `followup24.permissions` for priors (no own-fit, validation excluded,
   evaluated patients excluded) and put the explicit feasible normalized-dose list on the first turn in all four
   protocols.
4. Llama-3.1-8B-Instruct: verify the existing local snapshot's license files, complete SHA-256 inventory and vLLM
   compatibility before any call. Do not download or accept gated terms.

## Cautions discovered

- The GM runs used CPython 3.12. Its builtin float `sum()` differs from 3.11 by up to one ULP in `elapsed_days`,
  which changes canonical record hashes and prompt digits (not dynamics). Pin the interpreter version for any
  replay that compares hashes or prompt text.
- The historical `Retriever.query()` has no exclusion. Known-patient-task retrieval included the evaluated episode's
  own training-seed trajectory in real logs (see `AUDIT_REPORT.md`). Use `followup24.permissions.ExcludingRetriever`.
- The v1 `priors.context_for` injects each known-patient-task episode's true parameters (`+own_fit`), and v1 pools
  include validation episodes. Treat affected v1 cells as privileged/idealized comparisons.
- Uploaded `gm_fullstudy_zt_0913/study_code` equals the v2 ablation code, not the main-run code. The main run has
  three code segments per shard (steps 0, 1, 2–15). Their exact snapshots are under the GM study `jobs/` directory
  (see `stageA/code_segments.csv`).
