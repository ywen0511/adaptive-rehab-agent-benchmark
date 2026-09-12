# Offline representation adapter: current implementation handoff

Later execution override: `ZERO_COST_HANDOFF.md` permits local upload preparation only
and fixes additional spending at ZERO. Paid API integration is not a next-step default.
Local-GPU/official-subscription backends remain future acceptance work, not implemented.
This file preserves the offline milestone's evidence and original limits.

The owner approved the same-model structured-JSON versus controlled-English direction and
offline implementation/validation on 2026-09-11. This supersedes the historical draft's
"implementation not authorized" status only. Provider/model choice, real evaluation size,
screening thresholds, data export, fees, credentials, live calls, GPU and publication remain
unapproved. Preserve [the original draft](REPRESENTATION_PILOT_PROTOCOL.md) as a snapshot.

Final verified evidence: [offline milestone report](../reports/pilot_offline_20260911/FINAL_REPORT.md)
and [machine-readable receipt](../reports/pilot_offline_20260911/VERIFICATION.json).
151 tests passed; the explicit final fake run and seven copied-checkout artifact files
reproduced exactly. These counts concern offline engineering, not model performance.

## What exists

- `pilot_adapter.py`: selected-view-only request construction, common English M1/prior/
  field instructions, whole-request reconstruction audit, information-preserving and
  matched missing/rounded views, and an offline reservation accounting state machine.
- `pilot_offline.py`: hash-gated synthetic configuration/family/prompt, 24 engineering
  worlds, fixed-history probes, fake-response closed loops, raw event logging, conditional
  action scoring, artifact inventories, metric reconstruction and semantic replay.
- `scripts/pilot_offline.py`: dedicated cumulative CPU supervisor, numerical single-thread
  settings, network audit hook and child RSS guard. It never invokes a provider SDK.
- `tests/test_pilot_offline.py`: parity/leakage, budget/failure, exhaustive-scoring,
  cached-response replay and rehashed semantic-tampering checks.

These are **fake-response engineering fixtures**, not an executed LLM pilot. The test
double parses the controlled schema and selects a simple feasible action; it is not a
trained agent. A second deterministic fixture injects malformed JSON, duplicate keys,
booleans, NaN, off-grid requests, invalid confidence, timeout, refusal, an actual locally
raised adapter exception, and empty output. Feasible fallback is not clinical safety.

The integration fixture covers all nine view arms (432 fixed-history attempts) and two
canonical formats x two fake-response recipes x 24 worlds x 12 steps (1,152 closed-loop
attempts). Total: 1,584 **local fake attempts**, with zero model tokens and zero actual
cost. This is not the proposed 344-call real Stage P, its repeat/order design or its
statistical analysis. No claim about LLM capability follows from fake-format parity.

## Inputs and provenance

`configs/experiments/pilot_offline_v1.json` declares all synthetic design settings;
`night_parameter_family.json` remains unchanged and supplies the existing affine family.
`configs/prompts/pilot_task_v1.txt` supplies common English instructions. Each is pinned
by a trusted digest; missing/corrupt inputs stop execution, never trigger substitution.
The fixture namespace explicitly says `not_scientific_test`. Do not promote these now-
inspected fixtures into a fresh confirmatory test. Future scientific seeds require a
separate approved freeze, model/limits and execution implementation.

Schedule/environment/render seeds are SHA-256-derived from study seed, typed namespace,
world key and stream name. The environment then uses its unchanged keyed independent
process/observation/initial streams. The privileged saved plan includes exact noise tapes
and parameters; only the prior and observable record enter requests. World IDs, condition
truth, seeds and the original canonical record never enter an ordinary request.

Rounding/missingness is restricted to completed outcomes; vector masks and language nulls
encode the same loss. Always retain original/transformed provenance outside the request.
Classical inference with these missing/rounded observations is still not implemented.
Native-vector RL versus LLM remains an agent-system comparison, not this interface study.

## Install and execute offline checks

Use Python 3.11, the existing locked isolated environment, and installation instructions
in [NIGHT_HANDOFF](NIGHT_HANDOFF.md). No new dependency or provider SDK is required.
From a complete editable checkout:

```bash
uv run --offline --locked python scripts/pilot_offline.py verify --seconds 30
uv run --offline --locked python scripts/pilot_offline.py targeted --seconds 120
uv run --offline --locked python scripts/pilot_offline.py tests --seconds 120
uv run --offline --locked python scripts/pilot_offline.py run --seconds 60
uv run --offline --locked python scripts/pilot_offline.py replay --run-dir outputs/runs/<pilot_offline_id> --seconds 60
uv run --offline --locked python scripts/pilot_offline.py portable --seconds 120
uv run --offline --locked ruff check src tests scripts
uv run --offline --locked ruff format --check src tests scripts
```

Commands are alternatives for stated verification purposes, not a request to repeatedly
consume quota. The offline ledger is `reports/pilot_offline_20260911/resource_ledger.json`,
not the night ledger. Its cumulative allowance is 600 seconds; each command reserves its
timeout before starting, then records actual duration and failures. An interrupted
reservation counts in full. Do not delete/reset/copy the ledger for extra authorization.
Numerical computation uses one child; the portable check uses one sequential descendant
compute process. Child RSS is checked at 1,280 MiB; the small parent and packaging overhead
must keep total use below 2 GiB. These are cooperative checks, not hostile-code isolation.

