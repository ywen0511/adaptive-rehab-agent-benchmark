# Test report (followup24_v1)

Final supervised run: `CPU_LEDGER.jsonl` id `0034_final_tests`, 2026-09-14T23:07Z. Command in `COMMANDS.md`.
Interpreter: CPython 3.11.16, isolated locked `.venv` (numpy 2.4.6, pandas 2.3.3, pytest 9.1.1). Working
directory `/tmp` (not the project). Result: **23 passed, 0 skipped, 0 failed** in 6.6 s. The full log is in the
restricted bundle at `logs/pytest_final.log`. An earlier run (`0018_tests`, 22 tests) also passed.

| Test | Invariant |
| --- | --- |
| `test_prior_pool_membership_excludes_validation_nontrain_and_evaluated_patients` | New pool = train AND NOT validation AND not an evaluated patient |
| `test_priors_have_no_own_fit_and_truth_guard_rejects_same_patient` | No own-fit candidate; the guard rejects current-episode/same-patient truth; without patient exclusion every small-pool KPT prior leaks |
| `test_excluding_retriever_requires_and_enforces_trusted_exclusion` | Retrieval refuses to run without a trusted exclusion; never returns the same episode or patient; identity not rendered |
| `test_historical_retriever_has_no_self_exclusion_probe` | Unit probe on the historical GM `Retriever`: it returns the current episode (confirms the v1 defect) |
| `test_fixed_and_posterior_planners_differ_only_in_mixture_weights` | Same candidate filters (identical posterior diagnostics); fixed planner uses the initial weights and is invariant to outcomes; posterior planning weights equal the posterior; identical actions with a single candidate |
| `test_posterior_weighting_can_change_actions_in_a_constructed_world` | The posterior planner can act differently (the zero feedback gain is not vacuous) |
| `test_neumaier_sum_reproduces_python312_builtin_sum` | Reconstructs CPython 3.12 `sum()` for `elapsed_days` |
| `test_oracle_table_matches_exact_oracle_and_losses_telescope` | DP value equals the owner's `exact_oracle`; per-step conditional losses sum exactly to episode regret and are nonnegative |
| `test_audit_validation_replica_matches_environment` (9 cases) | Audit validity classification equals the environment's: valid, off-grid, budget/future-minimum, invalid JSON, bool, excessive, empty, duplicate keys, missing field |
| `test_stream_recompute_detects_tampering_and_missing_rows` (clean/tamper/drop) | Recompute reports 0 discrepancies on clean data; detects a 1e-6 outcome tamper whose reward was made consistent; detects a missing final step row (incomplete item) |
| `test_selection_is_one_per_patient_deterministic_and_regret_blind` | Deterministic hash selection independent of input order, one episode per patient, all splits |
| `test_diagnostic_replay_passes_and_rejects_rehashed_tampering` | Semantic replay passes. Fails on a changed outcome, a dropped trajectory and a changed aggregate even after the manifest is re-hashed |
| `test_supervisor_refuses_budget_overrun` | The CPU supervisor refuses a command that would exceed the cumulative allowance |

**Not covered, because the component was not implemented (Stage C/D not attempted):**

- live-runner interruption at each persistence boundary;
- quota exhaustion, timeouts and empty responses from a backend;
- both-view equivalence of the Stage C prompts;
- first-plus-repair token accounting in a new journal.

The Stage A recomputation does check first-plus-repair token fields and row/call correspondence on the real
v1 logs.
