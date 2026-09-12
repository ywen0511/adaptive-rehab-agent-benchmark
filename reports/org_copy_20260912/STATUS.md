# Organization handoff: blocked on organization-scoped authentication

The diagnostic creation attempt returned HTTP **403**:
`You don't have the rights to create a dataset under the namespace "adaptive-rehab-research"`.
See `inputs_upload_attempt2_receipt.json`. No destination revision was returned. Two
earlier read-only reconciliations found the target absent and the source unchanged.
This is NOT a successful copy or remotely verified organization release.

The official CLI session can read the owner's original personal datasets and list the
new organization's owner. Organization write access is not established. Official OAuth
documentation explains that organizations must be selected separately at authorization:
https://huggingface.co/docs/hub/oauth . A new organization may not be included in the
older grant; that is the leading explanation, not a proven token-scope inspection.

Next owner action: repeat official HF CLI browser authorization, select only
`adaptive-rehab-research` for the needed organization repository access, and confirm the
owner account has an admin/contributor/write role. Do not buy a plan or share a token in
chat. Retry only after the authorization changes and after reconciling target state.

Local preparation already adds the exact organization input/run routes to the strict
allowlists and updates prospective dataset cards, with offline regression tests. The
original route remains supported for historical receipts. Execution-policy locks are
unchanged. These changes have NOT been committed or pushed.

`configs/remotes.json` deliberately still points to the working personal release. Do not
switch it to an absent organization dataset or invent an immutable revision. Current
README and GitHub release are unchanged. The new dataset cards are pending copy inputs,
not evidence that the organization repositories exist. Do not build/publish a new
delivery until organization receipts pass and the registry/cards are synchronized.

No original source repository, frozen reference, prior run or historical receipt was
modified. No paid service, model, GPU job, membership invitation or GitHub action was run.
