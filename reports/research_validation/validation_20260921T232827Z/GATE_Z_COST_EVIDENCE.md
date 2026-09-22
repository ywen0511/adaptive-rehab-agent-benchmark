# GATE Z — zero-charge authority: NOT ESTABLISHED, live GPU work blocked

## Verdict

**Blocked.** The corrected release gate refused all four GPU requests
(`GATE_Z_RELEASES.json`). No new GPU job was dispatched in this run.

## What changed, and why the previous answer was wrong

The previous phase recorded that the scheduler exposes no chargeback fields to this account, that
no external paid service is contacted, and that prior jobs had run on this allocation — and treated
that as sufficient. `CostEvidence.check()` encoded exactly that: it required
`chargeback_fields_present is False` and nothing positive at all.

That is not evidence of zero cost. A scheduler that does not show a price has not told us the price
is zero; an allocation that bills silently looks identical from inside. And "no external API is
billed" is a statement about vendors, not about whether the owner's institution books a cost for
GPU hours. The two were conflated.

The gate now requires a **positive, applicable** statement, and names each insufficient substitute
so it cannot be quietly reused:

| Offered as evidence | Gate's response |
| --- | --- |
| Scheduler exposes no chargeback fields | refused — absence of visible accounting is not a statement of zero cost |
| Owner's standing instruction "must be free" | refused — a constraint on us, not a statement about the allocation's fees |
| Prior access to this cluster | refused — access is not billing information |
| Prior jobs ran successfully here | refused — that they ran does not establish they were free |
| No external paid API in the path | refused — says nothing about institutional charges |

Accepted instead: an allocation/account policy covering this account and queue, an administrative
statement from the operators of the allocation, or an explicit allocation-specific confirmation
from the responsible human — each with source, date, scope, and the accounts/queues/hosts it
covers, checked for applicability and for staleness (365 days).

## What is and is not established

**Established.** No operation in the prior runs could incur an *external* monetary charge: inference
was served by a local loopback vLLM, weights came from the offline cache with `HF_HUB_OFFLINE=1`,
no external service was contacted and nothing was downloaded but free TeX packages.

**Not established.** Whether the owner's institution books an internal cost for GPU hours on this
allocation. No policy document, administrative statement or allocation-specific confirmation is
held.

**Explicitly not claimed.** That past jobs *were* charged. This is an absence of evidence in both
directions; the gate fails closed because that is the safe direction, not because a charge is
suspected.

## Consequence for this run

- **Blocked:** re-running the two models' public-environment conditions on the corrected fallback
  RNG stream (Gate R), and any fresh model measurement.
- **Proceeding:** all CPU work, as §3 of the prompt directs — null-agent floors (no model, no GPU),
  environment replay, trajectory analysis, manuscript and delivery.
- Claims that depend on a model condition which cannot be re-run are narrowed or withdrawn in the
  manuscript with the blocker named, rather than left standing on superseded evidence.

## To unblock

Obtain one of the accepted forms above for account `kztrgg` on queues `gpu_large_shared` / `gpu_rnd`
covering hosts gc172/173/175/176/177/213/214, record it under `reports/research_validation/<run>/`
with its source and date (keeping any sensitive original in private staging), and attach it as the
`authority` field of the cost evidence. `evidence_audit/request_release.py` will then grant, and the
blocked re-measurements can run unchanged.
