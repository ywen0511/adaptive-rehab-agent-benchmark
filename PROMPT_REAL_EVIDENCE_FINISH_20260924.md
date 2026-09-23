# Receiving agent: finish existing-evidence acceptance and manuscript reconciliation

Execute this task when the project owner assigns you this file. Do the work, not
just another plan. Continue independent branches when one is blocked; do not ask
again for routine implementation choices within this scope. This prompt replaces
older execution queues for this task, not privacy, frozen-evidence or zero-cost rules.

Repository: `https://github.com/ywen0511/adaptive-rehab-agent-benchmark` (PRIVATE).
Prepared from `zt_0924` at `a58aa55e11014cb8cb30b33d92a9e3e5daf5d112`, in local branch
`fix/offline_acceptance_20260924`. This file's local existence is NOT a push receipt.
Use the owner-shared commit containing this file and its tests; record actual HEAD
and require the stated base as an ancestor. Do not reset to the base and lose fixes.
Preserve existing dirty work. Work on a separate branch/worktree; never force-push.

## Read first, in order

1. `docs/AGGREGATE_ACCEPTANCE_20260924.md`
2. `reports/local_acceptance_extension_20260924/FINAL_REPORT.md`
3. `reports/local_acceptance_extension_20260924/CLAIM_EVIDENCE_MAP.md`
4. `docs/OFFLINE_COMPLETION_20260924.md`
5. `reports/local_completion_20260924/FINAL_REPORT.md` and `ERRATA.md`
6. `reports/local_completion_20260924/MANUSCRIPT_REVISION.md`
7. `AGENTS.md`, `README.md`, `docs/PRIVATE_RELEASE.md`, `docs/ZERO_COST_HANDOFF.md`
8. The historical receiving report at
   `reports/receiving_acceptance/receiving_acceptance_20260923T104330Z/FINAL_REPORT.md`

Read the remaining repository-required docs before implementation edits. The historical
report is evidence to check, not authority to mark its unresolved items passed.

## Absolute boundary

- ZERO additional monetary cost. No paid APIs, GPU jobs, training, new model calls,
  hosted CI, credit purchases or automatic fallback to another service/model.
- This phase uses existing artifacts and free offline CPU processing only. Free
  dependencies may be installed in a new isolated environment, never global/Conda mutation.
- Do not modify original runs, raw journals, frozen reference files or manifests.
  Copy when necessary; new checks and candidate assets get new paths and hashes.
- No credential material in code, chat or logs. Keep patient-derived records, priors,
  raw prompts/replies and trajectory dumps in approved private local staging, not
  coding-service context or GitHub reports. Logs must be reviewed/redacted before sharing.
- Do not change M1, rewards, splits, inclusion rules or primary estimand. Do not
  weaken exact state identity/tolerances or bypass execution/cost/privacy guards.
- No commits, push, merge, PR, HF transfer, public release or submission without
  separate applicable owner approval. Assignment to verify is not publication authority.
- Use one compute process and one thread per numerical library, with the existing
  <=600-second, <=2-GiB per-check supervisor. Estimate workloads before launch. There
  is no arbitrary overall deadline or requirement to consume time; stop an oversized
  branch and report it, rather than silently raise caps or split to conceal load.

## Output and provenance

Create a unique UTC `run_id` and NEW directories:

- `outputs/receiving_acceptance/<run_id>/`: restricted raw copies, detailed diagnostics,
  new environment definitions and candidate paper assets;
- `reports/receiving_acceptance/<run_id>/`: sanitized plan, checks, coverage, source/
  environment hashes, limitations and final owner report.

Never overwrite the preceding acceptance. Record planned versus exploratory checks,
all commands/exit statuses/resources, input paths privately, hashes, code changes,
and failures/skips. Local staging is permitted but is NOT completed remote delivery.

## A. Recover and authenticate what already exists

