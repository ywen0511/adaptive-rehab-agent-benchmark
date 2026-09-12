# Zero-incremental-cost handoff: START HERE

ORGANIZATION UPDATE: use `PRIVATE_RELEASE.md` / `configs/remotes.json` for the subsequently
authorized private organization dataset copies and verified revisions. Historical payloads
below still record their original personal destinations. Do not republish those snapshots
over the new route. `ORGANIZATION_ACCESS.md` defines separate member/access setup; no live
model/GPU/paid execution or automatic new-result publication is released by this copy.

PUBLICATION UPDATE: `PRIVATE_RELEASE.md` supersedes this document's historical no-upload,
no-authentication and null-input-revision status for the owner-approved initial private
publication only. Read the current registry/receipts. No real-model/GPU or paid execution
permission was added; the execution-policy guard remains locked.

Latest implementation update: `RUNTIME_HANDOFF.md` describes the now-implemented lazy
model/official-CLI transports, durable dispatch/resume and private HF verification logic.
Earlier "not implemented" wording below describes the packaging milestone. All execution
restrictions remain current: no real calls/GPU/credentials/uploads without new release.

Version: 2026-09-11 local upload preparation. This is the latest EXECUTION contract;
it supersedes conflicting spending/upload/CI recommendations in historical documents,
not their scientific evidence. All new operational instructions are English. Earlier
Chinese owner reports and bilingual frozen manuscripts remain unchanged as history.

## Status and authorization

Implemented: bounded CPU M1 simulator, exact oracle, simple/finite-prior baselines,
matched vector/controlled-language materials, offline synthetic request adapter, strict
actions/fallback, full saved-response replay, semantic metric audits, and local packaging.
No real LLM, trained RL, GPU backend, clinical-language validation or clinical use claim.
The latest scientific evidence is in NIGHT_PROTOCOL and the night report; a compact
English summary is in REPRESENTATION_PILOT_PROTOCOL sections 1–3.

The owner requires **no additional monetary charges**. Existing subscriptions do not
grant unlimited tokens or API credits. Existing GPU access does not establish free use.
Current authorization: local preparation, code changes and bounded offline checks only.
No real calls, GPU, credentials, commits, pushes, uploads or remote execution this phase.
No data/reward/model/split changes. No paid services even if a draft lists a spending cap.

`configs/execution_policy.json` records this contract. The delivery guard validates its
exact typed contents and rejects live/GPU/upload operations. `pilot_adapter.require_live`
still unconditionally raises. The legacy `publish_run.py --execute` now stops before
validation, SDK import or credential lookup. `rehab-publish` remains disabled.
CI is manual-only, skips without explicit repository approval and targets only an
owner-verified self-hosted `rehab-zero-cost` runner; no automatic hosted push/PR jobs.

These checks protect implemented entry points, not arbitrary commands or malicious code.
The supervisor's Python socket hook is cooperative, not an OS network sandbox. Never
claim a local config can verify the account's billing settings. Dependency `--offline`
does not itself prevent arbitrary application networking.

## Quick start: code-only checkout, no patient inputs required

Use Python 3.11 and uv.lock in a full editable checkout, not a standalone wheel.
If uv is missing, install free public dependencies in isolation only:

```bash
python3 -m venv .bootstrap
.bootstrap/bin/python -m pip install uv==0.12.13
.bootstrap/bin/uv python install 3.11
.bootstrap/bin/uv sync --locked --managed-python --all-groups
```

Replace `uv` below with `.bootstrap/bin/uv` if bootstrapped. Public dependency downloads
are required once if not cached; do not install globally or change an existing Conda.
No model SDK, torch, model weights or inference service is installed by this setup.

```bash
uv run --offline --locked python scripts/prepare_delivery.py status
uv run --offline --locked python scripts/prepare_delivery.py tests --seconds 120
```

`status` reports live backends locked and unknown capabilities without credential lookup,
CLI login, GPU probing, subprocess model calls or network. This is an informative success,
NOT a readiness approval. Tests requiring absent private inputs/evidence explicitly skip;
do not mistake code-only success for a complete data handoff. No remote machine is asked
to run these commands now; they are instructions for later authorized receipt.

Preparation commands resolve project paths from the script, not the shell working
directory. In an installed environment the absolute path to this script can be used
from another directory. Replay/bundle paths supplied by the operator must be explicit.

## Local preparation commands and limits

