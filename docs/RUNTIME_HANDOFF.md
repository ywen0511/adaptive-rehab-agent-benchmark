# Implemented runtime and publication integration — live gate CLOSED

PUBLICATION UPDATE: read `PRIVATE_RELEASE.md` for the separately authorized initial
private transfer and its actual immutable-revision receipts. This does not release the
live runtime commands. Historical statements below describe their implementation phase.

This owner-authorized phase completes local implementation/offline testing of the two
previously missing paths. It does NOT authorize credentials, real models, GPU, network
publication or spending. Read ZERO_COST_HANDOFF for the unchanged zero-incremental-cost
rule and storage destinations. Old reports are historical, not rewritten implementation
claims. Current evidence is `reports/runtime_20260911/FINAL_REPORT.md`.

## Implemented versus accepted

| Component | Implemented now | Not established locally |
| --- | --- | --- |
| Local open-weight transport | Hash-check local files; lazy pinned-version Transformers loading; safetensors only, no remote code/download; greedy bounded generation | Actual selected model/chat template, GPU/VRAM, CUDA/runtime compatibility and free allocation |
| Official Claude/Codex transport | Command construction, selected request input, output/event parsing, timeout/process-group kill, output cap, no shell or API fallback | Official CLI version behavior, account authentication, extra-usage settings, hooks/context/tool isolation |
| Request journal | Durable reserve-before-dispatch, saved response reuse, identity/plan/order validation, attempt/byte/token reservation limits, uncertain-call stop | Provider can still consume an unknown amount during an interrupted call; no auto-retry is safe |
| M1 execution | Fixed-history probes and paired closed loops, raw replies/fallbacks, full trajectories, saved-response semantic replay | Final prospective study/repetition/randomization/uncertainty protocol remains unapproved |
| Private HF publication | Semantic validation callback, inventory, collision refusal, parent-commit concurrency, immutable download/hash verification, lost-ack reconciliation | Authentication, actual private/free quotas, network behavior and remote retrieval |

These are actual code paths, not fake implementations of model inference or upload.
Offline tests inject explicit doubles into their dependencies; no real external call was
made. Public transport constructors and execute/publish commands call `require_operation`
BEFORE SDK imports, device probes, binary launch or credential lookup. The approved
execution policy permits only offline work. A future owner-reviewed release changes the
guard intentionally after acceptance; a config field alone cannot turn it on.

## Installed environment and dependencies

Current CPU environment and uv.lock are unchanged; no torch/Transformers/CLI was installed.
Default import/testing requires only the existing locked CPU/dev dependencies.
The Hugging Face production store uses the existing optional `hub` extra (already in lock).
For future local inference, select an isolated deployment environment matching the actual
GPU, then record exact torch/Transformers/CUDA versions and its lock/hash. The adapter
checks the two library versions and full local model-file inventory. No CUDA version,
quantization method or model size is guessed on this Mac. Do not install a generic GPU
dependency list and claim it is an accepted deployment.

## Offline commands (no credentials, models, GPU or upload)

```bash
uv run --offline --locked python scripts/runtime_workflow.py preflight
uv run --offline --locked python scripts/prepare_delivery.py tests --phase runtime --seconds 120
uv run --offline --locked python scripts/prepare_delivery.py runtime-demo --phase runtime --path outputs/runs/<new_runtime_demo_id> --seconds 60
uv run --offline --locked python scripts/runtime_workflow.py replay --run-dir outputs/runs/<runtime_demo_id>
```

Use a NEW explicit demo directory. Existing directories can only resume an identical
saved config; they are not a place to put unrelated files. `preflight` only reads the
non-secret pending release template; it is NOT an approval. The supervised demo uses
one inspected synthetic world, two fixed-history visits, JSON/English (four fake calls).
Closed-loop code is separately exercised on the same 12-visit model in integration tests.
These are engineering fixtures; do not report fake performance as real LLM evidence.

The new runtime-phase ledger is `reports/runtime_20260911/resource_ledger.json`, <=600
seconds aggregate, <=120 seconds/command, one compute child, one numerical thread and
<=1280 MiB child RSS. It does not reset earlier allowances. The original standalone
runtime replay command is a small offline check; use the supervisor for full regressions
and generation. No arbitrary remote task or model CLI is spawned during offline checks.

