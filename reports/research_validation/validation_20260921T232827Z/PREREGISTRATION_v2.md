# PREREGISTRATION — corrected-harness re-measurement

Run `validation_20260921T232827Z`. Frozen **before any job of this re-measurement was submitted**
and therefore before any of its outcomes existed. Gate Z granted 2026-09-22
(`NO_CHARGE_AUTHORITY.md`, `GATE_Z_RELEASES.json`: 4 granted, 0 denied).

## Why this run exists

Three defects made the previous public-environment measurements unusable in part:

1. the fallback RNG was not bound to episode identity, so `random_valid` replayed one action
   sequence across worlds (Gate R);
2. `crafter.Env` never received the configured seed, so Crafter conditions ran on different worlds
   and were never paired (Gate E);
3. uncertainty ignored live-pipeline run-to-run variation, which is large (Gate D).

All three are fixed in the harness. This run re-measures on the corrected harness and, for the first
time, measures run-to-run variation prospectively instead of inferring it after the fact.

## Harness version under test

`HA_FALLBACK_RNG_VERSION=v2`, `HA_ENV_SEED_FIX=1`, `HA_EPISODE_SEED_BASE=c20260921`,
`HA_GENERATION_REPLICATE=0`. Result directories are tagged with all of these, so nothing from this
run can pool with a pre-fix artifact.

## Design

- **Models.** Qwen3.5-9B and Llama-3.1-8B at their recorded revisions, greedy, `max_tokens=512`,
  thinking disabled — the historical decoding settings, unchanged, so this is a repair of the
  harness and not a change of factor.
- **BabyAI.** 5 task families × 32 episodes = **160 paired worlds**; policies `benchmark`,
  `random_valid`, `expert`.
- **Crafter.** **128 episodes**, up from 32; policies `benchmark`, `random_valid`. The increase is
  chosen from precision, not from any outcome: at 32 episodes the paired interval on the withdrawn
  Crafter contrast was about ±0.021 wide against an effect of about 0.02–0.04, which cannot
  separate them. Four times the episodes roughly halves the half-width.
- **Same-condition replicates.** Every condition is run **twice on identical worlds** (run indices
  0 and 1, same seeds). This is the prospective replicate the previous phase lacked.
- **Floors.** Null-agent floors on the same worlds and the same harness version, CPU only; the
  Crafter floor is re-run at 128 episodes to match.
- **Serving order.** Each episode record now carries its per-worker dispatch index, worker pid,
  start time and wall duration, so dispatch order is recoverable when examining divergence.

## Endpoints

**Confirmatory, stated in advance:**

1. **BabyAI, model − expert floor**, paired within world identity. Worlds resampled stratified
   within task; replicate index resampled. This is the claim that survived the last audit and is
   being re-tested on the corrected harness.
2. **Crafter, model − random-valid floor**, paired within world identity, same resampling. This is
   the claim that was **withdrawn**; it is re-tested prospectively at a declared sample size. A null
   result is the expected honest outcome if the earlier point estimate was noise.

**Also prespecified:**

3. Same-condition reproducibility: the share of worlds whose action sequence is identical across the
   two runs of one condition, per model and environment. This is the Gate D endpoint.
4. Fallback invocation and exception counts per condition. Any condition with zero substitutions is
   reported as not measuring a fallback effect, whatever its difference from another condition.

## Analysis

Paired bootstrap, 2,000 replicates, seed 20260920, resampling worlds stratified within task
(BabyAI) and resampling replicate index. Reported as an interval with the estimand named.

**Multiplicity:** two confirmatory contrasts × two models = four comparisons, declared here and
reported together without adjustment; anything beyond them is exploratory and labelled.

**An interval covering zero means no detected difference at this sample size.** It is not
equivalence — no equivalence margin is prespecified and none will be claimed.

## Stopping rules

One pass at the sizes above. **No extension because an interval is unfavourable, and no repetition
until runs agree.** If the Crafter contrast covers zero it stays withdrawn, and this preregistration
is the record that the question was asked fairly. Failures, timeouts and truncations are retained
and reported in the denominators.
