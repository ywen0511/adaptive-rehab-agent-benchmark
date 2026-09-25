# Receiving-side GitHub evidence review

## Authorization and immutable inputs

Owner request: continue solving locally actionable remaining issues; HF upload is
cancelled. Free local CPU/read-only GitHub retrieval and scoped local edits only.
No Git commit/push, HF operation, inference, training, GPU job, paid service or
change to historical evidence, frozen inputs, simulator, locks or policy gates.

- Code base: `12acbf23d74ee2f7ec19fc9b7bd4618cab0a0677`.
- Evidence snapshot: `287ed0dd8aaf714f1003ebc04291381ef93758ce`
  (`zt_09241843`); preserve its 125 files unchanged in a separate checkout.
- Original result anchor: `721444030cf87bc4b78eb8a7877aea5e7b6a558f`.
- Original bundle manifest SHA-256:
  `aa41e84c8c9596f7bf0f805af36f4663a2eb05581cd603b860ee89669e8607f6`.
- Original paper PDF SHA-256:
  `180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038`.

## Planned checks (written before substantive artifact review)

1. Verify every transfer-listed byte, exact payload membership and original bundle
   validation against the pre-transfer digest; identify missing dependencies.
2. Read actual role receipts and distinguish reported producer acceptance from
   independent local replay. Reconcile receipt counts, exclusions and paper claims.
3. Inspect the delivered PDF using PDF text and page rendering, including every
   page's layout and full-size figures/tables needing closer attention. Do not
   substitute producer contact sheets for local rendering without disclosure.
4. Reconcile paper macros/tables/figures against delivered receipt values wherever
   possible. Do not infer missing raw measurements from hashes or plotted values.
5. Fix locally demonstrable documentation/manuscript defects in NEW supplements
   or a separately versioned candidate, preserving all original files. Do not
   rerun missing-input study routes or change scientific endpoints to pass gates.
6. Run applicable existing byte validators and bounded software checks. Retain
   actual failures/skips and verify original input snapshot cleanliness afterwards.
7. Deliver a GitHub-only receiving guide, explicit code/evidence commit pairing,
   claim/evidence and missing-input map, local report and exact residual requests.

## Resource and output plan

Machine: macOS arm64, 32 GiB physical RAM; about 571 GiB disk free at start.
One supervised compute command at a time, numerical libraries one thread,
<=600 s per check, <=2 GiB sampled process-tree RSS, <=1,200 s cumulative supervised
CPU-check wall time for this phase. Stop a branch on resource violation; no splitting
to evade bounds. Read-only network download, human/code review and documentation are
not numerical experiments. No model experiment is planned.

Working reports: `reports/github_evidence_review_20260924/`.
Private derived outputs: `outputs/github_evidence_review_20260924/`.
Evidence source is the separate sibling checkout `evidence_snapshot_zt09241843`;
commands in the final guide must accept an explicit path, not require this layout.
The new code/document branch is `fix/github_evidence_review_20260924` (local only).

## Interpretation rules

Matching bytes closes transfer-integrity gaps, not raw-to-result scientific
validation. A genuine receipt is evidence of a producer check, not a check executed
here. Existing raw inputs are absent from this 25.8 MB delivery; missing-input replay
cannot be marked passed. Earlier reports and HF-directed manifests remain historical
records; new GitHub receipts supersede routing only, never rewrite provenance.

Unexpected findings and added checks will be recorded below as exploratory additions,
not retrospectively called preplanned. A useful completion can include residual
external blockers; those must be precise and remain explicitly unresolved.

## Exploratory additions after initial receipt review

- Cross-branch discovery: the code checkout already contains historical summary
  CSVs, although the evidence-only branch does not. Check each against the newly
  delivered receipt digest before using it. Add summary-to-figure/table checks;
  this does not replace missing raw journals, trajectories or public world panels.
- Check survey row taxonomy and the distinction between a no-model comparator and
  the actual deployed fallback, because the delivered table includes `cannot occur`
  and artifact-scoring rows alongside sequential fallback paths.
- Correct manuscript prose and captions in a new candidate only, preserving all
  original empirical cells/macros. Record intentional display-only corrections
  separately, and do not grandfather byte-level asset acceptance onto edited captions.
