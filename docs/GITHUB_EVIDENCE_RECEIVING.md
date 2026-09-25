# GitHub-only receiving and manuscript review

## Current authority and state

The owner cancelled HF upload. Do not execute
`PROMPT_PRIVATE_HF_DELIVERY_20260924.md`; it is historical. Do not change HF
credentials, quotas, repositories or `configs/remotes.json`. No HF transfer is
necessary to inspect the already delivered minimal evidence. Historical HF pins
remain source records, not authority to access or upload anything in this phase.

Current work is free local review only, with no model/GPU calls, fees, Git
commit/push, public release, remote permission changes or bypass of a safety block.
If a later file transfer is needed, obtain authorization for its exact destination
and payload; a safety refusal is not permission to switch channels invisibly.

Two distinct checkouts are required:

| Purpose | Branch / immutable Git commit |
| --- | --- |
| Existing runnable code and historical summary CSVs | `plan/private_hf_delivery_20260924` / `12acbf23d74ee2f7ec19fc9b7bd4618cab0a0677` |
| Original result report anchor | `zt_09240859` / `721444030cf87bc4b78eb8a7877aea5e7b6a558f` |
| Delivered evidence snapshot | `zt_09241843` / `287ed0dd8aaf714f1003ebc04291381ef93758ce` |
| This local review supplement | `fix/github_evidence_review_20260924`, not yet published; do not invent a remote revision |

Repository: `https://github.com/ywen0511/adaptive-rehab-agent-benchmark` (private).
The evidence branch has 125 tracked files: 121 payload files (25,758,964 bytes)
and four top-level control/check files. It has no package, README or dependency
lock. Do not merge its root over a code checkout. Private GitHub access is required;
HF write access is not.

## Obtaining the existing snapshots

Use your own approved GitHub login; never put credentials in chat, source or logs.
From a NEW empty receiving directory, these commands retrieve existing commits
without publishing anything. They do not retrieve this currently unpublished
review supplement; that will require an owner-approved publication or local copy.

```sh
git clone --no-checkout https://github.com/ywen0511/adaptive-rehab-agent-benchmark.git code
git -C code fetch --no-tags origin plan/private_hf_delivery_20260924 zt_09241843
git -C code checkout --detach 12acbf23d74ee2f7ec19fc9b7bd4618cab0a0677
git -C code worktree add --detach ../evidence 287ed0dd8aaf714f1003ebc04291381ef93758ce
```

Confirm the exact HEADs. Stop if private access or a pinned commit is unavailable;
do not substitute `main` or another snapshot. This guide does not authorize a
fresh clone/transfer on an environment that forbids it. A local owner-provided
hash-verified copy is another valid input, but do not mislabel it a remote download.

## Isolated installation and byte validation

Keep the root lock unchanged. Follow `docs/REPLAY_HANDOFF_ZT0925.md` for the exact
CPython 3.12.14 replay profile. In this local review, an isolated `.venv-review`
was populated from an existing free local uv cache with `--offline --locked`,
all groups plus the `audit` and `hub` extras. No HF client was invoked.
Other machines may need a free dependency download into their own isolated setup.
Do not change the system or an existing Conda environment.

From a verified code checkout, set paths to the actual evidence checkout and a
NEW output directory outside it. These are local path variables, never tokens.

```sh
EVIDENCE_ROOT="$(cd ../evidence && pwd)"
REVIEW_OUT="$PWD/outputs/github_evidence_receiving_01"
.venv-replay312/bin/python -m evidence_audit.local_check \
  --out "$REVIEW_OUT/checks" --label bundle --timeout 180 -- \
  .venv-replay312/bin/python -m evidence_audit.evidence_bundle validate \
  --root "$EVIDENCE_ROOT/payload/bundle_root" \
  --manifest "$EVIDENCE_ROOT/payload/genuine_manifest_01.json" \
  --expected-manifest-sha256 aa41e84c8c9596f7bf0f805af36f4663a2eb05581cd603b860ee89669e8607f6 \
  --out "$REVIEW_OUT/bundle_validation.json"
```

