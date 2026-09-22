# ACCEPTANCE_MATRIX

Run `validation_20260921T232827Z`, executing commit `3e1bd1a` of branch `zt_0921`.
Status vocabulary: **verified** = implemented and demonstrated by executed evidence ·
**implemented-unverified** = code exists, no discriminating evidence · **blocked** = cannot proceed
without something we do not hold · **withdrawn** = claim retracted · **not-identifiable** = the
preserved evidence cannot settle it.

Every row names the executed evidence, not a document title.

## Gate Z — zero-charge authority

| # | Requirement | Implementation | Evidence | Status |
| --- | --- | --- | --- | --- |
| Z1 | Absence of chargeback fields must stop being sufficient | `evidence_audit/gpu_release.py` `NoChargeAuthority` | `test_gpu_release.py::test_absence_of_chargeback_fields_alone_does_not_authorise` | verified |
| Z2 | Accept only applicable policy / administrative statement / human confirmation | `ACCEPTED_AUTHORITY_KINDS` | `test_each_accepted_authority_kind_is_honoured` (3 kinds) | verified |
| Z3 | Name and refuse each insufficient substitute | `REJECTED_AUTHORITY_KINDS` | `test_each_insufficient_authority_kind_is_named_and_refused` (5 kinds) | verified |
| Z4 | Applicability to account / queue / host | `NoChargeAuthority.check` | 3 inapplicability tests | verified |
| Z5 | Staleness and future-dating | `MAX_EVIDENCE_AGE_DAYS` | 2 tests | verified |
| Z6 | Fail on missing / unreadable policy | `check_release` | 3 tests | verified |
| Z7 | Parse the endpoint host, not a string prefix | `_local_endpoint` | 6 route tests incl. `127.0.0.1.evil.example` | verified |
| Z8 | Pinned, locally present model revision | `_check_revision` | 6 tests | verified |
| Z9 | Bind release to job manifest, verify at execution | `verify_at_execution` | 4 drift tests | verified |
| Z10 | Actual release decision for this run | `evidence_audit/request_release.py` | `GATE_Z_RELEASES.json`: 0 granted, 4 denied | **blocked** |

## Gate R — fallback RNG bound to the episode

| # | Requirement | Implementation | Evidence | Status |
| --- | --- | --- | --- | --- |
| R1 | Identity bound before any fallback call | `_stamp_identity` in patched `make_env` | `test_fallback_rng.py::test_identity_is_bound_and_correct_at_the_first_substituted_action` | verified |
| R2 | Identity equals the seed the environment used | same source object | `test_identity_matches_the_seed_the_environment_actually_used` | verified |
| R3 | Same identity reproduces the stream | `_rng` v2 key | `test_identical_identity_reproduces_the_stream` | verified |
| R4 | Distinct identities → distinct streams | same | `test_distinct_identities_derive_distinct_streams` | verified |
| R5 | Worker order / resume irrelevant | stable SHA-256 derivation | `test_worker_order_and_resume_do_not_change_streams` | verified |
| R6 | Missing identity fails in seeded path | `MissingEpisodeIdentity` | `test_missing_identity_fails_in_the_seeded_path` | verified |
| R7 | Legacy replay retained, never default | `HA_FALLBACK_RNG_VERSION=v1` | `test_injected_legacy_behaviour_makes_the_distinctness_test_fail` | verified |
| R8 | Streams versioned, runs tagged | `__rng{v}` in result dirs | `balrog_floor_job.sh`, `balrog_job.sh` | verified |
| R9 | Candidate text in key justified | documented rationale | `GATE_R_REPORT.md` | verified |
| R10 | Re-measure affected CPU floors | floor re-runs | BabyAI random-valid 0.075 → 0.100; Crafter 0.119 → 0.101 | verified |
| R11 | Re-measure affected model conditions | — | needs GPU | **blocked (Gate Z)** |

## Gate D — the zero-substitution discrepancy

