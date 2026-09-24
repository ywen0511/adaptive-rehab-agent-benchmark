# Publish the existing private evidence package, then verify its download

## Owner authorization and scope

The owner has explicitly authorized the next step: transfer the existing genuine
receipt bundle and paper_v4 materials to the **existing private HF dataset**
`adaptive-rehab-research/adaptive-rehab-runs`, at **zero additional monetary cost**,
so another reviewer can independently inspect the actual files. Execute the ordinary
steps below without asking again whether this specific HF transfer is authorized.

This is an administrative evidence transfer, not a new experiment. This narrow
authorization supersedes older no-HF-upload/no-credential-use wording **only for
this task**, with your own already approved official authentication. It does not
authorize Git commits/pushes, public release, permission changes, billing changes,
new repositories, model calls, GPU jobs, training, Inference Providers/Endpoints,
Spaces, Jobs, paid plans, credits, or purchases. If a charge, quota overage, or free
capacity uncertainty arises, stop the affected transfer and report it. Do not infer
free capacity from historical quota observations or the absence of an error.

Keep `configs/execution_policy.json` and all live-model/runtime gates locked. Use
the separately authorized administrative publication workflow described in
`docs/PRIVATE_RELEASE.md`, not a global unlock or bypass of a failed guard. Any
small transfer helper must be scoped to the exact dataset and new run prefix,
have no delete/publicity/billing/model route, and retain a dry-run inventory.

## Exact run and evidence to read

Results branch: `zt_09240859`.
Immutable result commit: `721444030cf87bc4b78eb8a7877aea5e7b6a558f`.
Run ID: `receipt_zt0927_20260924T105830Z`.

Read AGENTS.md, `configs/remotes.json`, `docs/PRIVATE_RELEASE.md`,
`docs/ORGANIZATION_ACCESS.md`, `docs/RECEIPT_DELIVERY_ZT0927.md`, and these files
under `reports/receipt_delivery/receipt_zt0927_20260924T105830Z/`:

1. `FINAL_REPORT.md`
2. `MANIFEST.sha256`
3. `PUBLICATION_CANDIDATES.json`
4. `RERUN_CLASSIFICATION_SUPPLEMENT.md`
5. `PDF_VISUAL_REVIEW_V4.md`

Use the exact CPython 3.12.14 replay profile for existing validators. Preserve the
root lock, source artifacts, old report files, failures and manuscripts. No study
rerun or manuscript rewrite is requested by this transfer task. If your checkout
has unrelated changes, use a separate worktree instead of resetting it.

## 1. Establish the real local package and expected hashes

Locate the existing producing worktree and original `bundle_root`,
`genuine_selection.json`, `genuine_manifest_01.json`, paper_v4, complete role
receipts and figure/PDF review evidence. Do not manufacture a replacement bundle
from this GitHub checkout or use the earlier diagnostic substitution.

The pinned report states these pre-transfer reference values:

- Genuine bundle: **56 files**; aggregate receipt remains **9,785,830 bytes**.
- `genuine_manifest_01.json` SHA-256:
  `aa41e84c8c9596f7bf0f805af36f4663a2eb05581cd603b860ee89669e8607f6`.
- Final paper_v4 PDF (`main.pdf`) SHA-256:
  `180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038`.
- Accepted `closed_loop_summary.csv` SHA-256:
  `6a55227d3a5a96294452f11b650ae4a021a80fa68e7e6bd022aed76caa0eedb0`.

First verify these against the original retained files and the exact pinned report.
Use the manifest digest from that Git commit as the independently located
pre-transfer expected checksum, not a digest newly calculated from a mismatching
payload. This binds the transfer to the owner's specified result package; it does
not mean the owner inspected each file, authenticate historical runtime provenance,
or validate scientific claims. If the genuine package differs, preserve both
versions and stop that branch with exact differences; never silently rehash it
into agreement. The original manifest's internal paths must stay usable.

Run the existing bundle validator on the genuine original files and retain its
actual status/receipt. Byte integrity is not semantic acceptance; preserved failed
historical receipts are allowed evidence, not successes to disguise or remove.

## 2. Stage an explicit private transfer inventory

Create a NEW staging directory containing only:

- The genuine 56-file bundle, including its unchanged complete role receipts and
  paper_v4 source/PDF. Preserve the original relative paths under `bundle_root/`.
- The genuine selection and genuine manifest, outside `bundle_root/` if that is
  their original layout; include the saved byte-validation receipt.
- Original figure candidate/generator receipt, `FIGURE_COORDINATES.json`,
  `PDF_RENDER_REVIEW_V4.json`, and final compiler log where not already included.
- The 40 final page renders and seven contact sheets, if retained, to support
  review of the reported visual checks. Missing review artifacts remain explicit.
- The eight already published source reports/logs from the pinned results commit,
  kept as a clearly named copy, plus new transfer documentation and inventories.

Do not duplicate material already present in the 56-file bundle unnecessarily;
provide a role-to-path map. The retained finalizer `.py` and bibliography `.bbl`
are inert evidence and must not be executed. Keep source archives or the full raw
study as separately listed follow-up candidates unless separately authorized;
this task does not authorize sweeping all traces, model weights or unrelated data
into the upload. Missing raw dependencies should be listed with their existing
trusted locations/revisions where known, not described as independently replayable.

