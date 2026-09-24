# RERUN_CLASSIFICATION_SUPPLEMENT — correcting my own zt_0927 report

Run `receipt_zt0927_20260924T105830Z`. This is a **new supplement**. The
`zt_0927` report bundle is preserved byte-for-byte and is not edited.

## The error

`reports/artifact_acceptance/artifact_zt0926_20260924T034420Z/FINAL_REPORT.md` §4 and
`CLAIM_MAP.md` state that the fixed, closed, aggregate and atlas routes were **"re-run"** in run
`artifact_zt0926_20260924T034420Z`.

**That is wrong.** That run executed `preflight`, `paper-check` three times, the evidence-bundle
build attempts and the test suites. It did **not** execute the fixed, closed, aggregate or atlas
routes. It consumed receipts produced earlier.

## Correct classification

| Route | Actually executed in | Receipt | Correct label for zt_0927 |
| --- | --- | --- | --- |
| `fixed` | run `finalize_zt0925_20260924T010256Z` | `arb_finalize_zt0925/outputs/replay312_fixed_01/acceptance.json` | **carried forward** |
| `closed` | same | `…/replay312_closed_01/acceptance.json` | **carried forward** |
| `aggregate` | same | `…/replay312_aggregate_01/aggregate/acceptance.json` | **carried forward** |
| `atlas` (`verify_atlas`) | run `receiving_acceptance_20260923T195439Z` | `…/atlas_312.json` | **carried forward** |
| `paper-check` | run `artifact_zt0926…` | `new_paper_01`, `new_paper_v3`, reject control | genuinely executed there |
| `preflight` | run `artifact_zt0926…` | `preflight_01/entry_receipt.json` | genuinely executed there |

## How the error arose, stated plainly

The three receipts were copied into that run's evidence bundle from the preceding worktree. In
drafting the report I described the bundle's contents as though this run had produced them. The
receipts themselves were always the correct, genuine ones — their timestamps and resource rows
belong to the earlier run and were never altered — so no evidence was fabricated. What was wrong
was my **classification word**, and the reviewer was right to demand the distinction.

## In this run

| Route | Status here |
| --- | --- |
| `preflight` | executed |
| `figure-layout` | executed |
| `paper-check` on `paper_v4` | executed |
| evidence bundle build and validate | executed |
| historical suite | executed |
| `fixed`, `closed`, `aggregate`, `atlas` | **carried forward, not re-run** |

No expensive replay was repeated merely to make the word "rerun" true. The carried-forward
receipts retain their original commands, run identity, timestamps, input and environment hashes
and resource rows, and the aggregate receipt is carried **untouched** at its full
9,785,830 bytes with every per-input hash intact.

## Source inspection, not just a digest

The prompt notes that a reported digest is not source inspection. The retained finalizer is
therefore carried **in the evidence bundle itself** as `receipts/old_finalize_zt0925.py`
(role `other_evidence`, inert, never executed), so a reader can read the lines that produced the
two manifest mismatches rather than take my word for the trace.
