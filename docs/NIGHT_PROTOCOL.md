# Expanded CPU protocol and interpretation boundary

This extension supersedes the *coverage and engineering status* of the earlier
`FEASIBILITY_PROTOCOL.md`, not M1, its reward or the original experiments. The prospective
plan is `reports/night_20260911/PLAN.md`; it is not rewritten after observing results.
`AMENDMENT_01.md` and `AMENDMENT_02.md` separately declare exploratory stronger-baseline
analyses. Read `reports/night_20260911/FINAL_REPORT.md` for the resulting recommendation.

## What was tested

- 240 allocation-result-blind selected episodes from 240 different patients and all 20
  tasks. Within-task length tertiles × positive-gap median halves × fitted kappa*tau/D
  halves; one hash-ordered, new-patient-preferred episode from each occupied stratum.
  All 240 cross-strata were occupied and covered. This is equal-task coverage sampling,
  not probability-weighted population estimation. Fitted parameter strata used all-data
  fits, so the selection is not independent of recorded outcomes in the broader sense.
- 16/32/64 requested visits × .6/1/1.4 budget × 3/5/9 requested quantile action grids:
  6,480 related analytic cases. Actual visits are truncated to recorded availability.
  The grids share quantum .05 and endpoints .1/.9 quantiles but are NOT strictly nested;
  differences reflect both number and placement of levels. No clinical dose recommendation.
- Exact budget allocation versus uniform, extreme front/back and myopic direct greedy.
  Myopic greedy equals front loading here and is explicitly redundant, not independent
  evidence. Direct/persistent contributions are independently reconstructed by convolution.
- Exploratory balanced-front: preserve uniform's dose multiset, arrange early-high;
  requires only disclosed initial budget, grid and horizon. Available as `balanced_front`
  in the ordinary runner. Privileged multiset reordering uses true retention coefficients
  and future schedule; it is an information upper bound, not an ordinary policy.
- Synthetic 9-candidate priors: 72 related worlds × 4 paired noise seeds × 7 policies ×
  12 visits = 24,192 transitions. Truth-in-support, offset-between-candidates and narrow
  support; uniform/skewed-positive weights; two noise levels and two initializations.
  These are synthetic robustness checks, not an empirical training-patient prior.

The synthetic family remains optimistic: an affine one-dimensional parameter family,
known M1 form/powers, correctly supplied noise scale, known baseline and correct iid gap
distribution. Out-of-support tests challenge finite candidate support, not arbitrary
off-manifold physiology. Forty of 72 worlds have no exact true candidate. Four noise
seeds are conditional Monte Carlo variation; neither 72 worlds nor their 288 seed repeats
are independent clinical patients. No scientific-population confidence claim is made.

## Decision interpretation

Known true parameters + known schedule + current additive-noise mean-outcome reward
admit exact open-loop allocation. Noise and initial state contribute an action-independent
term, so paired action-dependent gaps need no repeated noise simulation. An oracle does
not need future noise. Unknown parameters can make completed history useful for inferring
relative action values; unknown schedules introduce a different information deficit.

The finite-prior policy performs posterior-expected open-loop replanning, ignoring the
value of future information. It is NOT Bayes optimal. Therefore a negative feedback or
schedule contrast does not show that the *optimal* value of information is negative.
The known-parameter/unknown-schedule policy happens to match full oracle in the current
small synthetic matrix; this is not an identity for arbitrary schedules or budgets.

Compare fixed and posterior weights on the SAME uniform-policy histories/actions for
prediction RMSE. Both update each candidate's latent filter; only parameter-mixture weights
differ. Report this separately from decision gains on policy-induced histories.

Main difficulty evidence is absolute oracle regret, in simulated reps/sec, with cellwise
distributions, direct/persistent decomposition and simple-policy controls. .01/.05 thresholds
are sensitivity screens, not clinically important differences. Related factorial-case
percentages are descriptive counts, not patient prevalence estimates. Very small denominators
must remain visible; normalized scores alone are misleading.

## Representation conditions

`language_variants.py` implements a **separate materials API**, not unannounced changes
to the production Track-A parser. Six conditions: canonical, alternate labels, shuffled
fields, round-trip scientific-number formatting, one-decimal historical outcomes, and
seeded withholding of half the completed historical outcomes. The last two have matching
vector values/masks; missing values remain null in the shared transformed record, with
masked-zero storage only in the vector. No false observed zeros or automatic imputation.

64 hash-selected saved uniform-policy observable records produce 384 paired materials.
Save canonical and transformed records, change list, template version, seed, original
source-row key/hash and both views. Canonical originals are runner-only provenance and
must NEVER be included in an information-loss policy input. Empty histories may have
no actual information loss even in a loss-condition arm; the change list records that.

These are controlled synthetic templates, not validated clinical language. Existing
policies do not accept the masked-material schemas. A future missing-data policy requires
an explicitly documented masking/inference rule. Information-preserving materials can
be decoded to the original record for engineering policy checks. No LLM was called.

## Resource and version gates

This is a separate owner authorization: cumulative <=3,600 wall seconds of CPU experiments,
each <=600 s, process memory <=2 GiB, single compute process and single-thread numerical
libraries. It does not reset the previous feasibility allowance. Use `scripts/night_cpu.py`:
exclusive file lock, pre-reserved cumulative ledger, process-group timeout and passive
RSS checks. Interrupted reservations count conservatively. Do not delete/reset/copy the
ledger to gain new allowance. These are cooperative checks, not a malicious-code sandbox.

Atlas preflight: 222,807,234 DP candidate evaluations in total, per-case cap 2 million;
all 6,480 cases fit. Upper bound raised only for aggregate analytic work in this named
tier to 2 billion, not per-case or ordinary rollout caps. Estimated atlas memory 900 MiB.
No simulated noise repetitions were needed. Configs live in `configs/experiments/night_*.json`
and are hash-gated; altering a field requires an explicitly versioned analysis/config,
not silently expanding resource limits. Source/data hashes and failures are retained.

## Still requires owner decisions

No new physiology, fatigue/adherence/risk, changed primary reward, clinical claims, new
data purpose, patient-heldout refitting, real patient-text access, GPU/API use, cost or
publication is authorized. Decide whether the next study is a modest controlled-interface
robustness benchmark or a different, evidence-supported decision question. All-data atlas
diagnostics cannot become independent patient evaluation by renaming a split. Source
prediction splits remain patient-wide chronological and post-hoc; future policy selection
and test seeds/patients need a separately frozen approved protocol.