Create `TRANSFER_MANIFEST.json` with every selected payload path, size and SHA-256,
its original source path/role, the pinned Git result commit, genuine manifest
digest and explicit minimal-bundle scope. It cannot include its own hash; compute
and record that separately. Preserve original manifests unchanged. Record symlink,
credential-pattern, privacy and completeness checks. No credential, virtualenv,
cache, `.git`, broad parent directory, diagnostic substitute or unrelated patient
data may enter the payload. Perform manual privacy review; automated patterns are
not a privacy proof. Preserve any failure record rather than overwriting it.

## 3. Confirm the destination, identity and zero-cost boundary

Use your own existing official HF login or an approved fine-grained secret-manager
credential for this dataset. Never request a token in chat, print it, put it in a
shell argument or store it in source/logs. Do not read unrelated credential stores.
If access is missing, report the dataset ID and required read/write operation,
without changing organization membership or repository visibility yourself.

Verify the exact repo ID, `repo_type=dataset`, private visibility and write access.
Check current applicable free storage and transfer allowances, current usage and
the complete planned upload plus verification download size. Save non-secret
evidence of the check; do not assume the old registry's revision is the new upload.
No billing configuration changes, paid upgrades or fallback destination are allowed.

Use a previously unused prefix:
`runs/receipt_zt0927_20260924T105830Z/delivery_v1/`.
If it already exists, compare the complete inventory. Identical partial files can
be resumed; differing content must not be overwritten. Use a new unused delivery
version under the same run only after recording the collision and old/new hashes.
Never delete previous artifacts or touch the input/model repositories.

## 4. Upload and verify actual remote bytes

Use the official HF client with an explicit allowlist of staged files, scoped to
that prefix. Do not recursively upload the producer worktree or use deletion
patterns. Bind the write to the observed parent commit where supported; on concurrent
updates, re-read and reconcile rather than force-overwriting. Keep the run append-only.

Save the returned immutable HF commit SHA and exact uploaded prefix. Record stages
such as `started`, `commit_pending_or_uncertain`, `uploaded_verification_pending`
and `verified_remote`; do not label an uncertain response successful or blindly
repeat a write when it may already have committed.

Then download **all selected payload files** at that exact revision into a NEW
empty directory, with a fresh download cache or forced download. Do not point the
check at the local staging files. Recompute sizes/hashes against the pre-upload
transfer inventory, verify the original genuine manifest and PDF digests, and run
the existing bundle validator on the downloaded `bundle_root`. Keep original
manifest paths intact. Record missing/extra/mismatching remote files and failed
attempts. A complete matching remote prefix, exact revision and successful fresh
download check are required before declaring this task delivered.

This is **producer-side clean re-download verification**, not a second computer's
scientific acceptance, whole-paper approval or proof that every old test passes.
The next independent reviewer must still inspect the actual materials. No new model
or GPU run is needed for this transfer; retain the existing CPU safety limits for
validators and do not split jobs to evade them.

## 5. Return a complete receiving instruction and receipt

Save a NEW `TRANSFER_RECEIPT.json` and concise English `TRANSFER_REPORT.md`, with:

- Exact dataset ID/type, private status, final payload revision and prefix.
- Complete file count/bytes, transfer-manifest SHA-256, genuine manifest/PDF digests.
- Actual upload and download outcomes, local validation statuses, mismatches,
  resource/cost checks and unresolved scientific/provenance limitations.
- Exact download and validation commands populated with the real prefix/revision
  and expected manifest digest; no placeholders, token literals or `revision=main`.
- Locations of paper source/PDF, role receipts, figure checks and page renders,
  plus any original-data dependencies still not delivered.

Receipt/report may be added under a new `delivery_receipts/` path in this same
authorized private HF run after payload verification. If that creates a later
commit, keep the original verified payload revision and the receipt revision
separate; verify the new receipt bytes too. Avoid self-referential manifests or
rewriting a receipt after publishing its checksum.

Return these exact addresses and hashes to the owner in your final message. This
authorization does not include a Git push: keep any GitHub-facing summary local
and report its path for separate publication approval. It is sufficient to return
the verified HF revision/prefix directly; do not block delivery merely to publish
another Git report. Do not alter the historical remotes registry for this run.

If adding a new summary, count skipped **tests**, not reason categories: the saved
log has 9 pilot-wrapper-related skips, 4 unhydrated-input/reference skips, 4 missing
night-evidence skips, 1 historical-code skip and 1 BALROG-import skip (19 total).
Do not edit the old report to conceal its counting error. Fixed/closed/aggregate/
atlas are carried-forward evidence, not fresh reruns; historical cost unknown,
runtime-source uncertainty and scientific limitations remain.

## Completion / stopping rule

Finish the genuine private upload, fresh pinned download, full listed-byte checks
and usable receiving receipt at no added monetary cost. Do not stop to ask again
about routine steps within this authorization. Stop only the affected action for
missing access/data, unexpected hashes/privacy risk, uncertain or nonzero cost,
or a genuinely new permission; state the exact blocker and complete independent
preparation. No manuscript, data or research-completion claim follows from a
successful file transfer.
