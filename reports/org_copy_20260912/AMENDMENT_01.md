# Transfer-method amendment (before replacement upload)

The documented SDK server-side dataset duplication call returned
`RepositoryNotFoundError`. Its unfinished receipt is `inputs_receipt.json` and the exact
driver is `SERVER_COPY_DRIVER.py.txt`. Do not interpret its pending status as completion.
Read-only reconciliation confirmed: source readable/private at its unchanged pinned head,
target `repo_exists=False`, and no dataset listed under the organization. The precise
server-side endpoint/permission cause was not established; no blind retry was attempted.

Use ordinary official private `create_repo` and `create_commit` instead. Upload from the
previously remote-downloaded source snapshots only after checking every original receipt
hash. Preserve the source `.gitattributes`, paths and all scientific/evidence bytes;
update only each target's independent README. Download and hash all final files anew.
New receipts are `inputs_upload_receipt.json` and `runs_upload_receipt.json`.

This copies the pinned data snapshot, NOT complete original Git history. Source repo IDs,
revisions and receipt hashes retain provenance. Original personal repositories and every
old receipt remain unchanged. Same privacy/no-payment/resource limits apply. The failed
copy used 1.72 seconds; it is included in this task's total transfer accounting.
