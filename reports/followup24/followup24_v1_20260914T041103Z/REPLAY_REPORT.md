# Replay report (followup24_v1)

All replays made **0 model calls** and ran from `/tmp` with the isolated locked environment. Commands are in
`COMMANDS.md`.

## 1. Historical GM v1 evidence (saved-action replay, Stage A)

The historical evidence was replayed from saved executed actions and paired noise tapes, using the owner's
`generate_step`, `canonical_hash` and renderers:

- 6,726,464 step rows across the five primary-condition runs;
- 0 outcome, reward, budget, feasibility, request-content, row/call or validity-reason discrepancies;
- rollouts, oracle values and published aggregates reproduced (`AUDIT_REPORT.md`).

This replays saved responses; it is not a claim that GPU generation would reproduce identical text.

Interpreter note: record hashes and prompt digits match only with CPython ≥3.12 float-sum semantics, which the
audit reproduces explicitly. Replaying with naive 3.11 summation changes `elapsed_days` by 1 ULP in 541,184
rows.

## 2. Stage B CPU feedback diagnostic (semantic replay of the new bundle)

- Bundle: `outputs/runs/followup24_v1_20260914T041103Z/cpu_feedback/`
  (`artifact_type followup24_cpu_feedback_v1`, status `complete_local_unpublished`, `remote_revision null`).
- Run `0026_cpu_feedback` (28.7 s). Replay `0028_cpu_feedback_replay` (28.7 s): **passed**.
- Replay checked:
  - file SHA-256 inventory;
  - expected trajectory count (240 × 2 × 5 = 2,400) with no duplicates;
  - typed seed derivation;
  - the prior leakage guard for every episode;
  - re-planning of every action from the reconstructed observable history;
  - re-simulated outcomes (tolerance 1e-12);
  - budget trajectory;
  - recomputation of all 50 aggregate rows against the saved CSV (tolerance 1e-12).
- Tamper tests: `TEST_REPORT.md`.

## Portability limits

- Same GM login host, same filer, same existing isolated environment. Not another computer, not a fresh
  dependency installation, and not an authenticated remote download.
- `followup24` is imported through `PYTHONPATH`, not installed as a package.
- The historical GM study root is supplied by explicit CLI path.
