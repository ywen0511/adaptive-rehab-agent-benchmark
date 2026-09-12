# Offline runtime implementation completion report

## Outcome and scope

The previously missing local-model, official subscription-CLI, durable execution and
HF result-publication paths now have actual implementations and offline integration
tests. They remain deliberately LOCKED for real use. No real model, GPU, paid API,
credential lookup, upload, Git commit/push or remote job was performed. No new
dependencies were installed. All new documentation is English.

This is completion of the authorized LOCAL implementation work, not a remotely
accepted deployment, a finished scientific study, or evidence of clinical usefulness.
The M1 model, rewards, frozen reference inputs and previous results were preserved.
No new scientific performance claim is made from fake-model fixtures.

## Implemented deliverables

- `src/rehab_benchmark/transports.py`: lazy local-only Transformers adapter with
  model inventory/library-version checks and greedy generation; official Claude/Codex
  command construction/parsing; bounded subprocess output/time, known-secret-pattern
  redaction, no paid API fallback. Real constructors stop before dependencies/accounts.
- `src/rehab_benchmark/runtime.py`: reserve-before-dispatch SQLite journal, request
  identity/order/plan and resource accounting, cached-response reuse, uncertain-call
  stop, paired M1 closed-loop execution and fixed-history probes.
- `src/rehab_benchmark/runtime_workflow.py` and `scripts/runtime_workflow.py`: connected
  execution, raw-event export, manifests, independent reconstruction from saved replies,
  offline preflight/demo/replay and gated real execute/publish commands.
- `src/rehab_benchmark/publication.py`: private allowed-destination validation, free-byte
  allowance, collision refusal, parent-commit concurrency guard, lost-ack reconciliation
  and immutable-revision redownload/hash checks. Offline receipts say mock-only, never
  remote-verified. Receipt stays outside the original evidence directory.
- `configs/runtime_release.pending.json`: unresolved release decisions are null, not
  fabricated approvals. `docs/RUNTIME_HANDOFF.md` defines actual contracts and limits.

## Recorded verification

The full suite passed **221 tests** in 42.40 seconds:
`tests_7ffecf901bb1490081dd91279aeaa0fa.log` in this report directory. This includes
34 runtime-integration tests beyond the earlier 187-test baseline. Earlier 212/220-test
successful runs are retained, not substituted for the final regression.

Tests exercise durable no-duplicate resume, uncertain dispatch, exhausted/missing usage,
strict request order and identity, CLI errors/tool events, harmless subprocess timeout
and byte caps, token-shaped synthetic-string redaction, local-model dependency doubles,
publication collision/quota/privacy/hash checks and lost commit acknowledgments.
Both fixed-history and closed-loop results are independently reconstructed; modifying
a saved outcome and recomputing hashes still fails semantic verification.

Dedicated fixture: `outputs/runs/20260911_runtime_workflow_demo_v1/` contains four
explicitly fake fixed-history requests, SQLite journal, events, config/environment,
results and manifest. The supervised generation passed; a separate replay passed
with **zero new model calls**. This fixture is engineering evidence, not an LLM result.

All three frozen input bundles passed the current input verification:
`inputs_2c2f4adb1c8f4ce1a4fdbe950c88d71b.log`. Original reference files/manifests were
not edited. The suite's maximum measured child RSS was 945.672 MiB on its final run;
the phase ledger preserves all supervised runs and failures, if any.

Final packaging and copied-directory acceptance run after this immutable report
snapshot. Their exact receipts, counts and selected package hash are recorded in the
local post-verification `delivery/LOCAL_INDEX_RUNTIME.md`, outside the package inventory.
The portable check installs locked CPU dependencies offline into a new venv, runs from
outside the checkout, verifies missing-input/unpinned-revision stops, reproduces seven
old synthetic artifacts byte-for-byte, and generates/replays the new runtime fixture.
Only a passed receipt establishes that acceptance; this report does not predeclare it.
This remains same-Mac/cache-assisted validation, not Linux or another-machine validation.

## Resource and cost boundary

The separate runtime preparation ledger is `resource_ledger.json`: <=600 seconds total,
<=120 seconds/command, single compute child/numerical thread, <=1280 MiB child RSS.
It does not reset any prior experiment allowance. Actual time and memory are in receipts;
no meaningless waiting or scientific retraining was added. Public official documentation
was consulted; no authenticated provider or remote repository was accessed.

## What is still required before another machine runs real models

1. Owner-authorized private upload, verified existing free storage, input permission,
   immutable input revision and actual redownload acceptance. Local files are not a
   remote delivery. Destination repositories are configured, not remotely verified here.
2. Select the exact already-funded subscription route OR verified free GPU allocation;
   record exact model/weights, CLI/runtime/dependency versions. Existing subscriptions
   do not establish API entitlement, no-overage settings or guaranteed free GPU use.
3. Accept tool/context/auth isolation for official CLIs; read-only access alone is not
   privacy isolation. No provider CLI was run in this phase. Known-pattern redaction
   cannot guarantee arbitrary diagnostics contain no secrets.
4. For GPU use, accept hardware, local weights/chat template and an outer job supervisor
   that enforces wall/device-memory limits. No GPU lock/runtime was guessed on this Mac.
5. Freeze a prospective scientific execution/analysis plan. Current connected fixtures
   have deterministic order and no repeat/bootstrap design; they are not a silent
   implementation of every requirement in the earlier pilot draft.
6. Explicitly review/release the live guard, then run tiny approved synthetic acceptance
   calls before any study. Changing a config boolean does not grant that permission.

The CLI token reservation is a conservative accounting allowance, not a hard bound on
undisclosed provider work. Unknown calls are never automatically retried. Oversized or
interrupted backend results can leave a durable uncertainty marker rather than a full
response; do not claim unbounded raw-output preservation. Upload tests use an in-memory
store, not HF. Older result schemas need their own validator when using the common
publication function; the new publish CLI accepts the new runtime schema only.

## Recommendation

Hand off the selected local payload as a reviewed implementation package after upload
authorization, not as permission for unattended live evaluation. The best next step is
environment/account/free-quota acceptance plus a tiny synthetic real-call pilot. No
GPU training is justified by this engineering work. Prior broad headroom findings and
their full-data-atlas limitations remain unchanged; do not assert that existing agents
must fail or that M1 supports automated clinical treatment.
