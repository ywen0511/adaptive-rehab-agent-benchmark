# TEST_REPORT

Run `audit_20260920_20260921T022720Z`. All tests CPU-only, single-threaded, no network, no GPU.

## Command

```
PYTHONPATH=<repo>:<repo>/src OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES= \
  python -m pytest evidence_audit/tests harness_attr/tests followup24/tests -q
```

Ledger job `D_full_test_suite`: **75 passed, 1 skipped, 35.2 s, 0.175 GiB peak**, 0 GPU seconds,
0 live model calls.

## The eight required regressions

| # | Requirement | Test | Result |
| --- | --- | --- | --- |
| 1 | Conditional vs unconditional fallback losses differ | `test_conditional_and_unconditional_fallback_losses_differ` | pass — 0.90 on failure states vs 0.55 over all states on a constructed panel |
| 2 | Two-/three-source identities, `v=0`, `v=1`, missing output, failed repairs | `test_two_and_three_source_identities_and_degenerate_rates` | pass — three-source error < 1e-12; `v=0` yields `NA`, never 0; `v=1` leaves the fallback mean `NA` |
| 3 | Common-loss thresholds can disagree with actual failure-state scoring; actual flips match hand computation | `test_actual_default_flip_matches_hand_computation`, `test_common_constant_loss_threshold_can_disagree_with_actual_scoring` | pass — hand-computed gaps +0.20 / −0.20 reproduced exactly, flip detected |
| 4 | Selection-bias counterexample, coverage, NA and tie handling | `test_selection_bias_counterexample_and_coverage`, `test_tau_b_handles_ties_and_is_undefined_for_one_model` | pass — the easy-only model wins the conditional mean (0.10 vs 0.30) yet loses on the full panel |
| 5 | Seeded cluster pairing; repeats do not inflate independent clusters | `test_cluster_pairing_does_not_inflate_independent_units` | pass — repeats inside a patient leave the interval unchanged; relabelling them as new patients narrows it below 0.85x |
| 6 | Valid-action tapes cannot depend on an unused fallback | `test_unused_fallback_cannot_change_the_executed_series` | pass — identical executed series under three fallbacks including an absurd one |
| 7 | Action/source/loss tampering rejected even after hashes are recomputed | `test_component_tampering_is_caught_by_the_recomputed_identity`, `test_source_label_tampering_is_detected` | pass — edited loss breaks the identity by > 1e-3; relabelled source drops agreement below 1.0 |
| 8 | Guards reject oversize/timeout/forbidden; CPU entry points reject live calls | `test_guards_reject_oversize_and_overlong_requests`, `test_guard_terminates_a_job_that_exceeds_its_wall_limit`, `test_cpu_entry_point_refuses_when_the_policy_is_unlocked`, `test_single_thread_env_disables_gpu_visibility` | pass — over-budget requests raise, a 30 s job is killed at its 2 s cap, an unlocked policy raises, GPUs hidden |

Plus `test_reproduce_entry_point_runs_from_outside_the_repo`: the documented CPU-only entry point
runs from an external working directory and labels its fixture output software validation.

## Failures encountered and how they were resolved

Three tests failed on first run. None was resolved by weakening an assertion.

1. **`test_reproduce_entry_point_...`** — the fixture combined two panels whose models carried
   different default sets, so no contrast was computable and the writer raised `IndexError`. Two
   fixes: the reproduce entry point now uses one coherent panel, and `rank_flips.analyse` writes an
   explicit `no_contrasts_computable` status artefact instead of an empty file that could be
   misread as "no flips found".
2. **`test_cluster_pairing_...`, first attempt** — the interval width was exactly zero in every
   arm, so the test could not detect inflation. Cause: in the original fixture every patient had
   identical composition, giving the cluster bootstrap zero variance by construction. A
   heterogeneous panel was added.
3. **`test_cluster_pairing_...`, second attempt** — still zero. Cause: under the cheap fallback the
   model's own loss equalled the fallback loss, so the executed series was constant. The fixture
   now uses a fallback loss distinct from the model loss under both defaults. The test then
   discriminates correctly: repeats within a patient leave the width unchanged, while relabelling
   them as new patients narrows it.

Each of these was a defect in the *test*, not in the analysis, and is recorded here because a test
that cannot fail is worse than no test.

## Pre-existing suites

`harness_attr/tests` and `followup24/tests` were run unchanged and pass (60 tests, 1 skipped). The
skip is a pre-existing conditional test, not introduced by this phase. No pre-existing test was
modified or deleted; the corrections in this phase add analyses rather than change the production
scorer's behaviour.