The fixed digest comes from the earlier Git report, not from rehashing a changed
manifest. Preserve the original internal paths. The standalone transfer manifest
has SHA-256 `0f7fbec9eb7dd218848ff0bf432087f9a1585ff33f91790ab1d614a627968ead`;
its entries' `payload_path` values are relative to `payload/`, not the Git root.
The paper_v4 PDF digest is
`180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038`.

Once this review supplement is actually available, its report-local
`audit_received.py` checks all 121 transfer paths, 56 core files, paired-asset
receipt bindings and figure/table coordinates. `audit_summaries.py` additionally
checks the 11 code-branch summary digests and actual CSV-to-figure coordinates.
Run from the review checkout with its environment active and `PYTHONPATH=.:src`:

```sh
python reports/github_evidence_review_20260924/audit_received.py \
  --evidence "$EVIDENCE_ROOT" --out "$REVIEW_OUT/receiving.json"
python reports/github_evidence_review_20260924/audit_summaries.py \
  --code . --evidence "$EVIDENCE_ROOT" --out "$REVIEW_OUT/summaries.json"
```

Use the same local supervisor for these commands, <=600 s/check, <=2 GiB sampled
process-tree RSS, one numerical thread and <=1,200 s cumulative supervised check
wall time for this review phase. Do not split jobs to evade limits. Failures are
records, not instructions to rewrite source hashes or loosen comparisons.

## Paper candidate, not a new experiment

Original paper: `evidence/payload/bundle_root/paper_v4/`.
Local corrected candidate: `outputs/github_evidence_review_20260924/paper_v5_candidate/`.
All generated numerical macro files, figure bytes, bibliography and numerical table
rows are unchanged. Prose, captions, theory scope and one display statistic are
corrected; 480.8x is derived from unrounded existing values, not new model output.
The candidate enlarges the existing public figure using a rotated page.

`reports/github_evidence_review_20260924/MANUSCRIPT_CHANGES.patch` records the exact
source changes. Apply only to a NEW copy of paper_v4, after
`patch --dry-run --batch -p1 -i /absolute/path/MANUSCRIPT_CHANGES.patch`
from that copy; never to the original. The dry-run was tested locally. Original generated captions are stale in
some source generators. Do not blindly run historical all-assets finalizers over
the candidate: that would restore corrected mistakes. Future source-generator
maintenance must preserve numerical estimators and be tested with authentic inputs.

The original five-asset receipt binds paper_v4. Two of those tables have corrected
captions in the candidate, so its old byte-level acceptance must NOT be reused as
a claim that paper_v5 passes the full raw-panel `paper-check`. Numerical-row
preservation is separately tested. No missing empirical input is synthesized.

Compile with installed TeX, `-no-shell-escape`, no auto-installation, and saved logs.
Render every final page, inspect it, and retain the final PDF hash. Poppler 26.04.0
crashed on `pdftotext -bbox` here; the failed log is preserved. Standard text extraction
and raster rendering are separate checks; unavailable bounding-box analysis must
not be described as passing. See the local visual-review record for actual coverage.

## What remains missing and what to do next

Read `reports/github_evidence_review_20260924/REMAINING_INPUTS.md` before requesting
more files. The 11 legacy summaries are already available and hash-matched; do not
ask for them again. Missing raw journals, trajectories, atlas anchor materials,
public panels and full asset-generation lineage are different dependencies.

No new GPU/model run is recommended now. First finish available raw-evidence checks
and repair source pinning for the catalog. Historical runtime provenance and missing
request/batch records may be unrecoverable; say so instead of manufacturing them.
Population-of-runs interval calibration is a scientific limitation, not a packaging
bug. A new study, changed estimand, external data transfer or paid work needs the
owner's decision. Private access never implies public-release permission.

All new results from this review are local. Future owner-approved publication can
put reviewed code/docs/patches and suitably reviewed small evidence in the existing
private GitHub repository. No HF upload is requested. The excluded ~2.1 GB raw study
must not be swept into Git or split to evade a service/policy limit; choose a scoped,
authorized delivery separately. Never upload environments, caches or credentials.
