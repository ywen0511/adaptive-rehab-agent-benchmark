# PLAN — receiving_acceptance_20260923T195439Z (PROMPT_REAL_EVIDENCE_FINISH_20260924.md)

Frozen before any scientific outcome of this run was inspected. Amendments appended with
timestamps; nothing above an amendment is edited afterwards.

Worktree `arb_real_evidence_finish`, branch `real_evidence_finish_wt`, from
`fix/offline_acceptance_20260924` tip `cbfa8ab`. Required base `a58aa55` (`zt_0924`)
verified as an ancestor. `main`, `zt_0923`, `zt_0924` and the prepared branch are untouched.
The preceding acceptance bundle `receiving_acceptance_20260923T104330Z` is never overwritten.

## Standing on my own prior report

`reports/local_completion_20260924/ERRATA.md` reviews my previous bundle and raises nine points.
I treat them as **findings against my work to be verified and corrected**, not as instructions to
restate. Each is carried as a planned check below with its own accept rule, and each will be
answered from source, including the ones that would exonerate me.

| # | Errata point | Planned response |
| --- | --- | --- |
| 1 | F4 loader claim overstated at `a58aa55` | identify the **exact executed source hash** of `paper_assets.py` in the zt_0923 run before asserting anything about that past run; correct or withdraw F4 |
| 2 | coverage table still stale in the committed report | rebuild by an **explicit join** of `closed_<condition>` journals to `<condition>` step files, preserving both filenames, with `present/missing/uncertain/not_applicable` |
| 3 | "all old bounds more conservative" is false | recompute every bound from **full-precision regenerated output**, report each difference and its direction |
| 4 | "at most 7%" lacks a denominator | state each width comparison with its explicit denominator |
| 5 | point estimates not identical to 4 dp | compare **unrounded** estimates |
| 6 | environment isolated, not NumPy specifically | controlled dependency comparison + a true **ULP-distance** diagnostic, not a relative-error proxy |
| 7 | counts are per model | report per-model denominators explicitly |
| 8 | successful raw acceptance not independently in git | state what is hash-referenced in private staging vs verified here |
| 9 | publication status is phase-specific | record that the bundle was later published to `zt_0924` |

## Planned checks

| # | Check | Accept / record rule fixed in advance |
| --- | --- | --- |
| A1 | Locate atlas, followup, main run; verify reused copies against recorded receipts | any hash mismatch stops the affected empirical step |
| A2 | Atlas authenticated against the frozen digest `1914837e…`, with its receipt context | authenticates **bytes since that receipt**, never the generating process; a fresh self-hash may not replace a mismatch |
| A3 | Rebuilt joined coverage table over every planned model and stage | four-valued status; no available-only filter |
| B1 | `environment_snapshot` under the producing interpreter and the locked interpreter, to distinct files | both retained, success and failure |
| B2 | Separate reproducibility environment definition; root `uv.lock` preserved | record package/build/platform differences |
| B3 | Atlas + both Stage-D replays + full main closed loop under that isolated environment | machine-readable receipts for **successes and failures**; if exact replay still fails, retain and restrict the claim |
| B4 | ULP-distance diagnostic and controlled dependency comparison | no single-cause attribution without a controlled comparison |
| C1 | `fixed_history_validator` with **every planned model** | no available-only subset; a genuine validator defect gets a preserved failing receipt, a synthetic regression and a minimal fix — never a weakened check |
| C2 | `aggregate_acceptance --scope all` | estimate cost first; if it exceeds 600 s / 2 GiB, report the branch blocked rather than split it |
| C3 | corrected `selection` and `rank_flips` into new outputs, compared with `completion_20260921T035501Z` | same-generator reproduction, **not** independent statistical acceptance |
| D1 | Panel manifest re-derived from frozen design; duplicates rejected even when scores agree | canonical invocation chosen by a **score-blind** rule stated before looking at scores; both originals preserved |
| D2 | endpoints, sensitivity, `paper_assets`, figures with `--panel-manifest` and new destinations | absent instrumentation counters are **not** zero |
| D3 | Reconcile the seven bounds at full precision | each comparison carries its denominator |
| E1 | New manuscript working copy; `manuscript_inventory`; apply revision + claim map | structural pass is not empirical or PDF acceptance |
| E2 | Rebuild PDF, inspect all pages | original `paper2/` preserved |
| F1 | Full offline tests, copied-checkout and outside-working-directory checks | synthetic passes never substitute for real-data passes; every skipped essential test disclosed |

## Prespecified decisions

- **Duplicate invocation canonical choice (D1), fixed before inspecting any score:** where a
  condition directory holds multiple invocations, the canonical one is the invocation whose
  directory name sorts **last by its timestamp component**, i.e. the most recent run, chosen
  without reference to any progression value. Both originals are preserved. Score agreement is
  recorded as a separate observation and is explicitly **not** the selection reason.
- **Exact state identity is not relaxed.** No rounding of state hashes, no tolerance change, no
  substitution of recorded hashes for reconstructed ones.
- **Estimand unchanged.** M1, rewards, splits and inclusion rules unchanged.
- **Cost:** zero. No GPU, no model call, no paid service.

## Out of scope

Any model or GPU execution; any publication or transfer; changing the primary estimand; claiming
population-of-runs coverage from two runs; rewriting historical scorer/CSV/PDF files.
