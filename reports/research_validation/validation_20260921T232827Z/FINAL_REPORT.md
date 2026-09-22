# FINAL_REPORT — validation phase

Run `validation_20260921T232827Z`, executing commit `3e1bd1a` of `zt_0921`, against
`PROMPT_FINAL_VALIDATION_20260921.md` (`validation_completion_v1`).
Current status: `STATUS_CURRENT.md`. Every headline: `CLAIM_TO_EVIDENCE.md`.

## Completion status: `partial_with_blockers`

Gates Z, R, D, E, M and T are addressed with executed evidence, and the blocked re-measurement ran
after Gate Z was granted. **One item cannot be closed from preserved evidence** (closed-loop
expected utility and regret), and one cannot be closed at all here (the cause of live-pipeline
nondeterminism). Both are named below rather than absorbed.

## Verified fixes

| Defect | Fix | Discriminating evidence |
| --- | --- | --- |
| Release gate accepted absence of chargeback fields as proof of zero cost | positive applicable no-charge authority required; five insufficient substitutes refused **by name** | 66 rejection tests, incl. an endpoint that defeats prefix matching |
| Fallback RNG never bound to an episode (`_ha_episode_seed` read, never assigned) | identity stamped at environment construction from the same config the environment seeds from; seeded runs fail rather than share a stream; stream versioned | 11 tests on the **real wrapper**; negative control shows v1 collapses four identities to one stream |
| `crafter.Env` built without a seed, drawing its world from the global RNG | configured seed injected at construction | identical `_seed` and full-state fingerprints across **separate processes**, where both differed before |
| Expert-probe no-op check had no demonstrated detector | positive tamper control corrupting live state | detected 40/40 |
| Condition keys built from path patterns could collide | 12-factor condition identity; unparsable directories rejected | `paired_analysis.py` exits non-zero on incomplete panels |
| Completeness assumed | expected-episode manifests reject duplicates, gaps, corrupt JSON, missing progression | rejection path exercised |
| Uncertainty ignored task structure and run-to-run variation | task-stratified world resampling plus replicate resampling | expert floor 0.613 [0.600, 0.631] |
| Identification proposition claimed logs + a default suffice | explicit V\*/Q\* requirement as a remark; public environments make no regret claim | manuscript p. 7 |
| "Upper bound"/"lower bound" claims for the privileged expert | replaced with observed scores and information permissions | 4 edits |
| Counting repair requests presented as replay | 6,912 first actions and 2,730 repairs re-parsed from the journals | eligibility reconstructed; dispatched == eligible for all 9 models, both directions |
| Closed-loop steps counted, not replayed | 4,096 steps re-derived from raw replies | budget ledger, source labels, per-episode aggregates 128/128, 0 mismatches |
| Two analyses could disagree undetected | cross-implementation agreement test | 10 tests pinning point estimates, intervals and denominators |

## Results after the re-measurement

Gate Z was granted 2026-09-22 (`NO_CHARGE_AUTHORITY.md`). Design frozen in `PREREGISTRATION_v2.md`
**before** submission: 160 paired BabyAI worlds, 128 paired Crafter worlds, every condition run
**twice on identical worlds**.

| Endpoint | Result | Verdict |
| --- | --- | --- |
| BabyAI, model − expert floor | Qwen3.5-9B **−0.256** [−0.306, −0.206]; Llama-3.1-8B **−0.244** [−0.294, −0.194] | **holds** |
| Crafter, model − random-valid floor | Qwen3.5-9B **−0.022** [−0.037, −0.008]; Llama-3.1-8B **+0.073** [+0.056, +0.092] | **reinstated** |
| Live-pipeline reproducibility | outcome differs on 2/160 (Qwen) and 12/160 (Llama) BabyAI worlds; action sequence on 39/160 and 126/160. Crafter: 14/128 and 1/128 identical action sequences | **measured** |
| Fallback actually executed | Qwen3.5-9B: **0** substitutions in all six BabyAI conditions and 1 across 128 Crafter episodes; Llama 23–28 and 1,425 | **measured** |

**The Crafter claim was withdrawn and is now reinstated.** That sequence is the point, not an
embarrassment: the original evidence could not carry it (unpaired conditions, a floor inflated by
the RNG defect), so it was withdrawn; the defects were fixed; and a prospective re-test at four
times the sample supports it, with a point estimate about **half** the original. Had it come back
null it would have stayed withdrawn, and the frozen preregistration is the record that the question
was asked fairly.

## New findings

1. **Crafter was never paired.** `crafter.Env` draws `np.random.randint(...)` when seed is `None`,
   BALROG constructs it with none, and `reset(seed=)` does not reach it. Each condition ran in its
   own process and drew its own worlds — the harness recorded a seed the environment ignored.
2. **Crafter does not reproduce within a world**, even correctly seeded: identical seed, initial
   state and world RNG stream, and one action tape replayed twice diverges at step 8 of 40, because
   its dynamics iterate identity-hashed sets of objects. Canonicalising one call site moves first
   divergence to step 28 without removing it. A property of Crafter, reported not worked around.
3. **The live pipeline does not reproduce**, and the previous phase's "exactly reproducible" claim
   was measured on the null agent. Quantified prospectively above.
4. **Zero-substitution conditions cannot measure a fallback effect.** Qwen3.5-9B executed no
   substitutions at all; earlier "paired fallback contrasts" for it measured serving variation.

## Retracted, narrowed, or corrected

| Claim | Outcome |
| --- | --- |
| "32 paired Crafter worlds" | **withdrawn** — the pairing was bookkeeping the environment ignored |
| Per-episode seeding makes the public runs exactly reproducible | **narrowed** to the null policy |
| Qwen's fallback contrasts | **reinterpreted** as run-to-run variation |
| Privileged expert as an upper bound; memoryless expert as a lower bound | **removed** |
| Logs plus an executable default identify oracle regret | **withdrawn**; V\*/Q\* requirement stated |
| Live-environment planning corrupted the verifier | **withdrawn** — not reproducible on 40 worlds |
| Expert floor "solves 3 of 5, fails the other two" | **corrected** — one of the other two is solved occasionally |
| Zero floor ⇒ published numbers uninflated | **corrected** — the inference is not made, and the BabyAI floor is 0.013, not 0 |
| Pre-correction Crafter numbers | **not restated** — the reinstated figures come only from the re-measurement |

## Cost and resources

Gate Z granted on an allocation-specific confirmation from the account holder, recorded with its
scope and with the refused alternatives. Four GPU jobs (two BabyAI ≈ 45 min each, two Crafter ≈ 110
min each) on the assigned allocation; local loopback vLLM, offline weights, no external service.
Two jobs were killed while PENDing because LSF would not reserve on their pinned hosts and were
resubmitted elsewhere; both kills were mine and are in the ledger. Observed monetary cost is
recorded as **null, not zero** — a zero written by our own wrapper is not billing information.

## Manuscript readiness

39 pages, 0 errors, 0 undefined citations or references, inspected page by page. Assets regenerate
from validated inputs with machine-readable lineage, and stale references fail the build — which
caught 7 withdrawn macros during this run, and a mismatched Crafter floor size that two independent
analyses disagreed about.

Published to `zt_0922` (commit `446d3dc`) under separate owner authorization, after the work was
complete.

**This is not submission readiness.** Closed-loop expected utility and regret are not independently
verified and cannot be from what is retained; the cause of the live-pipeline nondeterminism is
unidentified; the nine-model historical panels were not re-run; and a claim that was withdrawn and
then reinstated within one phase deserves an author's judgement before it goes out. A clean build is
not an argument that the science is finished.