| # | Requirement | Implementation | Evidence | Status |
| --- | --- | --- | --- | --- |
| D1 | Join by verified identity, trace first divergence | `evidence_audit/gate_d_divergence.py` | `GATE_D_qwen_babyai.json`, `_llama_babyai`, `_qwen_crafter` | verified |
| D2 | Determine whether differences precede any intervention | first-divergence histogram | 3/46 BabyAI and 5/32 Crafter diverge at **step 0** with 0 substitutions | verified |
| D3 | Separate claims (1) tape replay, (2) null policy, (3) live system | manuscript + reports | `GATE_D_REPORT.md`; limitations rewritten | verified |
| D4 | Correct "the seeded pipeline is deterministic" | manuscript | reproducibility paragraph rewritten | verified |
| D5 | Propagate run-to-run variation into intervals | `paired_ci` replicate resampling | BabyAI −0.269 [−0.319, −0.219] (Qwen, 3 replicates) | verified |
| D6 | Identify the cause of serving nondeterminism | — | raw requests/responses were never saved | **not-identifiable** |
| D7 | Prospective same-condition replicate with serving order | — | needs GPU | **blocked (Gate Z)** |

## Gate E — replay and pairing

| # | Requirement | Implementation | Evidence | Status |
| --- | --- | --- | --- | --- |
| E1 | Actual Crafter action-tape replay | `evidence_audit/crafter_replay.py` | `CRAFTER_REPLAY.json`, 6 seeds × 5 checks | verified |
| E2 | Crafter reset / termination / deterministic fallback replay | same | reset PASS 6/6; invariance and replay FAIL — environment, not harness | verified (with negative findings) |
| E3 | BabyAI positive tamper control | `tampering_probe` | `E_positive_tamper_control` PASS 40/40 | verified |
| E4 | Do not revive the withdrawn bug to make a control pass | — | `D_negative_control` left failing 0/40 | verified |
| E5 | Validate pairing on final panels, full-state fingerprints | `state_fingerprint`, `verify_seeding` | BabyAI verified; **Crafter pairing FAILED** | verified |
| E6 | Condition keys carry every factor | `paired_analysis.parse_condition` | 12-tuple key incl. replicate, RNG version, expert variant | verified |
| E7 | Expected-episode manifests; reject duplicates/corrupt/missing | `load_condition` | non-zero exit on rejection | verified |
| E8 | Report unmatched for model-floor contrasts | `unmatched_model_side` / `_floor_side` | `PAIRED_RESULTS_v2.json` | verified |
| E9 | Task-stratified resampling for the fixed five-task design | `paired_interval` | expert floor 0.613 [0.600, 0.631] | verified |
| E10 | Multiplicity and "includes zero ≠ equivalence" declared | report fields | `PAIRED_RESULTS_v2.json` | verified |

## Gate M — theory and manuscript

| # | Requirement | Implementation | Evidence | Status |
| --- | --- | --- | --- | --- |
| M1 | State V*/Q* requirement in the identification result | `sec_method.tex` `\begin{remark}` | builds at p. 7 | verified |
| M2 | Separate authorship accounting from causal attribution | same remark | — | verified |
| M3 | Remove "upper bound" / "lower bound" claims | main, intro, limitations | 4 edits | verified |
| M4 | Keep expert exception mixture explicit | limitations | 87.4% of 8,693 | verified |
| M5 | Withdraw Crafter model-vs-floor claims | abstract, intro, results, figure, table | 5 edits | **withdrawn** |
| M6 | Per-task results generated from data | per-task table | goto/open/pickup 1.000; others 0.062/0.000 | verified |
| M7 | Regenerate assets with lineage; stale values fail the build | `paper_assets.py` + `ASSET_LINEAGE.json` | undefined-macro errors caught 7 stale refs | verified |
| M8 | Rebuild PDF, page-by-page inspection | pdflatex + PyMuPDF | 37 pp, 0 errors, 0 undefined refs | verified |
| M9 | Nine-model / old-sweep panels separated from the new two-model panels | — | old panels retain their own settings and captions | implemented-unverified |
| M10 | 160 vs 512 generated tokens reconciled | — | see `ISSUE_TRACKER.md` M10 | **open** |

## Gate T — raw replay

| # | Requirement | Status |
| --- | --- | --- |
| T1 | Reparse saved repair requests/replies, reconcile expected vs actual | **not started** — see `BLOCKERS.md` |
| T2 | Closed-loop replay from verified initial inputs | **not started** |
| T3 | Independent recomputation of budgets/rewards/regret with exact-oracle tiny cases | partially covered by prior phase's `replay.py`; not re-verified here |
| T4 | Semantic tamper rejection against trusted raw journals | **not started** |

## Prior-prompt obligations re-examined

