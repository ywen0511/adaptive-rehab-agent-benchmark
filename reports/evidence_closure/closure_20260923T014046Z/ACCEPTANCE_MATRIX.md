# ACCEPTANCE_MATRIX — closure_20260923T014046Z

Executing commit `ec9a26b`. Status: `verified` · `implemented_unverified` · `blocked` ·
`not_identifiable_from_preserved_evidence` · `withdrawn_claim`.

## Gate A — obligation inventory

| # | Obligation | Origin | Evidence | Status |
| --- | --- | --- | --- | --- |
| A1 | Map every requirement of all three prompts | §2 | this matrix + `ISSUE_TRACKER.md` | verified |
| A2 | Distinguish the six non-interchangeable evidence bodies | §2 | `CLAIM_DISPOSITION.md` "Not interchangeable" | verified |
| A3 | Freeze plans before outcomes | §2 | `STATISTICAL_SPECIFICATION.md` frozen pre-replicate | verified |
| A4 | Verify prior completion by evidence, not labels | §1 | `DEFECTS_CONFIRMED.md` — prior Gate T PASS withdrawn | verified |

## Gate B — inputs and coverage

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| B1 | Recover the closed-loop atlas or prove absence | found in `rehab-fullstudy/`; `CLOSED_LOOP_INPUT_RECOVERY.md` | verified |
| B2 | Verify hashes, schema, provenance, keys, selection, lineage | `ATLAS_VERIFY.json`: self-hashes match; 32/32 keys, cluster, task code; split **reconstructed** 32/32 | verified |
| B3 | Distinguish byte-identical recovery from semantic reconstruction | byte-identical; stated as such | verified |
| B4 | Enumerate retained panels and map each to raw source | `CLAIM_DISPOSITION.md` | verified |

## Gate C — closed-loop correctness

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| C1 | Identities/horizon from a trusted manifest, not filenames | horizon from `len(e.gaps)`; ids from the request plan | verified |
| C2 | Reject absent/empty/duplicate/gap/extra/partial | 12 CLI tamper tests, all non-zero exit | verified |
| C3 | Re-parse raw replies; do not trust a saved validity label | taxonomy re-derived per step | verified |
| C4 | Derive exact executed action and source | 4,096 actions and source labels re-derived | verified |
| C5 | Reconstruct state and transitions; recompute all metrics | 4,096 state hashes; 256 metric rows to 1e-9 | verified |
| C6 | Check V*/Q* independently on hand-computable cases | DP vs exhaustive enumeration, 1e-12, 3 episodes | verified |
| C7 | Exact complete joins, not "at least one row" | only-ours/only-theirs both empty | verified |
| C8 | Fail closed at CLI and asset boundary | non-zero exit; empty input fails | verified |
| C9 | Coverage reported by study/model/condition | two-model stage_d only; stated | verified |
| C10 | Fallback failure paths in this panel | fallback never fired (enum-constrained) | `implemented_unverified` — fixtures only, stated |

## Gate D — public inference

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| D1 | Loader fails closed | `PanelInvalid` on 6 classes; 10 fixtures | verified |
| D2 | Exact identity sets, not equal counts | `require_identity_match` enforced pre-analysis | verified |
| D3 | Failure denominators preserved | problems returned, not dropped | verified |
| D4 | Independent recomputation; resolve disagreement | cross-check test caught a real divergence; both paths converged on one estimator | verified |
| D5 | Interval matched to a declared estimand | `STATISTICAL_SPECIFICATION.md`; two-stage bootstrap | verified |
| D6 | Tested on exact cases and synthetic data with known structure | 9 tests incl. coverage simulation | verified |
| D7 | Floor variation identified where it bears on a claim | 5 Crafter floor realisations; BabyAI floor variance measured = 0 | verified |
| D8 | Multiplicity, primary vs exploratory, no equivalence from covering zero | stated in the specification | verified |

## Gate E — needed experiments

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| E1 | CPU checks and recovery before GPU | no GPU used this run | verified |
| E2 | Prospectively specified follow-ups | floor replication frozen before inspection | verified |
| E3 | Impact matrix; no automatic full rerun | `CLAIM_DISPOSITION.md`; nine-model panels not re-run | verified |
| E4 | Instrumentation really emits its fields | dispatch index/pid/timing verified present; **raw request and batch metadata are not captured** and this is stated | `implemented_unverified` |

## Gate F — scientific scope

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| F1 | Source accounting ≠ causal attribution ≠ ability | third qualification in the results section | verified |
| F2 | Exact oracle regret vs quantities needing unavailable V*/Q* | method remark; now computable for the closed loop | verified |
| F3 | Privileged comparator ≠ mathematical bound | bound claims removed | verified |
| F4 | No clinical/causal validation from an all-data-fitted atlas | stated; no such claim made | verified |
| F5 | Zero-substitution conditions cannot identify a fallback effect | stated in the paper and the disposition | verified |

## Gate G — manuscript

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| G1 | Whole-paper reconciliation | `MANUSCRIPT_CHANGELOG.md` | verified |
| G2 | Assets regenerated with lineage; stale values detected | `ASSET_LINEAGE.json`; stale macro fails the build | verified |
| G3 | Compiled PDF, page-by-page QA | 39 pp, 0 errors, 0 undefined refs | verified |
| G4 | Retired estimators cannot silently regenerate | both paths call one estimator; cross-check test | verified |

## Gate H — engineering

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| H1 | Documented commands from a non-project directory | `PORTABILITY.md` (previous run), paths configurable | verified (same-host) |
| H2 | Negative paths: missing/corrupt/partial inputs rejected | 22 fail-closed tests across both validators | verified |
| H3 | Different-machine / different-OS acceptance | not attempted | `implemented_unverified`, stated |

## Gate I — delivery

| # | Obligation | Evidence | Status |
| --- | --- | --- | --- |
| I1 | Complete versioned package, manifest, privacy scan | this directory + `MANIFEST.sha256` | verified |
| I2 | Verified remote receipts only where authorized | **publication pending** — no independently applicable authorization for this run | blocked |
