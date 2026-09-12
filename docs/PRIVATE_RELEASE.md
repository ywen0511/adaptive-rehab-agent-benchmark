# Private publication and receiving-machine handoff

## Authority and actual state

The owner explicitly authorized initial private publication, official GitHub/HF
authentication and official local credential storage, then copying the two private
datasets into `adaptive-rehab-research` and updating this GitHub handoff. No
credentials belong in this repository, payload, README, command history or logs.
This is NOT authorization for another machine to start a study, use GPU or real LLMs,
buy services, make repositories public, or publish new results automatically.

`configs/remotes.json` is the current destination/revision registry. Current organization
receipts are under `reports/org_copy_20260912/`; original personal-source receipts remain
unchanged under `reports/upload_20260912/`. Receipts distinguish `started`, `commit_pending_or_uncertain`,
`uploaded_verification_pending` and `verified_remote`. Only the last establishes byte
verification. A failed initial attempt is retained, not erased or relabeled successful.
The original publication report and `remote_clone_acceptance.json` record the initial
same-Mac clean-clone acceptance. The organization copy is a later revision with narrowly
updated destination allowlists/tests, registry and docs, not changed scientific code.
Read `reports/org_copy_20260912/FINAL_REPORT.md` for its actual acceptance and limitations.
Historical blocked/failure reports remain evidence of those earlier attempts, not current
success receipts. No collaborator was invited by the copy operation.

Current organization input revision: `ba9e1b0b9551f31f19f8ca5a54a3a675bc06a9bd` (632 files).
Current organization run revision: `01850577ba60388cd5e76da8428129dd69b2bb4b` (308 files).
Use `inputs_upload_attempt3_receipt.json` and `runs_upload_receipt.json` under the new
report directory: only `verified_remote` proves complete download/size/SHA-256 checks.
All scientific payloads/run artifacts retain their exact source bytes and paths. Only
the independent README cards change to the new address. This is a snapshot copy, not a
copy of full Git history; the original source revisions/receipt hashes remain recorded.

| Content | Private repository | Source / remote path |
| --- | --- | --- |
| Code, English docs, configs, tests, frozen manifests, non-secret receipts | GitHub `ywen0511/adaptive-rehab-agent-benchmark` | Code-only checkout |
| Frozen scientific inputs and inherited source checkpoints | HF dataset `adaptive-rehab-research/adaptive-rehab-inputs` | `reference/` paths in registry |
| Historical CPU results and offline fake-response evidence | HF dataset `adaptive-rehab-research/adaptive-rehab-runs` | Original `runs/<run_id>/` paths |

`ywen0511/adaptive-rehab-models` has no new checkpoint payload. No policy was trained.
It remains a personal placeholder, not covered by organization membership and not needed
for receiving. Future model-output hosting and result write permissions require approval.
The input and run inventories include all selected evidence, not a success-only subset.
Historical runs keep their original code/config/manifests. Byte-preserving upload does
not certify that every old run passes today's scientific validator.

The owner account was checked before transfer: private storage 0 / 100 GB, egress
0 / 20 TB, no current usage charges. The total selected inputs/results were about
1.36 GB. No storage purchase, API inference, GPU job, hosted CI or paid product is used.
Recheck quota before future uploads; this historical observation is not unlimited credit.
Organization copy used the fresh standard-free organization (no paid plan returned),
documented 100 GB private allowance and the same approximately 1.36 GB snapshot. See the
copy plan for the exact quota-check basis; no payment method or billing setting was changed.

## Receiving setup (only when the owner instructs you to receive the handoff)

1. Obtain access to the existing private GitHub repository and HF datasets through
   the receiving platform's official integration/secret manager. A private URL alone
   gives no access. Do not copy the preparing computer's credentials or account files.
   The HF datasets now require membership in `adaptive-rehab-research`; start with the
   collaborator's own **read** role/token. See `ORGANIZATION_ACCESS.md`. GitHub invitation
   and organization membership/app grant are separate permissions.