The Python network audit hook rejects socket connect, DNS and bind in supervised compute
processes. There is no live transport or credential lookup. `require_live()` unconditionally
raises, even if a user changes a configuration value; the config digest gate also fails.
The fake ledger uses byte counts as artificial metering units and integer fake prices.
It demonstrates reservation, failure accounting and stop logic, **not real tokenization,
provider cost estimation or an approved spending allowance**. Unknown usage stops new
attempts conservatively. Reported overrun is retained and stops the ledger, not hidden.

The portable command requires isolated `uv` on PATH (or project `.bootstrap/bin/uv`). It
copies source/configs/docs into a new `.handoff_checks/pilot_<id>/checkout`, copies the
public dependency cache locally and installs a fresh venv offline. It runs from an
unrelated directory with isolated Python startup, then regenerates/replays fake artifacts.
No private patient payload is copied. Existing Python and cached public packages are
reused: this is a same-machine macOS check, NOT Linux, another computer, fresh-network
installation or authenticated GitHub/HF retrieval. Keep failures and copies for review.

`verify` requires all three frozen scientific bundles. The strictly synthetic `run` tier
can operate without atlas payloads and declares atlas not used; that does not imply the
complete benchmark inputs are hydrated. On a remote machine, missing private payloads or
unset immutable input revision still stop atlas work as described in NIGHT_HANDOFF.

## Run artifacts and replay

Every successful run creates a new `outputs/runs/<id>_pilot_offline_<uuid>/` containing:

- resolved config, privileged `worlds.json`, source/input hashes, prompt/protocol snapshots
  and environment/dependency/code provenance;
- `raw_events.jsonl`, flushed before action parsing/execution; exact fake replies and
  sanitized error categories, never secrets or invented provider metadata;
- `probes.jsonl` with canonical record, render seed, change list, selected request,
  strict execution outcome and all feasible conditional action values/losses;
- `trajectories.jsonl` with complete closed-loop records, raw replies, executed actions,
  reward, outcome, budget, failure/fallback and termination;
- `scheduled.json`, `fake_accounting.json`, `errors.jsonl`, `metrics.json` and manifest.

The artifact type is `pilot_offline_v1`, not an old rollout schema. Use the command above,
not `rehab-replay` or an old generic validator. Replay checks hashes, reconstructs the
synthetic plan, audits complete requests, executes saved responses without a provider,
and additionally regenerates the known fake recipe for tamper detection. Saved outcomes
independently reconstruct reward sums. This does not prove a provider could regenerate
identical responses, and hashing is not an authenticity signature against rewriting
all evidence/code together. No trained checkpoint exists.

`request_plan.json` records the complete denominator before fake calls. A caught pipeline
failure keeps flushed raw events and writes `interruption.json`, distinguishing responses
recorded from not-attempted requests; partial metrics are not promoted to complete. A hard
process kill may leave only the preplan and flushed log, with a running/failed supervisor
receipt rather than a completed bundle. The final live interruption workflow remains a
provider-integration gate. Ordinary unsupervised pytest skips the heavy pilot bundle and
audit-hook tests; the supervised `tests` command must run them without skips for acceptance.

Runs remain `complete_local_unpublished`, never remotely complete. Test/supervisor logs
and the final report remain under `reports/pilot_offline_20260911/`. Test temporary copies
and portable environments stay under `.handoff_checks/`; do not upload caches or venvs.
The first development test invocation used pytest's default temporary directory; later
checks explicitly place their temporary copies inside the target project.

Future approved destinations are unchanged: private GitHub
`ywen0511/adaptive-rehab-agent-benchmark` for reviewed code/docs/configs/small reports;
HF dataset `ywen0511/adaptive-rehab-inputs` for frozen inputs and
`ywen0511/adaptive-rehab-runs` for full run bundles. No new learned model is produced for
`ywen0511/adaptive-rehab-models`. Nothing was uploaded by this implementation phase.

## Remaining gates before real calls

1. Choose an exact model/deployment and approve input export, spending, time/token caps,
   evaluation size and screening criteria. No provider-specific recommendation or price
   has been selected in this phase.
2. Implement the separately authorized provider integration: immutable model identity,
   tokenizer, all-generated-token limit, timeout/rate/cost controls, sanitized metering,
   disabled SDK retries and tested provider-specific failure paths. The offline code does
   not pretend these features already exist.
3. Freeze new scientific records/seeds, shared prompts, randomized call ordering and
   repeated canonical calls. Implement the Stage P/C statistics and full live-run
   interruption manifest before an owner-released batch. Existing fixed/posterior priors
   can be reused as complete-information comparators; no masked-likelihood shortcut.
4. Review Stage P evidence before separately releasing closed-loop C or loss probes.
   Uploads, credentials, GPU and clinical extensions remain separate permissions.