```bash
uv run --offline --locked python scripts/prepare_delivery.py inputs --seconds 60
uv run --offline --locked python scripts/prepare_delivery.py replay --path outputs/runs/<pilot_offline_id> --seconds 60
uv run --offline --locked python scripts/prepare_delivery.py build --seconds 120
uv run --offline --locked python scripts/prepare_delivery.py verify --path delivery/<id> --seconds 120
uv run --offline --locked python scripts/prepare_delivery.py portable --path delivery/<id> --seconds 120
```

`inputs` verifies all frozen payloads. `replay` is specifically the offline pilot artifact
type, not every older run type. Old CPU/night validators remain documented in their
handoffs. `build` copies all existing primary-tree outputs, including development and
failed runs, without rerunning research or labeling all historical outputs valid.
`verify` checks byte inventories, selected code paths, input manifests and payload hashes.
`portable` requires isolated uv on PATH and the explicitly named historical offline run
in the preparation project. It copies the actual code payload to a fresh local checkout,
installs from the existing public package cache, verifies isolated imports and expected
missing-input/revision stops, then regenerates/replays the synthetic fixture and compares
seven artifact hashes. Same hardware/interpreter/cache are reused, not a Linux/remote test.
Hash checks establish consistency, not authenticity against someone rewriting code and
every manifest together. Scientific semantic replay remains a separate required check.

The new preparation ledger is `reports/delivery_20260911/resource_ledger.json`: <=600
seconds total, <=120 per command, one compute child, single numerical threads, child
RSS <=1280 MiB (small parent additional; total target <2 GiB). No batching to evade it.
`status` is a small read-only check. Build rejects >2 GiB selected bytes and insufficient
free disk. Interrupted reservations count in full. Preserve failures, never reset ledgers.
No new scientific feasibility experiment is needed for packaging.

## Exact payloads to upload LATER, after owner authorization

`delivery/<id>/` contains **three separate upload roots**, not one Git repository:

| Upload directory CONTENTS | Fixed private destination |
| --- | --- |
| `github/` | GitHub `ywen0511/adaptive-rehab-agent-benchmark` |
| `huggingface_inputs/` | HF dataset `ywen0511/adaptive-rehab-inputs` |
| `huggingface_runs/` | HF dataset `ywen0511/adaptive-rehab-runs` |

No new checkpoint was trained, so `ywen0511/adaptive-rehab-models` needs no payload now.
Inherited source checkpoints belong to the INPUT dataset, not newly trained models.
DELIVERY_MANIFEST.json records each file's destination-relative path, size and SHA-256;
it is a local transfer inventory, not a remote upload receipt. Keep it with the owner.

Code payload: active code, tests, configs, schemas, all docs, reviewed small historical
reports/logs, lock file and all three unmodified trusted reference manifests. Private
scientific payloads are excluded. Inactive MAL remains on the preparation computer and
is not an active dependency or necessary upload payload. Venvs, caches, .handoff_checks,
OS metadata, credential files and duplicate delivery copies are excluded.
The .gitignore now prevents accidentally staging hydrated reference payloads; no local
input is removed. This preventive exclusion supersedes the old 'ignore only after
upload' sequence. It does NOT satisfy the input hydration/remote verification gate.
Git LFS is not needed for this code/HF route; dormant historical attributes are retained.

Input payload: all 624 v5 files, two Stage-33/34 files, two newer manuscripts, and three
original manifests, preserving exact reference paths. No source project path is needed
at runtime. Inputs include pseudonymous patient IDs/timestamps and remain RESTRICTED.
Code license does not grant public redistribution rights to inputs or derived runs.
Do not send patient rows, manuscripts, privileged plans or fitted patient parameters to
Claude/GPT as context. The future first model pilot is synthetic-only, subject to release.

Run payload: all primary `outputs/runs/` evidence under `runs/<run_id>/`. No silent
selection of only successes. Raw requests, failures/fallbacks, trajectories, metrics,
source/config hashes and replay plans remain inside their original run directories.
TXT logs are supplementary; JSON/JSONL/Parquet are authoritative. Some historical runs
have different validators and old code hashes. They are not retrospectively rewritten.

Do not upload the entire original project or the parent delivery directory to GitHub.
The prepared tree is private-only; the pattern-based secret scan is not an exhaustive
privacy/security audit. Review staging and account visibility before external transfer.

### Ordered remote publication gate — NOT executed here

1. Owner authorizes uploads, confirms private data-hosting permission and sufficient
   FREE remaining storage/bandwidth in both platforms. Do not buy storage, use paid LFS,
   make anything public or enable billable CI if free limits are insufficient.
