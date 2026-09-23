# Statistical audit: what the intervals actually support

This is an exploratory extension of the prospectively recorded local audit plan.
No empirical model/floor contrast was recomputed: the raw panels are not available
here. Historical numbers remain unchanged. The issue is uncertainty scope, not
proof that any reported model difference reverses sign.

## Why matching an estimator's algebra is insufficient

Let Y[r,i] = mu + W[i] + U[r] + E[r,i], with N worlds, R runs, shared run
effect U, and independent cell noise E. A run/world average has variance
Var(W)/N + Var(U)/R + Var(E)/(NR). For model-minus-floor, covariance terms
depend on the actual pairing design.

The historical two-stage algorithm first resamples observed world means, then
resamples replicates separately within each selected world. The world means already
contain cell noise averaged across runs; the inner stage adds another component.
Conversely, choosing a different run index independently in each world destroys
shared-run dependence and misses the Var(U)/R term. Therefore an interval can be
conservative in one setting and anti-conservative in another.

The alternative `world_cluster` method resamples paired world-level replicate
means, conditional on observed run effects, assuming independent world clusters.
`crossed_run` resamples whole model/floor runs across all selected worlds. The
latter preserves shared-run structure but can overcount interactions and is NOT
calibration-certified with two model runs. Neither method is a retroactively
preregistered replacement. Both are supplied for sensitivity analysis.

The general crossed-data issue is consistent with Art Owen's primary methodological
paper, [The pigeonhole bootstrap](https://arxiv.org/abs/0712.1111). That paper does
not validate this particular study or establish its serving-stack dependence.
The analytical argument above and diagnostic below are local.

## Bounded known-null diagnostic

Saved configuration/output: `statistical_diagnostic.json` and
`checks/statistical_diagnostic.log`; resource receipt: `checks/resources.jsonl`.
Seed 20260923; 160 trials per case; 64 worlds; two model and five floor replicates;
399 bootstrap draws. True unconditional contrast zero. Gaussian synthetic values
are not clinical or game-score simulations. Runtime approximately 5.4 seconds,
peak process-tree RSS approximately 32.3 MiB, one numerical thread.

| Synthetic condition | Historical two-stage | Conditional world | Crossed-run diagnostic |
| --- | ---: | ---: | ---: |
| Independent cell noise | 156/160 (97.5%) | 148/160 (92.5%) | 160/160 (100%) |
| Additional shared run effect | 47/160 (29.4%) | 38/160 (23.8%) | 131/160 (81.9%) |

These are empirical coverage frequencies for the unconditional null, NOT real-data
p-values. The conditional method is deliberately evaluated outside its stated
target in the second row to show why the targets cannot be conflated. With 160
trials, Monte Carlo uncertainty is substantial (roughly 1–4 percentage points
away from boundaries). A plug-in SE of zero at 160/160 is not exact certainty.
No method is certified by these two scenarios. More runs are not authorized by
this diagnostic.

The historical test's >=80% coverage threshold is a regression alarm, not nominal
95% calibration. Its documentation now says so. Replication does not necessarily
widen an interval: averaging can reduce noise even as variability becomes estimable.
The former test name incorrectly implied a width assertion; that name is corrected.

## Consequences

- Exact agreement on 160 BabyAI worlds does not prove zero population variance.
- Five Crafter floor realizations do not fix limited model-run replication.
- Historical intervals excluding zero remain algorithm-dependent, not accepted
  general run-level significance claims.
- A null-policy return is not the conditional fallback loss on another model's
  invalid states. The manuscript now states that distinction.
- The old fixed-panel and closed-loop results need separate acceptance; two-model
  Stage-D validation cannot certify the nine-model headline panel.

## Decision still required

Either narrow the final estimand to observed-run/world-conditional comparisons
with explicit assumptions, or prospectively plan additional independent replication
with richer logging and verified zero incremental cost. First recover existing
raw evidence and determine whether the choice changes substantive conclusions.
This is not approval to change the primary reward, add mechanisms or run more GPUs.
