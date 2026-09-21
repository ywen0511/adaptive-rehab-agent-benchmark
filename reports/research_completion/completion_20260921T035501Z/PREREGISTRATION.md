# PREREGISTRATION — paired public-environment evaluation

Run `completion_20260921T035501Z`. Frozen **before** any fresh model outputs were inspected.

## Why this run exists

The reviewed evidence evaluated every episode of every condition at a single fixed environment
seed, so each condition observed one world per task family and conditions were not paired by
episode identity. No interval computed over those episode files describes variation across worlds.
This run repeats the affected comparisons on genuinely distinct, reproducible, paired episodes.

## Design

- **Seeding.** Episode seed = SHA-256(base, environment, task, episode index, generation replicate),
  truncated to 32 bits; base `c20260921`. Independent of worker identity, completion order and wall
  clock. Episode *i* of a task is therefore the same world in every condition.
- **Pairing.** Conditions are compared within episode identity `(task, episode_seed)`, never by file
  or run order.
- **Environments/models.** BabyAI, five task families. Qwen3.5-9B and Llama-3.1-8B, the two models
  whose public-environment comparisons the audit flagged, at their recorded revisions with matched
  historical decoding settings (greedy, 512 max tokens, thinking disabled where historically
  disabled).
- **Conditions.** `benchmark` (BALROG's shipped fallback), `random_valid`, and `expert`
  (privileged: given the visibility map; reported separately and never as an equal-terms fallback).
- **Sample size.** 16 episodes per task = **80 paired worlds per condition**, chosen so that a
  paired difference of 0.15 in mean progression is detectable at conventional precision given the
  binary-ish per-episode outcome; not chosen by inspecting outcomes.

## Primary endpoint

Paired difference in mean episode progression between the `expert` fallback and the `benchmark`
fallback, computed within episode identity, per model. Reported with a paired bootstrap over
episode identities.

## Secondary endpoints

1. Paired difference `random_valid` − `benchmark` per model (no privilege involved).
2. Each model's own score under the shipped fallback, against the null-agent floor measured on the
   **same** paired worlds.
3. Expert-fallback exception rate, now instrumented, separating deliberate expert actions from
   exception-triggered fallback-of-fallback.

## Analysis and stopping rules

Paired bootstrap over episode identities, 2,000 replicates, seed 20260920, reported as intervals
with the weighting stated. Strictly opposite nonzero signs under a 1e-10 tolerance define a
reversal. **One pass; no extension conditional on the outcome.** A null or inconclusive result is
an acceptable answer and will be reported as such. Repeat generation, if any, is planned only to
estimate within-world variability and is labelled a separate factor.

## Declared deviations from the historical runs

Per-episode seeding and paired assignment are the intervention under test; everything else is held
at the historical settings. Any other change would be a separate factor and is not made here.

---

## Amendment 1 — 2026-09-21, before any fresh model output existed

**Change.** Episodes per task raised from 16 to **32** (80 → **160 paired worlds per condition**),
and the two Crafter comparisons (`benchmark`, `random_valid`) added alongside BabyAI.

**Reason.** Measured, not guessed: the historical ledger for this same model/environment pair shows
a three-policy BabyAI run completing in about nine minutes wall clock including vLLM startup. The
originally planned size was chosen conservatively against an unmeasured runtime; once the true cost
was known, the sample size was raised to buy precision. There is no compute ceiling in force for
this phase.

**Timing.** Recorded before any job of this phase was submitted and therefore before any fresh
outcome could be observed. It is a pre-outcome amendment on a feasibility ground, not a response to
a result. Everything else in this preregistration — endpoints, pairing, analysis, the single-pass
rule and the acceptance of a null result — is unchanged.
