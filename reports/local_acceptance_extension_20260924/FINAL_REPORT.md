# Local acceptance extension — final report

Base: `zt_0924`, `a58aa55e11014cb8cb30b33d92a9e3e5daf5d112`.
Branch: `fix/offline_acceptance_20260924`, uncommitted local changes.

**Verdict: the three assigned local extensions are implemented and offline-tested.
Real-study acceptance, a validated revised paper and remote delivery remain incomplete.**
No GPU, model generation, paid service, credential operation, commit, push or upload
was used in this extension. All newly authored handoff documents are English.

## Delivered

1. **Closed-loop aggregate and ranking acceptance.** Replays raw trajectories first,
   then independently reconstructs historical episode-weighted means, patient-cluster
   bootstrap bounds, model/default attribution, token accounting, ranking stability
   and rank reversals. Complete table joins reject missing/duplicate/extra cells;
   zero-valid conditional means remain undefined. Rank receipts show when measured
   and conditional-valid comparisons use different model subsets. The historical
   tau-a-like convention is explicitly distinguished from corrected tau-b.
2. **Parser sensitivity and default/reference policy acceptance.** Re-parses exactly
   the same saved first replies under strict/fence-tolerant rules without generation,
   checks shifts and fixed default invariance, replays six baseline/reference policies,
   independently computes oracle regrets and checks telescoping totals. Restricted
   baseline action/outcome/hash traces are saved privately. Historical critical-loss
   arithmetic is checked without endorsing the withdrawn reachability interpretation.
   The all-scope path also independently reconciles `analysis_summary.json`.
3. **Manuscript evidence inventory.** A [30-row reviewed claim-family map](CLAIM_EVIDENCE_MAP.md)
   covers theory, main study, public environments, reproducibility and publication
   claims. [Static source inventory](MANUSCRIPT_INVENTORY.json) indexes 215 macro
   definitions (189 reachable), 29 reachable TeX files, four unused TeX files and 31
   asset references. No missing reachable literal asset or duplicate active macro was
   found. This is NOT empirical validation, source-citation verification or PDF QA.
4. **Actionable handoff.** Updated README/AGENTS/docs and the root
   [receiving prompt](../../PROMPT_REAL_EVIDENCE_FINISH_20260924.md). The receiver now
   has executable commands rather than an instruction to implement these validators.
   Corrected tau-b/observed-flip analyses remain explicitly separate from legacy
   aggregate checks, with their exact regeneration commands and historical comparator.

## Additional bug actually found and fixed

The historical scorer crashed when a small/zero-coverage panel yielded undefined
ranking recovery: it attempted to serialize NaN with strict JSON. It now writes null
for structurally absent summary quantities. Defined estimates, CSV conventions,
M1 equations, rewards, splits and scientific endpoints are unchanged. Combined
synthetic integration verifies null handling and rejects a subsequently altered count.
See [change log](CHANGELOG.md) for the prospective/exploratory distinction and failures.

## Verification

| Check | Result |
| --- | --- |
| Full existing + new offline suite | **505 passed, 53 skipped, 0 failed**, 89.17 s test time; supervisor 90.08 s |
| New aggregate integration | 20 tests: raw first/repair/closed evidence, historical exporter compatibility, parser/default/rank/JSON checks and semantic mutations |
| New manuscript-index tests | 3 tests including missing assets, duplicate active macros and write/collision refusal |
| Full combined synthetic fixture | 3 synthetic models, 864 fixed counterfactual rows, 432 fixed-summary cells, 60 closed episode rows and 24 baseline steps; all-scope reconciliation succeeds |
| Unequal sizes and failure boundaries | Unequal patient clusters/horizons, non-pooled conditional means, ties, all-invalid cells, missing/duplicate/NA/modified metrics and prior leakage tested |
| Independent copied checkout | **740 files**, cached locked install in a new venv, unrelated working directory, **99 tests passed**; [receipt](PORTABILITY.json) |
| Missing inputs / unlocked revision | Refused with expected exit AND error reason; not mistaken for successful hydration |
| Missing Git | Synthetic seven-policy/two-view rollout and 112-transition replay passed; Git provenance explicitly unknown |
| Lint / formatting / diff hygiene | Active source/tests/scripts + changed audit modules passed; seven extension modules formatted; `git diff --check` passed |

The copied checkout uses the SAME Mac and cached free dependencies. It is not Linux,
another physical machine, producer-environment acceptance or a verified remote clone.
Numerical implementation file hashes were checked equal between the current checkout
and copied checkout. Final owner-facing reports/receipts were written after that copy;
they do not alter the tested implementation.

`SYNTHETIC_AGGREGATE_ACCEPTANCE.json` is the positive receipt emitted by the combined
synthetic regression **before** that test deliberately corrupts a summary count and
checks refusal. Pytest fixture folders include intentional negative-test data; do not
treat them as an authenticated clean historical dataset. Re-running the regression
recreates the positive and negative cases. No original patient data was hydrated.

The 53 skips remain listed in `checks/full_suite_v1.log`: missing private inputs,
historical runs/environments and separately supervised paths. They are NOT passes.
The producing environment's previously reported real numerical discrepancies have
not been erased or fixed by these synthetic tests.

## Resource and preservation record

Seven supervised commands, including two preserved failed integration attempts,
used **166.77 seconds** in this extension (about 2.8 minutes). Including the earlier
141.32 seconds gives **308.09 seconds** of supervised checks across both local phases,
well below the shared 3,600-second plan. Code review/writing time is not CPU experiment
time. Largest extension sampled process-tree RSS: **610,369,536 bytes (~582 MiB)**.
Each check used one numerical thread, <=600 seconds and sampled RSS <=2 GiB.
This is sampling-based monitoring, not a kernel memory sandbox.

`checks/resources.jsonl` preserves command, exit, timeout, runtime and memory receipts.
`environment.json` records the managed isolated environment. `FINAL_VERIFICATION.json`
records current changed/new-file hashes and unchanged historical protected files.
The preceding completion's report and receipt remain untouched historical snapshots;
their old source hashes should not be mistaken for this extension's current versions.

New reviewed artifacts: `reports/local_acceptance_extension_20260924/`.
Synthetic/copy staging: `outputs/local_completion_20260924/aggregate_extension/`.
Original adaptive files, frozen reference manifests, root lock, execution/remotes
policies, historical reports and `paper2/` remain unchanged. Local saved files are not
remote delivery. The cost statement applies to this phase, not to past cluster billing.

## Remaining work and recommendation

**Do not launch another GPU study yet.** The highest-value next step is free offline
acceptance on the producing machine using the updated root prompt:

1. Authenticate the original atlas and all later raw runs; recover a separate exact
   producing environment and deliver actual replay receipts.
2. Run fixed and aggregate acceptance on ALL planned models. Regenerate corrected
   selection/tau-b and observed-flip bootstrap outputs from the accepted fixed export,
   reconciling complete outputs rather than accepting legacy tables by proxy.
3. Reconcile complete public panels, uncertainty scopes, seven stale bounds, figures
   and macros. Two runs cannot certify general run-population confidence coverage.
4. Apply the claim map in a NEW manuscript working copy, regenerate from accepted
   evidence, compile and visually inspect it. Historical paper files are preserved;
   no new validated paper/PDF is claimed here.

Changed estimands, new live evidence collection, publication and transfers still need
applicable owner authorization. No new model inference is necessary to perform the
currently blocked data/replay/manuscript work. The tools are ready locally; the missing
ingredient is original evidence on the other machine, not more local smoke tests.