Locate the producing machine's original atlas
`20260912T221315Z_atlas_build_1f070f`, followup run
`followup24_v1_20260915T015604Z`, and main run
`harness_attr_20260916T034836Z`. Reuse the earlier verified copies only after checking
their hashes against the recorded receipts. Do not regenerate missing responses.

Use the atlas's previously frozen independent manifest digest
`1914837ece87bfe129613e0bfb2d073a3fdf284639550296d20cc1614acd7c09`, verifying its
original receipt context. It authenticates bytes since that receipt, not the full
generating process. Do not replace a mismatching manifest with a fresh self-hash.

Rebuild the incorrect coverage table: join `closed_<condition>` journals with
`<condition>` step files explicitly, preserving both filenames. Count every planned
model and every stage, distinguishing `not_applicable`, `missing`, `uncertain` and
`present`. Include fixed requests/records, raw first and repair replies, all prior
files, complete exports, corrected public panel JSON/CSV tapes and quarantine records.

If these are absent, stop the affected empirical step and report exactly which
private artifacts are required. Old September-12 HF revisions do not contain the
later runs; do not substitute `main`, a public repository or new fabricated inputs.

## B. Exact replay environment, without tolerance relaxation

1. Run `evidence_audit.environment_snapshot` using both the actual producing
   interpreter and the repository's isolated locked interpreter, to distinct files.
2. Recover original dependency/build/container provenance when available. Inventory
   only name/version pairs is not a resolver lock or proof of numerical portability.
3. Prepare a SEPARATE reproducibility environment definition; preserve root `uv.lock`.
   Reconstruct in isolation and record package/build/platform differences. Do not claim
   Python/NumPy alone caused drift without a controlled dependency comparison.
4. Run atlas verification, both Stage-D model replays and full main closed-loop replay
   under that isolated environment. Commands are in the offline completion/local audit
   handoffs. Save successful AND failed machine-readable receipts; checksums of absent
   files or prose "passed" are not a substitute.
5. If exact replay still fails, retain that result and restrict the reproducibility
   claim. Continue fixed-history/public/engineering branches where possible. Do not
   round state hashes, alter canonical records or use recorded hashes as reconstructed ones.

## C. Fixed histories, repairs, summaries and rankings

Run the new validator with every planned model (no available-only filter):

```bash
python -m evidence_audit.fixed_history_validator \
  --run-dir "$MAIN_RUN" --atlas-run "$ATLAS" \
  --summary "$MAIN_REPORT/fixed_history_summary.csv" \
  --ranking-recovery "$MAIN_REPORT/ranking_recovery.csv" \
  --out "$OUT/fixed_history_acceptance.json"
```

This makes no model calls. It reconstructs histories/requests, enforces conditional
repair dispatch, re-derives actions/losses and compares complete CSVs. If it identifies
a genuine validator defect against authentic historical artifacts, preserve the failed
receipt, add a synthetic regression and apply a minimal documented fix. Do not weaken
coverage, identity, missing-value or information-permission checks just to pass.

Then use the new aggregate tool (the fixed-only validator does not cover these):

```bash
python -m evidence_audit.local_check --out "$OUT/checks" --label aggregate_all --timeout 600 -- \
  python -m evidence_audit.aggregate_acceptance \
  --run-dir "$MAIN_RUN" --atlas-run "$ATLAS" --report-dir "$MAIN_REPORT" \
  --scope all --out-dir "$OUT/aggregate_all"
```

It covers parser sensitivity/shift, closed-loop aggregates/rank tables, fixed
invariance, default-only rollouts and legacy summary JSON. Original inputs stay
read-only. Its critical-loss check is arithmetic ONLY. It does NOT validate the
corrected tau-b/observed-flip bootstrap outputs used by the current paper. After
fixed-record acceptance, execute the corrected selection/flip commands in
`docs/AGGREGATE_ACCEPTANCE_20260924.md`, compare their complete outputs and provenance,
and reconcile the corrected paper tables. Use the claim map to track all endpoints.
The historical analysis command writes into its run directory: do not use it on
immutable source runs. The default replay trace is RESTRICTED and must stay out of GitHub.

