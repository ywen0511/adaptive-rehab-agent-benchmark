# Scientific contract

Read `SCIENTIFIC_AUDIT.md` first: it resolves the original scaffold's conflation of
generator/filter, patientwise time splits/patient holdouts, and paired noise/identical
outcome paths. Fixed-schedule M1 with known parameters has an open-loop optimum. This
project tests representation and possible parameter-learning difficulty; it does not
assume current agents fail. The CPU implementation is documented in `CPU_FOUNDATION.md`.

## Research question

Evaluate whether access to structured vectors versus realistic language changes the
ability of an agent to make constrained sequential rehabilitation-practice decisions in
the same model-conditional simulated environment.

For a within-policy comparison, the independent variable is representation. Pair the
parameter/schedule/noise plan and action constraints. Observable histories may diverge
after different actions; compare identical fields at each actual history. Comparing
vector RL to a different language LLM also changes policy family/training and must be
labeled a system comparison, not representation alone.

## Evidence inherited from the adaptive project

- Stage 33 replaces the zero-centered model with equilibrium-baseline M1.
- Stage 35 finds simulated observable distributions representative with documented
  mismatches; it does not prove the model is true.
- Stage 36 supports population structural components but warns that episode-level
  predictive detectability is a different question.
- Stage 37 finds initialization family non-identifiable. Deterministic `z0=0` remains the
  primary convention; stationary initialization is required sensitivity analysis.
- Stage 38 shows classical gradient boosting can nearly match the Transformer on block
  prediction. M1 is competitive and interpretable, not universally prediction-optimal.

## Separation of questions

The project must keep three questions separate:

1. Can a model predict future recorded outcomes under recorded doses?
2. Can a model generate useful model-conditional counterfactual simulations under
   alternative actions?
3. Can an agent optimize a benchmark objective in that simulator?

A positive answer to one does not establish the next. In particular, observational M1
parameters are not identified causal treatment effects.

## Primary estimand

For matched simulated episodes, estimate the patient-paired difference in oracle regret:

```text
Delta_rep = regret(language policy) - regret(vector policy)
```

Report the mean, median, paired bootstrap 95% interval, seed-specific estimates, and
patient/task strata. Positive `Delta_rep` means the language interface has greater regret.

The vector and language agents should be capacity-matched where possible, but model class
is a separate factor. Required factorial labels are:

```text
representation x policy_family x information_condition x evaluation_split
```

## Negative results are valid

The benchmark must retain and report:

- no detectable representation difference;
- classical or non-LLM baselines outperforming LLMs;
- failure to beat nonadaptive schedules;
- excessive invalid-action or API-failure rates;
- sensitivity to initialization, action grid, or reward definition;
- simulation mismatch that invalidates a planned claim.

Do not redesign the benchmark after seeing test results to recover a preferred conclusion.
