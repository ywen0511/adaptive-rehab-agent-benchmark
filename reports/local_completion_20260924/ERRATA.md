# Source-checked errata to the receiving acceptance

The report bundle at
`reports/receiving_acceptance/receiving_acceptance_20260923T104330Z/` is preserved
byte-for-byte. This document is a later review against commit `a58aa55`, not an
edited historical receipt or a rerun of the empirical data.

## Confirmed inconsistencies

1. **Public loader finding F4 is overstated for the committed code.** At `a58aa55`,
   `paper_assets.main` already constructs `PublicStudy` and assigns
   `load = study.load`. The shared loader rejects duplicate world identities;
   `checks/endpoints.log` also records that rejection. The private permissive
   loop that remains is `expert_stats`, for instrumentation counts. This local
   patch removes that second file-reading path and reads validated metadata only.
   A synthetic CLI regression rejects duplicates before producing any assets.
   It is not established that the committed main path silently accepted duplicates;
   identify the exact executed source hash before making that claim about a past run.
2. **Coverage table remains stale.** `EVIDENCE_COMPLETENESS.md` splits
   `closed_<condition>` journal labels from `<condition>` step labels, then prints
   `NO` for the latter. The final report says this pairing error was corrected,
   but the committed table is still inconsistent. Treat its detailed table as
   superseded, not as evidence that real step files are absent. Rebuild a joined
   inventory from the original files on the producing machine.
3. **Not all old CI bounds are more conservative.** In
   `CLAIM_RECONCILIATION.md`, `CraftQwenRandomHi` changes from 0.092 to 0.093:
   the old upper bound is lower. Other shown changes generally narrow the old
   intervals. Remove the universal statement, keeping every actual difference.
4. **Specify the denominator for interval-width comparisons.** The displayed
   Crafter/Llama widths 0.0316 (conditional) and 0.0358 (crossed-run) differ by
   about 13.3% relative to the smaller width. Relative to the historical 0.0334,
   0.0358 is about 7.2% wider. Thus "at most 7% across all methods" is not accurate.
   Use full-precision outputs when making the final comparison.
5. **Point-estimate display is not literally identical to four decimals.** The
   table itself shows BabyAI values -0.2563/-0.2562 and -0.2438/-0.2437. These may
   be floating-point/rounding boundary effects, not substantively different effects;
   compare unrounded estimates rather than claim displayed equality.
6. **Environment is isolated, not the changed dependency.** Both Python
   (3.12.14 vs 3.11.16) and NumPy (2.3.5 vs 2.4.6) differ. Cross-testing validators
   isolates the environment from validator source, but does not isolate NumPy as
   the single cause. A relative error near machine epsilon alone also does not prove
   an exact count of ULPs for every scalar; an ULP-distance diagnostic would be needed.
7. **Counts are per model.** The locked-environment Stage-D log shows 2048 expected
   states and 44 stopped trajectories for EACH of the two models, not combined.
8. **Successful raw acceptance is not yet independently available here.** Git
   contains the locked-environment failing logs and report summaries of the producing-
   environment passes. The successful JSON files are referenced by hash under private
   staging. Their presence in an inventory is not redownload/replay verification.
9. **Publication status is phase-specific.** The report says "no commit/push" for
   its execution phase; its bundle subsequently appears on `zt_0924`. Do not use
   that historical sentence to deny the later Git publication, or to infer HF delivery.

These corrections do not recompute or overturn the four reported headline effects.
Two model runs still do not certify population-of-runs confidence-interval coverage.

## Additional source-review finding: fixed-history inversion formula

This was found while implementing acceptance, not a prespecified new experiment.
`harness_attr.score.analyse` estimates a critical default loss using
`v_a MAS_a + (1-v_a) ell = v_b MAS_b + (1-v_b) ell`, then compares `ell` to the
range of unconditional default means. For heterogeneous records, the actual default
contribution is each model's mean **on that model's invalid subset**, not necessarily
the same scalar `ell`, and not necessarily the unconditional default mean. In repair
conditions, successful repair contributes a third term as well. Consequently:

- the old `rank_inversion.csv` formula can describe a hypothetical common constant
  fallback loss under stated assumptions; it does not by itself prove an observed
  ranking inversion is reachable by the available defaults;
- actual default-induced reversals must be computed directly from fully validated,
  matched per-record executed losses; preserve all invalid subsets and repairs;
- `ranking_recovery.csv` compares to enum decoding, which changes the system. It is
  not identification of the counterfactual quality of the unconstrained model;
- conditional-on-valid means can select different subsets across models. Label their
  descriptive interpretation and zero-valid exclusions; do not call them automatically
  unbiased, comparable intrinsic model ability.

Historical scorer/CSV/PDF files are not rewritten here. The new fixed validator
reconciles raw fixed rows and, when explicitly supplied, the fixed summary and
historical ranking-recovery statistic. It does not claim validation of the critical-
loss interpretation, all other rank tables, or the entire manuscript.
