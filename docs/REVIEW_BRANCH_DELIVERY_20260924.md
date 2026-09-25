# Private review-branch delivery

The owner authorized committing and pushing the completed local review supplement
to `fix/github_evidence_review_20260924` in the existing private repository
`ywen0511/adaptive-rehab-agent-benchmark`. This is a separate branch, not a merge
into main or any producer branch. No HF transfer or new experiment is included.

## Read first

1. This file and the current top-level AGENTS.md authorization.
2. `reports/local_completion_extension_20260924/FINAL_REPORT.md`.
3. `docs/EDITORIAL_SOURCE_HANDOFF.md` for exact source reconstruction.
4. `reports/github_evidence_review_20260924/REMAINING_INPUTS.md`.
5. `reports/local_completion_extension_20260924/SOURCE_AUDIT.md`.

The prior reports and handoffs describe local, uncommitted phases. Their status
wording is historical, not a claim that this branch was never subsequently
published. Their missing-evidence warnings remain current. Their seals were NOT
rewritten to hide this later publication step; README and AGENTS routing changed
after sealing. Verify sealed report/source files against their original receipts,
not historical routing-file hashes against the later routing text.

## Manuscript included

`reports/review_branch_delivery_20260924/paper_v6_candidate.pdf` is a byte-identical
copy of the locally compiled and visually reviewed 41-page English v6 PDF:

SHA-256: `110960781c6a2688d968feaf8b688a492429a87c5b72cb506d0a06d3c2a1f043`.

It is an internal research draft, NOT a submission-ready or error-free certified
paper. Missing raw replay, original provenance and run-population uncertainty
remain unresolved. Source patches, manifests and the tested editorial builder
are included; source generation requires the original pinned evidence checkout.
Original v4/v5 papers and existing empirical results are unchanged.

## Receiving the branch and evidence

Use an authorized private GitHub account. From a new directory:

```sh
git clone --single-branch --branch fix/github_evidence_review_20260924 \
  https://github.com/ywen0511/adaptive-rehab-agent-benchmark.git code
git -C code rev-parse HEAD
git -C code fetch --no-tags origin zt_09241843
git -C code cat-file -e 287ed0dd8aaf714f1003ebc04291381ef93758ce^{commit}
git -C code worktree add --detach ../evidence 287ed0dd8aaf714f1003ebc04291381ef93758ce
```

Record the actual review-branch commit you received. The evidence commit is fixed;
stop if it is unavailable. Do not substitute another revision or merge the
artifact-only evidence root into the code checkout. Use the hash checks and
isolated installation instructions in GITHUB_EVIDENCE_RECEIVING.md, followed by
EDITORIAL_SOURCE_HANDOFF.md. Its earlier instruction to check out the old code-base
commit is historical: use THIS review branch to obtain the added helpers. The
base `12acbf23d74ee2f7ec19fc9b7bd4618cab0a0677` remains a provenance anchor.

## Publication scope and checks

Included: reviewed code/documentation, two review-report directories, source
metadata and patches, preserved failure/test logs, and the small final PDF copy.
Excluded: original raw journals/trajectories, the approximately 2.1 GB raw study,
virtual environments, generated scratch/render directories, credentials, and
downloaded third-party source copies. Metadata references to local paths are
historical provenance, not remotely downloadable assets.

Before publication, both local seals were rechecked for non-routing files with
no mismatch (179 prior entries and 317 extension entries inspected, with routing
paths excluded from equality checks). Existing 24 passing editorial checks are
recorded in the extension report; this publication does not claim another study
or repeat those results. Initial 73 new/modified text files totaled 844,593 bytes;
a common credential-pattern scan reported no matches. Such a scan is not an
absolute security guarantee. The PDF is 472,346 bytes and matches the above hash.

The staged whitespace check reports blank context lines inside the two sealed
unified-diff files and a final blank line in sealed SOURCE_AUDIT.md. These are
preserved intentionally: trimming patch syntax or rewriting a sealed report
would invalidate the trusted bytes. Other staged files pass that check. The
final staged set contains 75 files, including this delivery note and PDF copy.

The destination was verified private. The only repository workflow is manually
dispatched, gated to an owner-approved zero-cost self-hosted runner; this push
does not start hosted CI. No credentials are printed or embedded. Existing
official GitHub authentication is used without changing global configuration.

Next scientific step remains recovery and free replay of existing original
artifacts on the producing machine, not a new GPU/model evaluation. Reading this
branch is not approval to run a broader study, upload additional data, change
privacy, or incur any fee. No HF operation is needed for this delivery.
