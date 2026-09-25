# Receiving review completed locally — 24 September 2026

## Decision

Continue with evidence recovery and free replay, not new GPU/model evaluation.
The delivered minimal bundle is intact and supports useful summary-level review.
It does not complete independent raw-to-paper acceptance. A corrected English
manuscript candidate is ready for the owner's review, not journal submission.

This phase used no paid service, external model inference, GPU, HF operation,
Git commit/push or public release. Historical experiment cost cannot be determined
from the retained logs. This report does not certify those old runs were free.

## What is actually verified

- Evidence commit `287ed0dd8aaf714f1003ebc04291381ef93758ce` on
  `zt_09241843`: 121 payload files, 25,758,964 bytes; all transfer hashes and
  exact payload membership match. The existing core validator passes 56 files
  against the separately anchored original manifest.
- All 125 tracked files in the evidence checkout remain unchanged. The original
  adaptive project, frozen input/reference files, manifests and paper_v4 were not
  edited. Existing code and historical results were retained.
- Eleven historical summary files in code commit
  `12acbf23d74ee2f7ec19fc9b7bd4618cab0a0677` match the delivered acceptance
  receipt hashes. These files are absent from the evidence-only branch but already
  available in the code branch; requesting them again is unnecessary.
- All 36 default-policy figure coordinates reconcile to the actual hash-bound CSV;
  the nine table rows reconcile to the delivered coordinates/display conventions.
  Receipt-to-asset/source bindings also match for their explicitly declared scope.
- Corrected saved rank-result arithmetic reconciles: 284/2,592 observed flips,
  102/2,592 uncertainty-qualified flips; 2/16 agreement differences exclude zero
  and 6/16 point in the opposite direction. This is not a fresh bootstrap run.

See RECEIVING_CHECK.json, GENUINE_VALIDATION.json and SUMMARY_CHECK.json for exact
paths, digests, counts and limitations. Hash agreement proves byte binding, not
authenticity of a generating process or validity of a scientific inference.

## Corrections made

The new candidate corrects fixed-panel call counts (6,912 + 2,730 = 9,642), the
rounded-denominator 482x claim (480.8x from unrounded data), closed-loop versus
fixed-output wording, all-state versus failure-conditioned floor, parser examples,
joint list/enum intervention, rank-statistic scope, privileged comparators and
public-interval qualifications. The theory now states its information requirements,
repair and empty-group cases explicitly.

The twenty-row catalog does not establish that all twenty harnesses were pinned
and source-audited: 13 commit fields are empty, seven abbreviated; not all rows
describe a sequential substituted action. Overstated survey and public-release
claims were removed. The rank-stability 0.23 versus 0.19 claim is restricted to its
actual direct-agent/JSON slice; the exploratory all-cell means go the other way.
No unconditional ranking improvement is claimed.

Fourteen TeX source files changed. All original generated macro files, figures,
bibliography and numerical table rows are unchanged. One separately named display
macro derives 480.8 from existing unrounded values. No new model/data result was
created. CLAIM_REVIEW.md maps each substantive correction and residual limitation.

## Local deliverables and reproducibility

Working branch: `fix/github_evidence_review_20260924` — local, uncommitted, unpushed.
Working directory, relative to the original project:
`.handoff_checks/github_evidence_review_20260924/`.

- `outputs/github_evidence_review_20260924/paper_v5_candidate/main.pdf`: separate
  41-page English review candidate, SHA-256
  `a738bcc37f968f66836be5c473e32888629e56d873008eb11e979fbe88321838`.
- This report directory: audit helpers, immutable input/summary receipts,
  MANUSCRIPT_CHANGES.patch, CANDIDATE_SOURCES.json, CANDIDATE_INVENTORY.json,
  visual review, check logs and process-resource ledger.
- `docs/GITHUB_EVIDENCE_RECEIVING.md`: code/evidence branch pairing, free isolated
  setup, receiving commands, failure boundaries, no-HF route and candidate scope.
  README and AGENTS route to this guide while preserving historical instructions.
- REMAINING_INPUTS.md: exact next evidence requests and unresolved decisions.

The patch dry-run succeeds on a new source copy, which remains unchanged.
The candidate source/PDF have their own hashes; the old five-asset receipt belongs
to paper_v4 and is not reused as candidate acceptance. Historical source generators
still need editorial-maintenance work before automatic regeneration can preserve
these corrections; the explicit patch is the current reproducible editorial layer.

## Tests and failures, without changing denominators

The exact locked isolated CPython 3.12.14 environment was installed from a local
cache. No global/Conda environment was modified.

| Check | Actual result and scope |
| --- | --- |
| Existing code suite | 568 passed, 53 skipped, no failures; 44.47 s pytest time. Skips include absent restricted/raw inputs, BALROG and wrapper-specific integration fixtures. |
| Candidate review regression | 9 passed; source preservation, denominators, ratio and scope guardrails. Not empirical model validation. |
| Bundle/receiving/summary checks | Pass for the scopes above. |
| Manuscript static inventory | Pass: reachable assets exist, no duplicate reachable macros. |
| Installed TeX compilation | Pass; 41 pages. Shell escape/automatic installs disabled. |
| PDF bounding-box route | FAILED in Poppler; original failed log preserved. |
| Alternative PDF rendering | All 41 pages rendered; all seven contact sheets and five individual pages visually reviewed. Automated bbox checks not claimed. |
| Source patch dry-run | Pass on a new original-source copy. |

The producer previously reported 600 passed, 19 skipped and two historical paper2
asset failures. This receiving environment has a different available-input scope;
568/53 does NOT demonstrate repair of those two failures. Their historical record
is preserved. The 19 producer skips include nine pilot-wrapper cases, four missing
input cases, four night-evidence cases, one historical-code case and one BALROG case.

An initial report-helper format check requested reformatting; formatting was then
applied without semantic edits. Final helper lint/format checks and regression logs
are retained separately. Final provenance records the exact current source hashes.

Supervised checks consumed about one minute, not hours of model computation;
peak sampled process-tree RSS was about 0.52 GiB. Exact totals are in
FINAL_PROVENANCE.json/resources.jsonl. Limits were one compute process, one numerical
thread, 600 s/check, 2 GiB sampled RSS and 1,200 s cumulative check wall time. No
limit was raised or evaded. Polling-based RSS is not a hard kernel memory cap.

## What remains open

1. Original public-panel manifest, full generator lineage and generator receipt;
   exact expected hashes are listed in REMAINING_INPUTS.md.
2. Original journals/trajectories, authorized atlas anchors and full public panels
   for independent raw-to-summary/figure replay. Existing summaries are insufficient.
3. Historical runtime/request/batch provenance and historical cost; some information
   may be unrecoverable and must stay a limitation.
4. Complete source pinning/claim verification of the catalog, fuller literature
   review, generator maintenance and a declared public-study uncertainty target.

These are not all tasks that can be closed from this checkout. Many raw-data checks
can be performed free on the producing computer using existing artifacts, without
new model inference. New studies, changed estimands or data transfers need the
owner's decision. No upload is performed or implied by this report.

The PDF skill guided separate-candidate creation and visual QA; the read-only
spreadsheet skill guided preservation of raw CSVs, receipt-bound arithmetic and
explicit rounding/denominator distinctions. No spreadsheet workbook was authored.