2. Clone the code repository. Use Python 3.11 and the checked-in `uv.lock`. Install
   free public dependencies into an isolated environment, never a system/Conda environment.
3. Supply `HF_TOKEN` through the platform's secret manager. The existing downloader
   explicitly requires that environment variable; browser login alone is insufficient.
   Read-only access suffices for fetching inputs. Future result writes need separately
   authorized write access, not a public-repository fallback.

```bash
git clone https://github.com/ywen0511/adaptive-rehab-agent-benchmark.git
cd adaptive-rehab-agent-benchmark
uv sync --locked --all-groups --extra hub
uv run --offline --locked python scripts/prepare_delivery.py status
uv run --offline --locked python scripts/runtime_workflow.py preflight
uv run --offline --locked python scripts/fetch_inputs.py
uv run --offline --locked python scripts/verify_bundle.py
```

`uv --offline` governs package resolution, not application HTTP. `fetch_inputs.py`
intentionally accesses the pinned private dataset, authenticates, verifies every trusted
manifest/hash and hydrates only absent local files. It refuses corrupt existing evidence,
null/mutable revisions or wrong repository metadata. Never manufacture substitute data,
replace a revision with `main`, change a frozen manifest, or silently switch destinations.
If access is missing, stop and report repository ID, failing operation and exception type
without secrets. No model invocation is necessary for bootstrap or byte verification.

If uv itself is absent, use the isolated free bootstrap in ZERO_COST_HANDOFF. Do not
install torch, model weights or GPU drivers merely to verify this CPU handoff.

## Results, replay and future saving

Read the run receipt's immutable `remote_revision`, then retrieve selected evidence
from the output dataset using the official HF downloader at that exact revision.
Download output artifacts into local `outputs/runs/` staging with the existing paths;
verify the receipt hashes before replay. Do not place them inside the evaluated agent's
tool/filesystem context. Runtime replay requires no new model calls:

```bash
uv run --offline --locked hf download adaptive-rehab-research/adaptive-rehab-runs \
  --repo-type dataset --revision 01850577ba60388cd5e76da8428129dd69b2bb4b \
  --include 'runs/20260911_runtime_workflow_demo_v1/*' --local-dir outputs
uv run --offline --locked python scripts/runtime_workflow.py replay \
  --run-dir outputs/runs/20260911_runtime_workflow_demo_v1
```

Use PILOT_OFFLINE_HANDOFF/NIGHT_HANDOFF for other artifact schemas. The current runtime
demo is explicitly FAKE; its replay is an engineering check, not measured LLM performance.
Receiving-machine tests may skip unavailable historical artifacts; disclose skips rather
than reporting full evidence validation. Historical preparation scripts are bounded and
their old ledgers must not be reset. Ask for a new resource budget before new experiments.

New runs eventually save locally first: raw requests/replies, requested/executed actions,
errors/fallbacks, complete trajectories, configs, provenance, metrics and checksums.
Local storage is staging. After separate authorization and schema-specific validation,
immutable results go to HF runs, new checkpoints (if actually trained) to HF models,
and only small non-sensitive summaries/receipts to GitHub. Record commit revisions and
download/hash verification. Never call an unpublished local run remotely delivered.

## What remains locked

`configs/execution_policy.json` and `require_operation` intentionally still block live
model/GPU/runtime uploads. Initial administrative publication used a separate explicit
owner-authorized transfer, not a general unlock or model-call permission. Changing a
config flag does not verify billing or grant research authority.

Before any real-call pilot: owner accepts the exact model/runtime, genuinely no-charge
allocation or included subscription route, no overage/API fallback, evaluated-agent
tool/context isolation, fresh synthetic plan/hash, accounting and resource caps.
CLI/system comparison is not automatically same-bare-model representation causality.
No clinical treatment use, causal dose claim, independent-patient atlas validation or
claim that existing agents must fail follows from this handoff.

Final clean-clone/download acceptance here is on the SAME Mac. Linux, another computer,
GPU, hosted CLI behavior and real LLM evaluation are not silently claimed verified.