Use the new receipt's exploratory observed-default reversal counts only as descriptive
checks on accepted records; they are not independent sample counts or a new primary
endpoint. Inspect model-specific invalid subsets and successful repairs. The old
common-scalar critical-loss formula does not by itself establish observed reachable
rank inversions. Enum decoding is a changed system, not ground truth for the
unconstrained model. Correct overclaims or explicitly defer unsupported claims.

## D. Public-panel assets and uncertainty

- Use the frozen-design-derived expected-world manifest, never successful files to
  infer expected identities. Preserve the derivation and source hashes.
- Reject duplicate identities even if scores agree. If already-approved duplicates
  are quarantined in a working copy, preserve both originals and the independent,
  score-blind reason for selecting the canonical invocation. Do not cherry-pick.
- Run endpoints, sensitivity, `paper_assets` and figures with `--panel-manifest`,
  new output destinations and full required action tapes. The instrumentation path
  now rejects missing/invalid counters; absent counters are not zero.
- Reconcile the seven stale bounds using full-precision regenerated outputs, not
  values copied from Markdown. Correct the erroneous "all more conservative" and
  "at most 7%" descriptions, specifying each comparison's denominator.
- Distinguish historical, conditional-world and exploratory crossed-run intervals.
  No two-run method here is certified for population-of-runs 95% coverage. Do not
  silently change the estimand; keep a bounded internal draft if owner choice remains.

## E. Whole-manuscript reconciliation, not just a clean PDF build

Create a new manuscript working copy and apply `MANUSCRIPT_REVISION.md` together with
`reports/local_acceptance_extension_20260924/CLAIM_EVIDENCE_MAP.md`. Regenerate a source
inventory with `evidence_audit.manuscript_inventory`; its structural pass is not
empirical or PDF acceptance. Audit abstract,
methods, theory assumptions, results, captions, tables, figures, discussion and supplement.
Trace every numerical claim to the accepted source and analysis scope. Avoid contradictory
captions (corrected versus unseeded worlds, first-run versus replicate pooling, differing
interval scopes). Remove or clearly mark unverified claims rather than preserve them as facts.

Regenerate all changed assets from accepted inputs, compile the new PDF, and inspect
all pages for overflow, clipped tables, unresolved references and misleading captions.
Save source/PDF hashes and the claim-to-evidence table. Original PDFs remain untouched.
If no free TeX installation is available, retain source and explicit build blockage;
do not buy/install a system-wide product or call a paid conversion service.

## F. Acceptance and final report

Run the complete offline tests and copied-checkout/outside-working-directory checks.
Preserve missing-input/revision refusal and semantic tamper rejection. Synthetic passes
cannot replace real-data passes; disclose every skipped essential test.

Deliver an English final report with:

1. Separate verdicts for atlas, Stage D, nine-model closed loop, fixed histories,
   each aggregate/ranking surface, public panel and manuscript consistency.
2. Exact numerical environment(s), installed/source hashes, replay results and limits.
3. Discrepancies, minimal fixes, preserved failures/skips and complete evidence coverage.
4. Which scientific conclusions survive, which are narrowed or withdrawn, and any
   unresolved owner choice (especially estimand and genuinely new evidence collection).
5. New manuscript location and claim-to-evidence map; internal-draft status if appropriate.
6. Local artifacts versus remotely verified artifacts and proposed private destinations.

Proposed destinations after separate authorization: small reviewed code/reports to
the existing private GitHub repository; raw runs and detailed restricted diagnostics
to private HF `adaptive-rehab-research/adaptive-rehab-runs`; frozen inputs to
`adaptive-rehab-research/adaptive-rehab-inputs`. No new checkpoint is expected.

Finish all unblocked in-scope work. Do not repeatedly retry unchanged blockers, start
new inference to conceal absent logs, or label the entire research finished because
an installation/test batch succeeds. Return the report and remaining decisions to the
owner; do not auto-publish or proceed to GPU/model experiments.
