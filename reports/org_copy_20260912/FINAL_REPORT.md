# Private organization data-copy report

## Remote copies: verified

| Private organization dataset | Immutable revision | Selected files | Verified bytes |
| --- | --- | ---: | ---: |
| adaptive-rehab-research/adaptive-rehab-inputs | ba9e1b0b9551f31f19f8ca5a54a3a675bc06a9bd | 632 | 1,005,687,488 |
| adaptive-rehab-research/adaptive-rehab-runs | 01850577ba60388cd5e76da8428129dd69b2bb4b | 308 | 351,848,312 |

All 940 selected files were downloaded again from the organization at their immutable
revisions and matched size/SHA-256. Source and destination file objects (except README)
also matched; source `.gitattributes` was preserved and separately hashed. Scientific
inputs and every selected historical result are byte-preserving copies, including
development/failure evidence. Only independent README cards changed address/status text;
no new data license or clinical-use permission was granted.

Original personal repositories stay private at unchanged source revisions:
inputs `8a8e9a650f1ff0293b2e6247193b62ee9a8b7a7e`,
runs `1d039e188531e896f3eb6880fd4cdcae3479ceb2`.
Each new receipt records its original source receipt and SHA-256. Original adaptive files,
frozen references/manifests, historical run manifests and old release receipts are unchanged.
This copies the pinned snapshot, not the entire original Git history. No source was moved.

## Failures preserved and authority

The initial server-side duplication and ordinary creation attempts failed before any
destination was created. A diagnostic request identified HTTP 403 organization write
permission denial. `STATUS.md` describes that historical blocked state; the receipt
`inputs_upload_attempt2_receipt.json` preserves the error. After the owner explicitly
renewed official CLI organization authorization, input attempt 3 and the runs upload
both passed. Successful receipts are `inputs_upload_attempt3_receipt.json` and
`runs_upload_receipt.json`. Do not mistake pending/failed attempts for completed copies.

No credential value, device code, account file or token was copied into this project.
Only the named project organization was intended for this handoff. No member was invited
or changed by these operations. Organization creation/grants are distinct from granting
the receiving collaborator their own access; that next owner step remains required.

## Project update and verification

Current `configs/remotes.json` points to the two organization datasets and their pinned
revisions/receipts. Exact historical routes remain allowlisted for old snapshot verification;
arbitrary and mixed destinations are rejected. Production upload/model/GPU guards remain
closed. No model, reward, action grid, split, scientific data or inference algorithm changed.

`docs/PRIVATE_RELEASE.md` is still read-first; `docs/ORGANIZATION_ACCESS.md` explains member
invitation, read-only acceptance, OAuth organization consent and future write permissions.
The personal `ywen0511/adaptive-rehab-models` is an unused placeholder, not copied or
needed for receiving. No checkpoint was trained. Organization membership does not grant
access to that placeholder; decide future model hosting separately if ever needed.

Initial focused regression passed 93 tests (1.27 seconds). Two additional registry/source
receipt consistency checks were added. Post-registry regression passed **95 tests in
1.06 seconds**, supervised elapsed 1.265 seconds, peak child RSS 120.125 MiB, with a Python
network-denial hook and zero model calls. Logs/receipts: `focused_post_registry.log/.json`.
Ruff checks and formatting pass for 51 Python files. This is focused regression, not a
new full scientific suite. The initial release's full 223-test result stays historical.
Independent copied-checkout acceptance **passed all seven checks**: locked offline
installation, isolated import/root, status, live-lock preflight, actual authenticated
organization input fetch, full bundle verification, and saved runtime replay. Receipt:
`acceptance.json`, with exact source-file inventory and command logs alongside it.
The checkout began with code/manifests only; the downloader hydrated all three bundles
(628 payloads plus their three manifests). All six saved-runtime files were separately
downloaded and hashed; four saved calls replayed with **zero new model calls**.
Code-only files in the acceptance checkout stayed unchanged. Later additions change only
docs, registry status and receipts, not the tested implementation or input/run revisions.
Acceptance elapsed 164.462 seconds, peak child RSS 862.906 MiB, parent 102.500 MiB.
GitHub code/config/docs publication **passed** at
`3ebc93f08061027037f00af8ff03902913d60b6e`. The actual remote revision was retrieved into
the existing clean verification clone; all 249 tracked files (2,521,577 bytes) matched
the reviewed size/SHA-256 inventory. Receipt: `GITHUB_RELEASE.json`. GitHub Actions run
count remained zero. The subsequent follow-up changes only this publication statement
and its receipt, not implementation, tests, configuration or scientific evidence.

## Cost, resources and limits

This used free private dataset storage, approximately 1.36 GB, not any compute product.
Quota basis: a new empty standard organization/no paid plan returned, official 100 GB free
private allowance. No paid plan, payment method, billing setting, storage purchase,
inference endpoint, model API, GPU, Job or hosted CI was used or enabled. This is not a
fresh billing-invoice audit or a promise of unlimited free future usage.

One transfer process at a time, one upload worker, two download workers; each process
had 1,800-second and 1,280-MiB RSS guards. Receipts contain elapsed/peak memory. These are
bounded I/O transfers, not new scientific experiment budgets or reset historical ledgers.
Successful input transfer/verification: 212.585 seconds, peak Python RSS 1,063.297 MiB.
Successful run transfer/verification: 193.515 seconds, peak Python RSS 941.578 MiB.
The three prior pre-creation failures took about 1.72, 2.73 and the separately recorded
diagnostic duration; they are retained rather than removed from the task history.

Any local acceptance is on the SAME Mac, with existing managed Python/public package
cache and owner authentication. It cannot establish collaborator, Linux, another-computer,
GPU or real-LLM acceptance. No new scientific result or clinical validity is claimed.

## Next owner action

Invite the intended collaborator to this HF organization initially with **read** access,
and separately to the private GitHub repo. They must accept using their own accounts,
provide their own scoped `HF_TOKEN` safely, and perform the README receiving checks.
Do not give broad organization write/admin rights merely to download data. Future result
upload permission and live-model/no-charge execution plans still require owner approval.