| Item | Previous status | Now |
| --- | --- | --- |
| Check C power (expert probe no-op) | "accepted, no power" | **verified** via positive tamper control |
| Publication status recorded both resolved and open | inconsistent | superseded by this run's `BLOCKERS.md` |
| "Per-episode seeding makes runs exactly reproducible" | claimed | **narrowed** to the null policy |
| "32 paired Crafter worlds" | claimed | **withdrawn** — never paired |
| Crafter model below floor | claimed, interval excluded zero | **withdrawn** |
| BabyAI models below expert floor | claimed | **survives** with stratification and replicate propagation |

---

# Addendum — after Gate Z was granted (2026-09-22)

Gate Z was satisfied by an allocation-specific confirmation from the account holder
(`NO_CHARGE_AUTHORITY.md`), which unblocked the re-measurement and the Gate D replicate. The rows
below supersede the corresponding "blocked" entries above.

## Re-measurement on the corrected harness

Design frozen in `PREREGISTRATION_v2.md` before submission. Results in `ENDPOINTS_v2.json`.

| # | Endpoint | Evidence | Status |
| --- | --- | --- | --- |
| Z10 | GPU release | 4 granted, 0 denied | **verified** |
| R11 | Model conditions re-run on RNG v2 + delivered Crafter seed | both environments complete | **verified** |
| P1 | **BabyAI, model − expert floor**, paired, task-stratified, replicate-resampled | Qwen −0.256 [−0.306, −0.206]; Llama −0.244 [−0.294, −0.194], 160 worlds, 2 replicates | **verified — claim holds** |
| P2 | **Crafter, model − random-valid floor** | Qwen3.5-9B −0.022 [−0.037, −0.008]; Llama-3.1-8B +0.073 [+0.056, +0.092]; 128 worlds, 2 replicates | **verified — withdrawn claim reinstated** |
| D7 | Prospective same-condition replicate | two runs per condition on identical worlds; dispatch index, pid, start time and duration now recorded per episode | **verified** |
| P3 | Live-pipeline reproducibility | Qwen 2/160 outcome and 39/160 action-sequence disagreements; Llama 12/160 and 126/160 | **verified** |
| P4 | Fallback actually executed | Qwen **0 substitutions in all six conditions**; Llama 23–28 per condition | **verified** |

The completeness guard matters: the first run of the endpoint script estimated Crafter from 72 and
91 of 128 worlds mid-run and called it "detected". It now refuses any condition below its
preregistered size, so a run in progress cannot be reported as a finding.

## Gate T, completed

| # | Requirement | Evidence | Status |
| --- | --- | --- | --- |
| T1 | Repair request/reply reparse, eligibility reconstruction, expected-vs-actual reconciliation | 6,912 first actions + 2,730 repairs; dispatched == eligible for all 9 models in both directions; 0 unplanned, 0 unsaved, 0 taxonomy disagreements | **verified** |
| T2a | Closed-loop action and accounting replay | 4,096 steps, 256 trajectories; raw re-parse, source labels, budget ledger, per-episode aggregates 128/128 compared, 0 mismatches | **verified** |
| T2b | Closed-loop expected-utility / regret recomputation | privileged atlas (`episodes.privileged.json`, `episode_meta.parquet`) not retained | **blocked — missing raw inputs** |
| T4 | Semantic tamper rejection against raw journals | 8 tests incl. a coordinated flag+taxonomy edit; empty comparison now fails | **verified** |

## Manuscript

| # | Item | Status |
| --- | --- | --- |
| M10 | 160 vs 512 generated tokens | **verified** — E1 = 160 (largest observed output is exactly 160, the only `finish_reason=length` sits there), E2 = 512; stated per experiment as a differing factor |
| M11 | Headline macros regenerated from the corrected harness with prospective replicates | **verified** — 39 pp, 0 errors, 0 undefined refs, 144 tests |

## Added after the re-measurement

| # | Requirement | Evidence | Status |
| --- | --- | --- | --- |
| X1 | Two independent analyses of the same contrast must agree | `test_cross_check.py`, 10 tests pinning point estimates, interval bounds and denominators | **verified** — caught a Crafter floor/model size mismatch (32 vs 128) that neither script could detect alone |
| X2 | Reusable verification runs outside the working directory | `PORTABILITY.md`; release gate, both Gate T replays and the BabyAI env replay run from `/tmp` | **verified (same-machine only)** |
| X3 | Corrected workflow discoverable; old scorer cannot silently regenerate superseded conclusions | `README.md` §0 lists withdrawn claims and superseded generators | **verified** |
| X4 | Stale status documents superseded without editing history | `STATUS_CURRENT.md` with a row per superseded statement | **verified** |
