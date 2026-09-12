# Offline representation pilot milestone

Date: 2026-09-11. Status: **authorized offline milestone complete; live gate closed**.
This is an engineering deliverable, not an LLM evaluation, completed research study,
clinical validation or remote release. The original protocol draft is preserved.

## Outcome

The project now has an offline, provider-independent adapter and a reproducible fake-
response verification workflow for the proposed same-model JSON/controlled-English
comparison. Existing M1/environment/policy code was reused without changing equations,
reward, source data, original splits, frozen references or historical experiments.
All 36 source files recorded in the previous night delivery remain byte-identical;
three new active source/script files and a new test file implement this extension.

The owner approved this scientific direction and offline preparation. The eventual
model, real-call sample size, pricing limits, input export and screening thresholds
remain decisions, not blanket permissions inferred from this approval.

## Implemented and checked

- Whole-request construction/audit: identical common English task knowledge and declared
  prior, selected JSON or controlled-language view only, and no outer provenance or
  original hidden outcomes in missing-information requests.
- Exact observable-record checks, complete cold-start history, masks, budget accounting
  and lossless numeric parity. Rounding/missingness has matched vector controls.
- Strict existing action parsing/fallback, raw malformed response retention and no
  semantic repairs. The prompt requests a minimal action object; the reused parser
  retains its existing optional confidence/rationale contract and validates those fields.
  Action validity is not a separate measure of perfect adherence to minimal-output wording.
- Fake-only attempt/token/cost reservations before response invocation; missing usage,
  reservation overruns, exhausted budgets and five consecutive transport failures stop
  the state machine. Byte counts and fake prices are explicitly not real token accounting.
- Fixed-history conditional action loss with exact optimal continuation, checked against
  exhaustive tiny positive/zero-grid examples and tie/final-visit cases.
- Full closed-loop fake trajectories with independent shared exogenous noise. Tests show
  that different actions may produce different histories while paired noise cancellation
  still agrees with the analytic allocation decomposition.
- Cached-raw-response environment replay that does not invoke even the fake provider;
  a separate full fake-recipe regeneration check; independent reward reconstruction from
  saved outcomes; complete error denominators and semantic tampering detection.
- Preplanned request denominator, append-only raw capture before execution, and caught-
  interruption reporting with not-attempted requests retained. A hard kill is not silently
  labeled a completed run; the preplan/raw log and supervisor receipt remain evidence.
- A new resource supervisor and same-machine copied-checkout installation/import/run/
  replay check. No live adapter or credential lookup exists; live entry always raises.

## Final verification evidence

| Check | Result | Evidence |
| --- | --- | --- |
| Full CPU regression | 151 passed, no skips; includes 42 pilot tests | `tests_e26db5e762c1406085e86e00b315e660.log` |
| Static checks | Ruff lint passed; all 42 Python files formatted | Final local command output; no source edits afterward |
| Frozen inputs | v5 624 files / 961,668,502 bytes, both supplemental bundles passed | `verify_cbec938458e449bf99c999531371a31c.log` |
| Explicit offline run | 24 synthetic worlds, 432 probes, 1,152 closed-loop steps | `run_f937903c71bc4d7784f7be214a3bc014.log` |
| Explicit final replay | All probes/steps, raw events, metrics and accounting reconstructed | `replay_ca258f081d514392ab143bf4a7094c23.log` |
| Final portable check | Fresh cached-dependency venv; isolated import from copied checkout; unrelated working directory; run/replay passed | `portable_1f62fc94af1946a1a9e44e6c2f85bd05.log` |

Final run:
`outputs/runs/20260911T191144_pilot_offline_b3439eff/` (22,135,608 bytes).
Its manifest and metrics hashes are recorded in [VERIFICATION.json](VERIFICATION.json).
The current 39-file active source inventory matches the run's provenance exactly.

The final portability copy is `.handoff_checks/pilot_c4af978aba49/checkout/`; installation,
isolated import and run/replay logs are in its parent. Seven substantive files reproduced
byte-for-byte against the named final run: `probes.jsonl`, `trajectories.jsonl`,
`raw_events.jsonl`, `metrics.json`, `worlds.json`, `fake_accounting.json`, and
`request_plan.json`. Timestamp/platform/provenance manifests are not asserted identical.
The copy uses the same Mac, an existing Python interpreter and a copied public package
cache. It proves neither another computer/Linux execution nor remote input download.

The failure fixture deliberately produced 480 invalid/fallback decisions among 1,152
closed-loop steps. All remain in denominators and raw logs. This is an injected test
pattern, **not a 41.7% failure rate for any actual agent**. The fake policy decodes both
formats, so its parity is likewise not a result about an LLM's language understanding.

## Resources, failed checks and implementation findings

Ten supervised commands used 141.022 seconds in total, including the failed attempt,
development tests and final reproduction checks; the cumulative allowance was 600 seconds.
The longest command was 41.836 seconds. Maximum recorded child peak RSS was 1,032.078 MiB
(not an OS-isolated aggregate-memory guarantee). Numerical libraries were single-threaded;
only one compute process ran at a time. Code review, implementation and documentation
time are not represented by these compute durations.

The first portability attempt stopped because the isolated uv executable was not on
PATH: `portable_298fbc8e666746a2aaf300b47de434ef.log`. The command-local PATH was corrected;
no global install or shell profile was changed. Both subsequent portability passes and
the original failed copy/log remain. Initial Ruff findings were formatting/import issues,
corrected before final lint. Hardware `sysctl` was sandbox-denied; `vm_stat` and measured
small-process memory checks were used. No hardware inventory precision is fabricated.

Review added conservative reported-overrun accounting, an explicit prompt hash gate,
preplanned interruption denominators, cached-response-only replay, and an installed-import
check in addition to script-path resolution. These are implementation hardening findings,
not post-hoc scientific hypotheses. Earlier development runs/test outputs are retained
but are not the release evidence cited above. The first pytest run used its default temp
directory; later tests keep their temporary copies inside the target project.

## What this has not established

No real LLM was called; no model trained, no GPU used, no service bought, no credentials
read/saved, no original adaptive project modified, and no Git commit/push or HF upload
performed. The new fake fixture does not revise the earlier CPU headroom conclusions.
It cannot show LLM failure/success, realistic clinical-language competence, pure native-
vector RL versus LLM effects, causal dose efficacy or autonomous treatment safety.

Provider tokenizer/prices/revision identity, live timeouts/rate limiting, complete live
interruption handling, randomized/repeated scientific request scheduling and Stage P/C
statistical analyses remain future implementation gates. Fixed/posterior classical
planners already exist for complete observations; masked/rounded likelihoods do not.
Do not treat the engineering fixture as a fresh scientific evaluation cohort.

## Recommendation and next owner decision

Proceed to **model/deployment and capped-call approval**, then a separately authorized
provider integration and offline preflight against its exact interface. Do not jump to
GPU or a large agent evaluation. A modest Stage P is a reasonable next question if the
owner accepts the limited within-model synthetic-interface claim and a hard cost ceiling;
this milestone by itself supplies no new reason to increase scientific compute spending.

Read [PILOT_OFFLINE_HANDOFF](../../docs/PILOT_OFFLINE_HANDOFF.md) for commands, restrictions
and next-agent implementation gates. All results are local `complete_local_unpublished`.
Future GitHub/HF destinations are unchanged and remain unfulfilled remote-delivery work.
