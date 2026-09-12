# Prospective local CPU extension — night_20260911_v1

Written before inspecting new allocation results. This is a prospective work plan for
exploratory diagnostics, not clinical preregistration. Earlier evidence remains in
`reports/feasibility_20260911/` and its original run directories.

## Reaudit and questions

Verified implementation exists for the unchanged scalar M1 generator/filter, exact
discrete oracle, lossless Track A, finite-prior planning, trajectory replay and independent
aggregate audit. Earlier receipts report 84 tests; these will be rerun, not assumed.
Evidence weaknesses: only 12 descriptive atlas episodes; two-candidate truth-in-support
prior and degenerate singleton misspecification; no language variations or clean-directory
installation receipt. Real agents, real clinical language, independent-patient validation,
remote delivery and clinical causal treatment validity remain unimplemented/unproved.

## Preplanned analyses

1. **Coverage/headroom.** Select 12 episodes per task (target 240 across all 20 tasks),
   without computing headroom during selection. Within task form length tertiles, median
   positive-gap halves and fitted `kappa*tau/D` halves by deterministic rank. This uses
   fitted parameters (which used outcomes), so it is allocation-result-blind, NOT blindly
   selected from raw outcomes or independently fitted test data. Visit each occupied
   cross-stratum once, preferring previously unselected patients; hash-order fill to 12.
   Save every eligible metadata row, selected list, thresholds/ranks, patient repeats,
   occupied/missed strata and reasons. Equal task quotas are a coverage sample, not a
   probability-weighted population estimate. No case may be selected for a large gap.
   Coherent fit seed 101; deterministic cold start; actual first available visits only.
2. **Factorial analytic screen.** Requested horizons 16/32/64; budget multipliers
   .6/1/1.4; positive training-dose quantile grids [.1,.5,.9], [.1,.25,.5,.75,.9],
   [.1,.2,.3,.4,.5,.6,.7,.8,.9], common quantum .05. Up to 6,480 related cases.
   Integer budget = clip(round(clip(round(train_median_units*T))*multiplier)), matching
   previous rollout conventions. Record actual horizons and grid collapse. Retain
   per-DP two-million-operation cap, aggregate two-billion candidate-operation cap and
   600-second limit including loading/verification. Preflight before solves; if predicted
   scale exceeds limits, reduce whole predetermined grid dimensions or report omissions,
   never keep only result-selected cases. No noise replications for noise-canceling gaps.
   Compare exact oracle, uniform, front/back loading and myopic same-visit maximization.
   Save direct/persistent terms for each schedule, their signed contributions to regret,
   absolute headroom, quantiles, threshold fractions (.01/.05, not clinical cutoffs),
   denominator <=1e-10 counts and task/length/gap/parameter strata. Summarize each factorial
   cell separately; variants are not independent patients. No population confidence claim.
3. **Prior robustness.** Synthetic only; unchanged M1 and reward. Use a 9-candidate
   interpolation family spanning the earlier two response profiles. Compare in-support,
   offset/out-of-support truth and narrowed 9-candidate misspecification; uniform versus
   nonuniform positive weights (no zero-probability truth trick); lower/higher noise and
   deterministic/stationary initialization. Fixed-prior and posterior planners have
   identical candidates, initial weights, schedule information and budget. Up to 72 worlds,
   4 seeds, 12 visits and 7 policies in vector, with exact view parity separately checked.
   Save all observations, raw actions, posterior/prediction diagnostics and replay plans.
   Also compare prior/posterior predictions on common uniform-policy histories to avoid
   conflating different executed actions with prediction improvement. Label this planner
   posterior-expected open-loop replanning, not Bayes optimal. Stop adding algorithmic
   complexity if broad atlas headroom is small; this branch diagnoses idealization only.
4. **Language materials, no LLM.** Seeded field ordering, alternate labels and round-trip
   float notation preserve information. Round historical outcomes to 1 decimal and hide
   selected historical outcomes as separate information-loss conditions with exactly
   matched vector masks/values. Do not alter budgets/action masks or silently impute missing
   outcomes into the existing planner. Save original canonical record, transformed record,
   masks, template/version/seed/change log. Test inverses, determinism, forbidden fields
   and no optimal-action hints. These are synthetic templates, not validated clinical notes.
5. **Engineering acceptance.** Rehashed tampering, failure denominators, planner/environment
   replay, independent metrics, strict input/revision failure and resource configuration
   rejection. Copy active code/config/tests/manifests into a new directory inside this
   project; install a fresh isolated environment using locked cached public packages,
   execute from a non-project cwd. First test code-only missing-input gates, then copy
   needed payloads without changing originals. Retain logs and exact source/dependency
   hashes. This is local macOS isolation, not another machine/Linux or remote download.

## Decision criteria (fixed before new results)

Broadly low absolute headroom (especially most cells below .01 and little beyond .05)
and strong simple baselines weaken the rationale for costly dose-optimization evaluation.
Substantial headroom concentrated in strata supports a *limited* diagnostic follow-up,
not choosing those cases as the population. Prediction gains without decision gains
weaken the need for complicated inference. Robust posterior decision gains support
parameter-learning as a model-conditional question, not automatic clinical treatment.
Exact representation parity supports the materials/software, not LLM competence.
Engineering failures must be fixed or clearly block the corresponding handoff claim.
No result automatically authorizes GPU, APIs, refitting, a new reward or publication.

## Resources, provenance and storage

Machine check: macOS arm64, 32 GB installed RAM; `memory_pressure -Q` reports 62%
system-wide free percentage. `sysctl hw.memsize` denied by sandbox; hardware profiler
provided memory size. Python 3.11.16 isolated .venv. One compute process, numerical
libraries one thread; no GPU/API/network experiment. Individual experiment <=600 s,
this authorization cumulative <=3,600 s, process tree RSS <=2,048 MiB; initial estimate
atlas <=900 MiB, prior run <=900 MiB. Enforce a shared ledger and supervisor timeout/RSS
guard; unfinished reservations count conservatively. Old 30-minute authorization ledger
is retained and is not reset. New limits apply only through this separately named tier.
No work-splitting to evade either per-run or cumulative limits.

New evidence only: `outputs/runs/<UTC>_night_<kind>_<uuid>/`; resource/acceptance receipts,
plan and final report: `reports/night_20260911/`; portable copies: `.handoff_checks/`.
Record configuration, selection, frozen input hashes, active code/dependency hashes and
failures. Existing outputs and every frozen reference/manifest remain unchanged.
No Git/HF upload, commit, permissions or credential operations. Remote revisions remain
unlocked and block remote input claims. New analyses after looking at results must be
written as separately dated exploratory amendments; never rewrite this plan as if planned.