## Data path and artifacts

`runtime.run_probes`: build shared uniform-policy histories, query visits 3 and 9 in
J0/L0, score each executed action with the existing privileged conditional oracle.
`runtime.run_closed`: reset each paired view with identical world/noise tape and execute
each actual action; histories may diverge. Both use the existing complete-request privacy
audit and strict parser/fallback. Backend receives selected request messages only, not
worlds, true parameters, oracle answers or future schedules.

`runtime_workflow.execute` accepts `(directory, worlds, backend, limits, stage)` where
stage is `probes` or `closed`. Backend exposes immutable `identity`, `reserve_tokens(request)`
and `__call__(request)` returning `reply` plus non-secret metadata. A reply has raw text,
sanitized error, input_tokens and output_tokens. Unknown counts stay null, not zero.
No feedback-freezing or missing/rounded-likelihood inference is silently introduced.

Every runtime bundle contains:

- `config.json`: worlds (PRIVILEGED runner-only), backend identity, limits, stage;
- `environment.json`: exact code/dependencies/platform provenance;
- `responses.sqlite`: durable ordered request/reservation/response journal and frozen plan;
- `events.jsonl`: readable export of the exact saved requests/responses and states;
- `result.json`: action executions/fallbacks, outcomes, probe losses or closed-loop metrics;
- `manifest.json`: type/status/config hash/file inventories, remote revision null.

SQLite commits the dispatched marker before the provider call. A saved reply is reused
on restart. If the process dies between dispatch and durable response, state remains
uncertain: STOP; do not repeat it or change the model/plan/limits to get around the stop.
A known response with missing/over-limit usage is saved but stops subsequent new calls.
Existing saved calls can be replayed without any provider or new reservation. Raw errors
are not dropped; a provider-declared failure invokes the same parser/fallback path.

The journal's plan preserves the denominator even when later calls were not attempted.
An interrupted bundle remains interrupted, not complete. Resume reconstructs M1 from
saved responses rather than trusting a serialized hidden-state checkpoint. Validation
uses a temporary COPY of SQLite and checks raw export and reconstructed metrics against
saved files; it never updates the original immutable journal. Rehashing a changed outcome
or summary still fails semantic validation. Hashes are consistency, not signatures.

These initial execution plans have deterministic, logged order and no repeated calls.
The prospective pilot draft's randomized/repeated/bootstrap study is not quietly claimed
implemented by them. Freeze a separate execution plan/analysis before scientific release.

## Real execution command contract — currently stops immediately

`scripts/runtime_workflow.py execute --run-dir <new_run> --config <deployment.json>`
is wired to the actual factory and M1 workflow, but the live guard currently rejects it.
Do NOT change the guard merely to make a demo pass. Review the complete owner release first.

Deployment JSON needs `backend_type` (`local_transformers`/`subscription_cli`), `backend`,
`worlds_file`, `stage`, `limits`; CLI also needs `isolated_workspace_parent`.
All paths are supplied by the receiving environment, never preparing-machine paths.
Limits are positive integers: attempts, request_bytes, response_bytes and total_tokens.
No alternative provider/paid API fallback exists.

Local backend fields: model_directory, model_files (path/size_bytes/sha256), model_id,
model_revision, torch_version, transformers_version, device, max_input_tokens,
max_new_tokens, zero_cost_allocation_verified. Only already-present weights are loaded,
with local_files_only=True, trust_remote_code=False and use_safetensors=True. Oversized
inputs fail rather than truncate. Decoding is greedy; tokenizer chat-template behavior
and GPU numeric nondeterminism must be recorded/accepted remotely. A separately verified
outer GPU job supervisor must enforce device memory and wall limits; this adapter does
not pretend Python cancellation is a hard native GPU-kernel timeout.