2. Owner authenticates through official tools/platform secret management. Never ask for
   tokens in chat, copy account credentials into this project, or save credentials in logs.
3. Upload input-root contents to the named private dataset. Record one full 40-character
   commit containing all three bundles; download and verify every trusted manifest/hash.
4. Pin `configs/remotes.json` input revision in a NEW working delivery version and save a
   non-secret verification receipt. Null is currently intentional, never replace with main.
5. Upload run-root contents without overwriting existing differing runs. Redownload by
   immutable revision and check all hashes; retain publication receipts separately from
   historical run manifests. Missing artifacts remain explicitly unpublished.
6. Review remote Git history, upload only code-root contents plus new verified receipts
   to the fixed private repo; never force push. Rebuild transfer inventory after changes.
7. Only after later authorized clean-clone/download/replay checks may remote delivery be
   called complete. Local file copies and same-Mac checks do not establish this.

`scripts/fetch_inputs.py` is the implemented later input downloader. It rejects null or
mutable revisions before credential lookup. With a pinned revision, explicitly authorized
private access and optional `hub` dependency, it verifies all three bundles and refuses
to overwrite corrupt local evidence. Do not invoke it under this no-credential phase.
Automatic publication remains deliberately disabled rather than shipping an unverified
uploader that could use storage/credentials without the owner. The prepared directories
can be transferred by approved official upload tools without implementing a new uploader.

## Future no-extra-cost model backends: acceptance requirements, not implemented

**Engineering agent != evaluated rehab agent.** The coding agent may inspect code/design;
the evaluated agent receives only a selected serialized observation and common task/prior
instructions. No shared code-reading conversation, repo access, hidden parameters, future
gaps/noise, oracle output, retrieval or cross-world memory. Read-only filesystem access
does not prevent answer leakage. Need tested process/tool/context isolation before calls.

Preferred reproducible route: an open-weight model on verified already-free GPU hardware.
Select after reporting GPU model/VRAM/allocation/walltime and permission; pin weights,
tokenizer, runtime/dependency lock, chat template, quantization and generation limits.
No implicit downloads of gated weights, paid endpoint, rental, autoscaling or training.
Same model/settings across JSON and controlled English; no silent history truncation.

Optional frontier route: owner's unmodified official Codex/Claude Code with confirmed
subscription authentication, included remaining quota and disabled extra usage/API
fallback. No session-token extraction/proxy, account rotation or bypass of rate limits.
Verify exact CLI version, full system/context loading, tool permissions, internal retries
and usage visibility. If those cannot be controlled, label a CLI-agent SYSTEM comparison,
not bare-model representation causality. Do not automatically use `claude --bare` for
isolation: its current documented authentication requirements must be checked first.

Freeze a new synthetic development/evaluation namespace and stage sizes before calls;
the inspected offline fixtures are not a fresh scientific test. First fixed-history
probes, then owner review before closed-loop/loss stages. Existing draft numeric limits
are proposals, not granted token/call allowances. No LLM judge: score with Python.

Required backend evidence: raw selected request and response/events, model/CLI revision
where available (unknown is null), all attempts/internal retries if observable, parse
failure, refusal, timeout, raw/executed action, fallback, scheduled/not-attempted counts,
paired world/noise IDs in runner-only files, complete trajectory and semantic replay.
Record token usage if exposed, unknown otherwise; fake byte units are NOT real tokens.
Stop if unavailable accounting prevents enforcing the approved limits. No claim of
zero actual charges solely from a CLI's estimated dollar field.

Quota stop/resume must be implemented and tested before live release: persist request
IDs, committed raw responses, pairing/order, world state, RNG tapes and remaining quota.
An uncertain in-flight request cannot be blindly retried. Never switch models/revisions
mid-pair; drift requires a separate block/version. Replaying saved responses makes zero
model calls; this is not a claim a hosted model can regenerate identical responses.

## Official billing/interface sources checked 2026-09-11

- [Codex authentication](https://learn.chatgpt.com/docs/auth): subscription login and
  API-key usage-based access are different routes.
- [Codex non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode):
  official automation exists; it does not supply billing approval or context isolation.
- [Claude Code with Pro/Max](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-or-max-plan):
  subscription usage is shared; an API key environment can select API billing instead.

Recheck official terms/account controls on the receiving machine before any future
release. Availability, limits and policies can change. No exact model or paid price is
selected. The project cannot promise unlimited free inference or free cloud storage.
