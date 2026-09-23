# Local completion report — 23 September 2026

Publication note: this report records the local audit BEFORE the owner's later
approval to commit and push the reviewed bundle to private branch
`fix/local_closure_20260923`. The historical audit-phase no-push/no-commit statements
below and in `provenance.json` remain scoped to that phase. Subsequent publication
does not certify the missing real-data checks or authorize new experiments.

## Bottom line

The locally executable hardening and review work is complete for this pass. The
research itself is NOT complete or submission-ready. Existing cluster evidence
still needs delivery and independent acceptance; more GPU work is not the next
priority. No live model, GPU, paid API, upload, commit or push was performed.

Changes are in the project's isolated worktree `.handoff_checks/local_closure_20260923`,
local branch `fix/local_closure_20260923`, based on remote `zt_0923` commit
`a61309a850651822b204af7996659d5cbec8f587`. This is local work, not remote delivery.
Frozen Git-tracked reference manifests and historical results were preserved.

Read [the receiving instructions](../../docs/LOCAL_AUDIT_HANDOFF_20260923.md)
for exact commands, required raw files, private repository destinations and gates.

## Verified locally

| Acceptance item | Evidence and scope |
| --- | --- |
| Full CPU regression | **441 passed, 53 skipped**, 45.96 seconds test runtime; `checks/final_cpu_regression.log` |
| Stage-D strict replay | Portable synthetic journals cover valid actions, invalid text, service failure and uniform fallback; incomplete/duplicate identities, metrics, NaN, tokens, raw reply and state/action tampering are rejected |
| Main-study closed-loop replay | New separate validator checks all five main-study conditions and four agent/view systems; synthetic positive case reconciles 20 episode rows; request/default/coverage/metric tampering is rejected |
| Public-panel path | Synthetic full-sized panels exercise endpoints, sensitivity and the figure. A coordinated seed change in EVERY condition still fails the frozen-manifest check despite matching counts and cross-condition identities |
| Integrity anchors | Atlas self-hashes without an independently pinned original manifest are not accepted; missing hashes do not mean agreement |
| Resource failure paths | Timeout, process-tree accounting, failed-launch lock cleanup and preservation of caller hard address-space limits tested |
| Copied-directory startup | 661 allowlisted files copied; fresh offline locked environment installed; imports and 37 portable tests pass from an unrelated working directory; synthetic analysis replay completes |
| Revised manuscript | New **38-page internal audit PDF**, built and all pages visually inspected; historical PDF/numeric tables retained |
| Dependency lock | New `audit` extra supplies SciPy, Matplotlib and Pillow; final offline locked sync succeeds |

The copied-directory check is on the same Mac, not another computer or Linux. Its
37-test copy predates the final additional full public-panel integration test;
that test passed in the final source-tree regression. Skips are not passes. They
include private inputs/frozen payloads, actual model journals, BALROG dependencies,
and separately supervised pilot checks. The exact reasons are preserved in the log.

## Substantive changes

### 1. Validation no longer treats absence as success

- Stage-D metric comparisons require complete identities and all required finite
  fields; absent columns, blank cells, NaN and duplicate records fail.
- Journal coverage, dispatch uncertainty, raw replies, execution source, taxonomy,
  dose, budget, outcomes and token accounting are cross-checked.
- The oracle uses an independently implemented impulse convolution and dynamic
  program, plus brute-force checks on small horizons.
- Main-study replay is separate from Stage D. It reconstructs permitted requests,
  tool recommendations and prior exclusions, and checks every declared model,
  condition, episode and agent/view against saved episode metrics.
- Public endpoints, macros and figures share strict loading. Required floor
  replicates and expected worlds cannot silently disappear. The expected manifest
  must come from a trusted frozen design, not observed successful files.
- The headline figure now requires the full planned replication and records its
  conditional interval scope in lineage. Historical figures were NOT regenerated
  from unavailable empirical data.

These are software acceptance improvements. The new main-study validator reuses
the versioned parser, default policies and planner/request contract; it is not an
independent implementation of every component. It does not validate fixed-history
ranking analyses, original atlas authenticity or final aggregate paper tables.

### 2. Statistical claims were narrowed on evidence

The historical bootstrap independently resamples replicates within each world.
That can double-count cell noise while missing shared run effects. In a bounded
synthetic known-null diagnostic, its nominal 95% interval covered the unconditional
truth in **47/160 trials (29.4%)** when runs shared effects across worlds. This is a
counterexample to a general calibration claim, not an estimate of real-study coverage.

Two labeled sensitivity estimators are implemented: conditional world-cluster
resampling and exploratory crossed-run resampling. Neither is presented as a
certified solution with only two model runs. Existing empirical point estimates
and intervals were preserved, not replaced with invented results.

