# CHANGELOG (followup24_v1; append-only; times UTC)

- 2026-09-14T04:11:03Z: Run started. Ledger created with plan SHA-256
  `73f75ffd4feab5342cb0b45c29a7377eb01fc873c65ff702b2eef2039639330a`.
- 2026-09-14T~04:35Z to 22:27Z: Agent blocked on a structured operator question (zero-charge
  confirmation). No work was done in this window. The hour-4/8/16 checkpoints were missed; disclosed in
  `PROGRESS_hour18.md`.
- 2026-09-14T22:27Z: Operator confirmation recorded in `LEDGER.jsonl`.
- 2026-09-14T22:30Z: Decision under plan sections 2 and 8: GPU Stages C and D are not attempted.
  Reasons: the run is past hour 16 (stop waiting for compute), and the hour-20 dispatch cutoff cannot be
  met with the mandatory Stage A/B gates plus a tested narrow live-release path and fake-backend tests.
  No limit was raised.
- 2026-09-14T22:34Z: Implementation finding in Stage A (not a result-driven change). The GM runs executed
  the owner's environment under CPython 3.12, whose builtin float `sum()` is compensated. The owner's
  locked environment (CPython 3.11) gives a 1-ULP-different `elapsed_days` for some records. The audit
  reconstructs records with 3.12 semantics and counts affected rows as information.
- 2026-09-14T22:44Z: Stage B design, frozen before the CPU diagnostic was run (exploratory, conservative).
  The new prior pool is `pool == train AND NOT validation AND patient not among the selected
  (evaluated) patients`, so no current-episode or same-patient truth can enter a candidate. This is
  stricter than the plan's minimum rule (`train AND NOT validation`) and is recorded as such.
- 2026-09-14T22:33Z: Supervised command `0000_recompute_constrained` ran with the naive-sum reconstruction.
  It reported canonical-hash mismatches that were an audit-code artifact. Its audit outputs (not historical
  evidence) were superseded by `0002_recompute_constrained_v2`; the ledger entries remain.
- 2026-09-14T23:00Z–23:02Z: Commands `0016_audit_summary`, `0022_cpu_feedback` and `0024_cpu_feedback_replay`
  failed on a missing `patient_cluster` column in the v1 atlas metadata. The fix derives it from the privileged
  plan. They were rerun as `0020` and `0026`/`0028`. No partial bundle was created.
- 2026-09-14T23:04Z: Added a sanity check (`0030_posterior_sanity`) and a unit test after observing zero
  posterior/fixed action disagreement, to rule out a vacuous null. This is an exploratory verification, not a
  change to the diagnostic.
- 2026-09-14T23:12Z: Final reports written. No GPU job, model call, commit, push or upload occurred. No project
  process or LSF job remains.
