# BLOCKERS — closure_20260923T014046Z

Two items. One is a genuine evidential limit; one needs a sentence from the owner. Everything else
in all three prompts is either verified or explicitly dispositioned.

## 1. Cause of live-pipeline nondeterminism — `not_identifiable_from_preserved_evidence`

Under greedy decoding, re-running an identical model configuration on identical worlds changes the
executed action sequence on 39/160 (Qwen3.5-9B) and 126/160 (Llama-3.1-8B) BabyAI worlds, and
127/128 and 14/128 on Crafter. Divergence is present at the **first** action, before any harness
intervention.

**Why it cannot be resolved from what we hold:** the rendered request, the raw reply, the tokenizer
and decoding revisions, and the batch composition were never written for those runs. Batching
altering floating-point reduction order is consistent with the pattern but is not evidenced by
anything retained.

**Alternatives attempted:** trace-level divergence localisation (done — it locates the divergence
but cannot attribute it); per-episode dispatch instrumentation (added). Dispatch index, worker pid
and timing are **not** raw-request or batch provenance, and are not presented as such.

**Consequence:** the manuscript reports that the live system does not reproduce and asserts no
mechanism. **Smallest external input needed: none.** It needs a fresh run under the richer logging,
not a decision.

## 2. Publication of this run — pending authorization

The closure prompt authorizes publishing *the prompt and routing updates*, and directs that a past
single-run approval is not blanket future authority. The `zt_0922` approval covered that run.

**Nothing from this run is committed or pushed.** Local delivery is complete and upload-ready.
Sanitized allowlist: `reports/evidence_closure/<run>/`, `evidence_audit/`, `harness_attr/`,
`followup24/` and `paper2/`. Excluded: `outputs/` (raw episode records, quarantined mistagged runs,
restricted staging) and the recovered atlas, which stays where it is and is referenced by hash.

*To unblock:* a branch name and account, as before.

## Resolved this run (previously blockers)

| Item | Resolution |
| --- | --- |
| Closed-loop atlas "not retained" | **found** outside the benchmark repository, byte-identical, identity established |
| Closed-loop expected utility and regret unverified | **verified** — 256 metric rows recomputed to 1e-9 |
| Gate Z authority | **reused** with attribution per §3; no new GPU dispatch needed |
| Crafter floor variance unidentified | **identified** — 5 realisations; the contrast survives |

## Accepted limits, not blockers

- The two-model closed-loop panel has no fallback executions, so it cannot validate fallback failure
  paths; fixtures cover the implementation only.
- Different-machine / different-OS acceptance was not attempted; only same-host clean-directory.
- Nine-model historical panels were not re-run and are not claimed under the corrected protocol.