See [STATISTICAL_AUDIT.md](STATISTICAL_AUDIT.md) and the complete saved configuration
and output in `statistical_diagnostic.json`. The test formerly accepting >=80%
coverage is now explicitly described as a regression alarm, not 95% calibration.

### 3. Manuscript inconsistencies corrected

The source and new audit PDF now distinguish:

- All-data fitted atlas scenarios versus independently held-out patient evidence.
- Two-model followup Stage D versus the unaccepted nine-model headline panel.
- Null-policy return versus fallback loss conditional on another model's failures.
- Privileged BabyAI map access versus ordinary-agent information.
- A fixed-state attribution identity versus causal ability or stable closed-loop ranking.
- Historically completed re-measurements versus the obsolete statement that none ran.
- Observed floor agreement versus population determinism; conditional versus general
  run-level uncertainty; historical plots versus newly accepted regenerated assets.

Removed the contradictory contribution claiming improved ranking recovery, and
added the missing fixed-distribution/positive-mass assumptions to the
non-monotonicity statement. The public-harness discussion is qualified where exact
per-step loss is unavailable. Historical quotes with ellipses are not called
byte-exact raw transcripts. Literature/citation provenance has NOT been freshly
re-audited in its entirety.

The first page marks the manuscript as an internal audit draft. It is not a final
submission. See [PDF_QA.md](PDF_QA.md); PDF output is `paper/main.pdf` here, NOT the
historical `paper2/main.pdf`.

### 4. Portability and preservation repaired

Audit dependencies are locked in an optional extra. The portable atlas and
contrast CLIs no longer execute hard-coded cluster paths at import time. The
delivery allowlist includes later audit/study code and manuscript sources; it
still excludes input payloads, environments and caches, and scans for secrets.

The Mac rejected Linux-style address-space caps. Guards now use monitored RSS on
Mac, preserve caller hard limits on supported platforms, and release locks when
launch fails. Resource monitoring failures stop the work instead of reporting zero
memory. Process sampling remains cooperative and is not a kernel-enforced sandbox.

One historical test appended local fixture resource entries to an old tracked
ledger. Those new entries were preserved separately in
`HISTORICAL_LEDGER_TEST_APPENDS.json`, the historical file restored byte-for-byte,
and the replay entry point fixed to write its ledger under the new chosen output
directory. No prior scientific result was discarded.

## What remains unproved / blocked

1. **Original raw evidence is missing locally and from the configured HF snapshots.**
   Read-only official metadata inspection found the old 633-file input and 309-file
   run repositories at the September 12 revisions, not the recovered atlas or later
   nine-model journals. `HF_AVAILABILITY.json` records scope and revisions. This is
   not proof that the files do not exist on the producing machine.
2. **Real main-study replay has not run here.** Synthetic acceptance cannot certify
   nine real models. The producer must provide the exact artifacts listed in the
   handoff, then run offline validators and reconcile aggregate tables/rankings.
3. **Real public-panel re-analysis and manuscript regeneration remain open.**
   Without raw JSON/tapes and a design-derived expected-world manifest, the strict
   generators must stop. Existing generated-asset tests are skipped, not passed.
4. **General run-level significance is unresolved.** Choosing a conditional
   estimand or planning additional independent replication is a scientific decision,
   not something silently approved by these edits.
5. **Live-stack nondeterminism remains unidentified.** Missing original raw request,
   response and batching records cannot be reconstructed retrospectively. A richer
   logging experiment would require verified-free resources and separate authority.
6. No prospective clinical validation, causal dose recommendation, universal
   representation failure, frontier-model result or superiority of the valid-only
   score has been established. There has been no remote acceptance or publication.

## Recommendation

Continue the evidence-recovery and offline acceptance phase; pause additional GPU
evaluation and any claim that the paper is ready to submit. The harness-measurement
question remains worth studying, but current evidence must be authenticated and
uncertainty scoped correctly before expanding it.

The next useful action is for the producing agent to deliver the existing atlas,
frozen selections, raw journals/trajectories, complete public panels and original
provenance. Much of the remaining acceptance can then run on CPU, without new
generation. Only after those checks should the owner decide whether the empirical
claim needs additional verified-free replication.

## Traceability and failures

- Pre-work plan: `PLAN.md`; scientific extension: `STATISTICAL_AUDIT.md`.
- Test/build/install failures and successful reruns are retained under `checks/`.
  They include a sandbox-denied process inspection, initial synthetic-fixture
  schema mistakes, missing audit dependency, Mac resource-cap/lock failures and
  the unavailable optional LaTeX appendix package. All were corrected locally;
  no failed attempt was relabeled as a success.
- Resources: `checks/resources.jsonl`; platform/packages/source state and frozen
  reference checks: `provenance.json`; changed-file SHA-256 inventory:
  `FILE_MANIFEST.json`. The latter is local integrity evidence, not an original-data anchor.
- No frozen reference contents, original adaptive project files, remote permissions,
  credential files or remote repositories were modified by this pass.
