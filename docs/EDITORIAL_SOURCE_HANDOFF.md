# Editorial/source completion handoff

## Current state and authority

This supplements GITHUB_EVIDENCE_RECEIVING.md; input code/evidence commits remain
unchanged. Branch `fix/github_evidence_review_20260924` is local, uncommitted and
unpushed. HF remains cancelled. No GPU/model calls, paid services or publication.

Read `reports/local_completion_extension_20260924/FINAL_REPORT.md`, its
`SOURCE_AUDIT.md`, then the earlier `reports/github_evidence_review_20260924/REMAINING_INPUTS.md`.
The earlier short-pin and editorial-maintenance items are partly superseded here;
missing raw evidence and historical provenance are not resolved by source review.

## Exact editorial generation

The report-local builder reconstructs v5 or v6 directly from the original paper_v4,
using a pinned manifest and strict in-memory patch. All 42 source/asset input and
output hashes must match; no fuzzy patching, input/output symlinks or overwriting.
It verifies all inputs before writing output. This is a versioned editorial layer,
not a new empirical estimator or general-purpose future-data renderer.

Keep both review report directories together. Paths to specifications are relative
to the script, not CWD. The builder uses only Python's standard library. Continue
using the root lock and isolated replay environment; no dependencies changed.
The local environment is `.venv-review`; a receiving environment may instead use
`.venv-replay312` per the earlier guide. Do not install globally.

From the repository root, using a sibling evidence checkout:

```sh
.venv-review/bin/python reports/local_completion_extension_20260924/reviewed_build.py \
  --revision v6 build \
  --original ../evidence/payload/bundle_root/paper_v4 \
  --out outputs/local_completion_extension_20260924/my_v6_copy

.venv-review/bin/python reports/local_completion_extension_20260924/reviewed_build.py \
  --revision v6 verify \
  --paper outputs/local_completion_extension_20260924/my_v6_copy
```

Set the actual authorized input path and a NEW output name. CLI defaults to v6,
but specify the revision explicitly. `--revision v5` reconstructs the earlier
candidate. Missing/corrupt inputs stop the operation. Absolute script paths work
outside the repository. A local relocated-copy test uses isolated Python mode with
project import variables removed; this is NOT another-machine/Linux verification.

Run `verify` before and after compilation and after any generator invocation.
Restoring old captions fails source verification. Do not update trusted hashes
merely to pass. Legacy empirical generators remain unchanged for historical replay;
new data require a separately reviewed editorial specification.

With already installed TeX, inside the new paper directory:

```sh
openout_any=p openin_any=p MKTEXPK=0 MKTEXTFM=0 MKTEXFMT=0 \
  pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode main.tex
openout_any=p openin_any=p MKTEXPK=0 MKTEXTFM=0 MKTEXFMT=0 \
  pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode main.tex
```

Retain each attempt's console log separately using the local supervisor. Missing
TeX/packages stop only the PDF step; no automatic/global install. Compiler metadata
can change PDF bytes despite identical sources: bind the actual PDF hash, render
every page and review the output. Source equality is not PDF or scientific acceptance.

## Checks and resources

Use the existing local supervisor, one compute process/numerical thread, <=600 s
per check and <=2 GiB sampled RSS. Sum the earlier ledger plus this extension's
`resources.jsonl` and `checks/resources.jsonl` against the SAME 1,200-second budget.
The supervisor enforces per-check limits; cumulative use is audited separately.
Do not reset or split jobs to evade bounds. RSS sampling is not a kernel hard cap.

```sh
REVIEW_EVIDENCE_ROOT=../evidence .venv-review/bin/python -m pytest \
  reports/local_completion_extension_20260924/test_editorial_build.py \
  --basetemp outputs/local_completion_extension_20260924/new_test_tmp -q
```

Always use a NEW dedicated `--basetemp`: pytest clears an existing base directory.
Never point it at evidence, manuscripts or existing results. Tests cover exact
rebuilding, empirical-cell preservation, tampering, unexpected sources, symlinks,
path escape, wrong revision, no-overwrite, malformed patches and relocated use.
These are editorial integrity tests, not model or clinical validation.

## Source audit scope and outputs

SOURCE_AUDIT.json/MD bind 20 row-level findings to 29 retrieved source files, with
full commits, SHA-256 and inspected line ranges. Six unique repository commits
resolve seven original row abbreviations; TextWorld remains an unpinned historical
dependency. Newly inspected snapshots do not recover missing historical versions.
Published metric frequencies, universal absence claims and exhaustive novelty are
not established. No downloaded repository code was imported or executed.

The repository-wide AgentGym tree exceeded the 2 MiB response cap and was refused;
known specific paths were then fetched without increasing caps or resetting totals.
Failed attempts and 404 records remain. Source retrieval stayed under 90 requests,
32 MiB cumulative bytes and 600 seconds, with 15-second request timeouts.

- English candidate source/PDF: `outputs/local_completion_extension_20260924/paper_v6_candidate/`.
- Exact rebuilt source: `outputs/local_completion_extension_20260924/rebuilt_v6_verified/`.
- Rendered pages: `outputs/local_completion_extension_20260924/render_v6/`.
- English reports, source findings, patch, tests and receipts:
  `reports/local_completion_extension_20260924/`.

Generated directories and downloaded upstream source are ignored by Git. Future
owner-approved private GitHub publication may include reviewed helpers, docs,
patches, source metadata and appropriately reviewed manuscript artifacts; cached
source copies are not automatically approved for redistribution. Nothing was
uploaded. Root locks, policy, remotes, original CSVs and frozen inputs are unchanged.

Next: recover existing originals listed in REMAINING_INPUTS.md, then perform free
replay on the producing computer or arrange an explicitly approved scoped transfer.
Do not replace missing history with new GPU runs. Population-level uncertainty and
new studies remain scientific decisions requiring separate authorization.
