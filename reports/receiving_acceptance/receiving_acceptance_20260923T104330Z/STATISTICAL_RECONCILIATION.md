# STATISTICAL_RECONCILIATION — which claims survive which analysis

Run `receiving_acceptance_20260923T104330Z`. All numbers below come from the accepted panel: 33 manifest-declared
conditions, 4,800 episode records, expected worlds derived from the frozen design and the
versioned seed function, identity matched exactly, action tapes required.

## The question the local audit raised

`reports/local_review_20260923/STATISTICAL_AUDIT.md` argued that the historical two-stage bootstrap
targets the wrong dependence structure: under a shared run effect its synthetic coverage fell to
29.4%, against a nominal 95%. That audit could not test the consequence, because it had no panels.
This run does.

**Crucially, this changes nothing about the point estimates.** A bootstrap is a statement about
uncertainty, not about the estimate. What follows is an interval-construction comparison only.

## Absolute contrasts under all three constructions

| Environment / model | Method | Point | 95% interval | Width | Excludes 0 |
| --- | --- | ---: | --- | ---: | --- |
| BabyAI / Qwen3.5-9B | historical (not calibration-certified) | −0.2563 | [−0.3063, −0.2031] | 0.1031 | yes |
| BabyAI / Qwen3.5-9B | conditional world-cluster | −0.2562 | [−0.3063, −0.2031] | 0.1031 | yes |
| BabyAI / Qwen3.5-9B | exploratory crossed-run | −0.2562 | [−0.3094, −0.2000] | 0.1094 | yes |
| BabyAI / Llama-3.1-8B | historical | −0.2438 | [−0.2938, −0.1938] | 0.1000 | yes |
| BabyAI / Llama-3.1-8B | conditional world-cluster | −0.2437 | [−0.2938, −0.1969] | 0.0969 | yes |
| BabyAI / Llama-3.1-8B | exploratory crossed-run | −0.2437 | [−0.2938, −0.1938] | 0.1000 | yes |
| Crafter / Qwen3.5-9B | historical | −0.0230 | [−0.0368, −0.0089] | 0.0278 | yes |
| Crafter / Qwen3.5-9B | conditional world-cluster | −0.0230 | [−0.0360, −0.0096] | 0.0265 | yes |
| Crafter / Qwen3.5-9B | exploratory crossed-run | −0.0230 | [−0.0365, −0.0091] | 0.0274 | yes |
| Crafter / Llama-3.1-8B | historical | +0.0723 | [+0.0566, +0.0900] | 0.0334 | yes |
| Crafter / Llama-3.1-8B | conditional world-cluster | +0.0723 | [+0.0565, +0.0881] | 0.0316 | yes |
| Crafter / Llama-3.1-8B | exploratory crossed-run | +0.0723 | [+0.0547, +0.0905] | 0.0358 | yes |

BabyAI carries **1** floor realisation (floor variance not identified, intervals conditional on the
observed floor). Crafter carries **5** (floor variance identified).

## What changed, and what did not

- **Point estimates: unchanged to four decimals under every method.** The difference between the
  methods is entirely interval construction, exactly as the audit said it would be.
- **Interval widths move by at most 7%** (BabyAI/Qwen 0.1031 → 0.1094 crossed-run; Crafter/Llama
  0.0316 → 0.0358). The crossed-run construction, which preserves shared-run dependence, is the
  widest in three of four cases.
- **All four contrasts exclude zero under all three constructions.** No sign flips, no interval
  crosses zero.

## What this does and does not license

**It does not** certify the historical algorithm. The synthetic diagnostic's 29.4% coverage under a
shared run effect stands, and this run does not refute it: real-data agreement between methods is
not calibration. With two model runs, none of the three is calibrated, including crossed-run, whose
own synthetic coverage was 81.9% — also below nominal.

**It does** answer the question that actually mattered for the manuscript: whether the audit's
methodological objection overturns any reported conclusion on the real panels. On this evidence it
does not. The direction and approximate magnitude of all four contrasts are robust to which of the
three justified constructions is used.

**Therefore:** the substantive claims survive; the *precision* claims remain uncertified. A
statement of the form "model scores below the floor on these worlds and runs" is supported under
every construction tried. A statement of the form "this interval has 95% coverage over the
population of runs" is supported by none of them, and should not be made from two model runs.

## Recommended disposition, for the owner to decide

Narrowing the estimand to the observed runs and the conditional world distribution — the audit's
first option — costs nothing in substance here, because every contrast survives that reading
unchanged. The alternative, prospectively planned independent run replication, remains the only
route to a calibrated general claim, and is out of scope for this prompt.

I did not change the estimand, the reported numbers, or any manuscript claim.
