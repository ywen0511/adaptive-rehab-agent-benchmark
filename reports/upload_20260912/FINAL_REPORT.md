# Private publication report

## Verified Hugging Face delivery

| Private dataset | Immutable revision | Selected files | Verified bytes |
| --- | --- | ---: | ---: |
| ywen0511/adaptive-rehab-inputs | 8a8e9a650f1ff0293b2e6247193b62ee9a8b7a7e | 632 | 1,005,687,244 |
| ywen0511/adaptive-rehab-runs | 1d039e188531e896f3eb6880fd4cdcae3479ceb2 | 308 | 351,848,060 |

All **940 selected files** were downloaded from immutable remote revisions to new
verification caches and matched size/SHA-256. Both repositories remained private.
Original remote `.gitattributes` files were preserved. All frozen reference payloads
and manifests remain unchanged; only independent dataset-card metadata was corrected
to satisfy HF's HTTPS license-link validation. The unsuccessful first validation attempt
and unchanged-head reconciliation are preserved in `inputs_receipt.json` and
`METADATA_FIX.md`; the successful input receipt is `inputs_attempt2_receipt.json`.

Input transfer/verification took 706.253 seconds, peak Python RSS 1,140.828 MiB.
Run transfer/verification took 234.851 seconds, peak Python RSS 1,036.313 MiB.
These are bounded I/O transfers, not scientific experiment runtime. The upload worker
count was one and download worker count two. Existing free storage/egress allowances
were verified before upload; no purchases or billing changes were made.

## Code and regression

The private code repository is `ywen0511/adaptive-rehab-agent-benchmark`.
The initial code publication includes the pinned registry, these non-secret receipts,
updated English receiving instructions, and all selected code/tests/configuration.
Code-only allowlisting excludes actual patient inputs, source checkpoints, venvs,
caches, credentials, duplicate payloads and inactive MAL files. Scientific inputs
remain available through the pinned HF input dataset, not the preparing computer.

Latest full regression: **223 tests passed in 39.89 seconds**; supervised command
40.356 seconds, peak child RSS 963.734 MiB. Exact log:
`../runtime_20260911/tests_a5e97f3d729d4a61b4a3dd71ab2b4d23.log`.
Ruff checks and formatting passed for 51 Python files. Focused publication/downloader
checks also passed (53 tests). The existing four-request fake runtime fixture replays
with zero new model calls. No model, reward, data split or clinical mechanism changed.

## GitHub and clean-clone acceptance

GitHub publication and authenticated clean-clone acceptance **passed** for code commit
`6e03662400507f9252e520d6a0b466b84cea9b45`. All 212 initial code files matched the
selected local inventory after remote clone. A new venv explicitly used managed Python
3.11.16 with locked dependencies; commands ran from outside the checkout.

The clone successfully authenticated, fetched all three input bundles (628 payloads
plus three trusted manifests), verified them, downloaded all six files of the published
runtime fixture and reconstructed its four saved requests with zero new model calls.
All six acceptance checks passed. Receipt: `remote_clone_acceptance.json`, with the
actual command logs beside it. Acceptance took 235.697 seconds; peak child RSS was
847.063 MiB, parent 40.813 MiB. Hydration left tracked Git files unchanged.

Final follow-up publication adds only documentation, registry status and acceptance
receipts; no accepted implementation/test/scientific configuration is changed. Its
commit is available through Git history and the owner's local final release index.
Any subsequent semantic code change requires new acceptance. GitHub Actions run count
was zero after the code push; the checked-in workflow is manual-only/self-hosted-gated.

Clean-clone acceptance is performed on the SAME Mac with a new checkout/isolated venv,
public package cache and owner-approved official login. It is not another-machine,
Linux, GPU, or real-provider acceptance. Current local post-verification copies and
test-generated fixtures are not silently added to the fixed historical run inventory.

## Remaining boundary

The owner approved initial private publication and official CLI authentication, not
automatic study execution. Model/GPU/API execution locks remain in place. No paid API,
GPU, purchased storage, hosted CI, public repository or remote research job was used.
No newly trained checkpoint exists, so the model repository requires no upload.

The receiving agent still needs its OWN approved GitHub/HF access and an explicit
owner instruction to begin. It must select/verify a truly no-additional-charge model
route, runtime, quotas, isolation and synthetic pilot plan before real calls. Historical
CPU evidence does not establish clinical validity, causal treatment effects or failure
of existing agents. Read `docs/PRIVATE_RELEASE.md` first, not old no-upload snapshots.