CLI backend fields: provider, executable, executable_sha256, cli_version, model,
subscription_no_overage_verified, isolation_verified, owner_released,
reservation_tokens_per_attempt and timeout_seconds (<=120). No --bare for Claude because
its current documented auth does not use subscription login. Claude tools/MCP are denied;
Codex uses read-only sandbox and rejects emitted tool events. **Read-only is not privacy
isolation**: a verified separate OS/container context with no project/answers mounted is
mandatory. Home-level hooks/memory/settings and CLI internal retries remain deployment
acceptance issues. Never reuse the engineering-agent conversation as the evaluated agent.

CLI byte/attempt/wall caps are enforced; token reservation is an operator-approved
conservative allowance, NOT a hard guarantee on hidden/internal model token generation.
Unknown/excess observed usage stops further calls. CLI outputs are system-comparison
evidence, not bare-model results. Client dollar estimates are not billing truth. The
owner must verify no extra usage/API fallback before release. No credentials are read
from CLI files by this project; official tools manage their own already-approved login.
Account files and auth sessions must NEVER be copied into GitHub/HF or test artifacts.
Known token/private-key patterns are redacted from bounded CLI stdout/stderr before
writing logs; a detected pattern stops execution. This is not a proof that all secret
formats are detected. Remote acceptance must review diagnostic retention/publication;
the offline fixtures contain no actual account diagnostics or credentials.

## Upload / restart / verify

`publication.publish_verified(root, repo, prefix, store, receipt_path, free_bytes, validate)`
implements the complete bounded transfer algorithm; tests use a mock store explicitly
marked `is_remote=False`. Production `HuggingFaceStore` is lazy and guarded before token
lookup; it uses the official SDK and fixed huggingface.co endpoint. Token stays in memory.

For runtime results, the wired command is:
`scripts/runtime_workflow.py publish --run-dir <run> --config <publication.json>`.
Config fields: repo_id, receipt_path (outside run), verified_free_bytes. It first uses
runtime semantic validation; upload is currently rejected by the global guard.
This command does not publish older CPU/night artifact types using an incorrect schema.
Those require their existing type-specific validator supplied to the common transfer API.
Frozen input upload can use the same API with `delivery.input_files` as validator, the
input dataset and empty prefix; initial owner-authorized hosting remains a separate step.

The algorithm checks private destination, positive free allowance, file inventory and
all existing path contents before committing. Differing remote evidence is a hard stop.
Same files are idempotent. Commit uses parent_commit to reject concurrent branch changes.
It then downloads every file at the returned immutable 40-character revision and verifies
size/SHA-256. An upload acknowledgment lost after successful commit is reconciled on
restart by checking remote contents; no duplicate commit is needed. No delete/overwrite,
public fallback, purchase or automatic retry loop is implemented.

The separate receipt records pending/uncertain, uploaded-verification-pending, or verified
status, input hashes and revision. Mock verification is `verified_mock_only`, NEVER
`verified_remote`. A failed hash/download leaves an incomplete receipt and preserves
local results. Raw errors are sanitized to exception types, not token-bearing tracebacks.
Receipt does not mutate the original experiment manifest. GitHub push/PR automation is
not added: upload the prepared code tree only after owner authorization. HF output
verification is not equivalent to a complete GitHub release.

## Remaining owner/remote release checklist

Fill `configs/runtime_release.pending.json` only after explicit decisions: exact model,
accepted dependency/runtime revisions, no-charge allocation/account route, isolation,
synthetic export, approved request-plan hash and limits, free private storage, acceptance
receipt and owner release record. All currently unresolved fields remain null. No script
auto-approves them, changes billing, reads credentials to find out, or starts another PC.
Changing M1, rewards, clinical mechanisms, data purpose, public release or fees is outside
this authorization. Future live validation should start with tiny approved synthetic
development calls, not a full study or GPU training.

Sources checked for implementation (recheck during remote acceptance):
[Codex non-interactive events](https://learn.chatgpt.com/docs/non-interactive-mode),
[Claude programmatic mode](https://code.claude.com/docs/en/headless),
[Claude CLI options](https://code.claude.com/docs/en/cli-reference),
[Transformers generation](https://huggingface.co/docs/transformers/en/llm_tutorial),
[HF commit/download APIs](https://huggingface.co/docs/huggingface_hub/en/package_reference/hf_api).
