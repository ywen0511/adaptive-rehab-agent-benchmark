# Feasibility evidence and handoff decision

Historical 12-episode/two-candidate evidence retained without changing its results.
The subsequent 240-patient, 9-candidate and language/portability extension is reported in
`../reports/night_20260911/FINAL_REPORT.md`; use `NIGHT_HANDOFF.md` for current status.

Date: 2026-09-11. Status: local exploratory CPU evidence, not a completed clinical or
RL/LLM benchmark. The recommendation is **do not start expensive GPU/LLM evaluation yet**.
The currently tested empirical dose-allocation problem leaves very little improvement
over uniform allocation. Synthetic examples show that unknown-parameter feedback can
matter, but a small classical planner already captures most of that gain in easy cases.
Neither finding establishes what existing LLMs can or cannot do.

## What the reaudit changed

The earlier milestone had 67 passing tests, a correct scalar generator/filter and a
working paired environment. It did not finish the research design. This goal added:

- finite-prior parameter inference with exact scalar Gaussian likelihoods;
- posterior-expected budget planning and fixed-prior action ablations;
- separately privileged parameter/schedule diagnostics, with ordinary policies isolated;
- substantive factorial synthetic and empirical-atlas headroom experiments;
- independent trajectory-to-episode/aggregate metric reconstruction, including CSV and
  paired summaries; rehashed incorrect aggregates now fail validation;
- posterior/prediction/action reconstruction during planner replay;
- preservation of malformed, string and nonfinite policy responses and their fallbacks;
- a separately labeled analytic longer-horizon sensitivity;
- latest manuscript provenance and three-bundle remote-download preparation.

`FEASIBILITY_PROTOCOL.md` states the scientific assumptions, hypotheses, information
matrix, data boundaries, resource limits and decisions requiring owner approval.

## Experiments actually executed

| Experiment | Design | Output run ID |
| --- | --- | --- |
| Pilot | 4 synthetic worlds × 2 seeds × 10 policies × 2 views × 12 visits; 1,920 transitions | `20260911T072017Z_cpu_information_pilot_v1_548bc7fc` |
| Information matrix | 48 related synthetic worlds × 4 seeds × 10 policies × 2 views × 12 visits; 46,080 transitions | `20260911T072037Z_cpu_information_feasibility_v1_80dcf0df` |
| Atlas matrix | 12 selected episodes/patients, 8 tasks, 3 budgets, 3 seeds, 7 policies, 2 views, 16 visits; 24,192 transitions | `20260911T072113Z_cpu_atlas_headroom_v1_cb3ea20e` |
| Post-hoc horizon sensitivity | Same 12 episodes × 4 requested horizons × 3 budgets; 144 analytic cases, no stochastic trajectories | `20260911T073059Z_analytic_horizon_v2_eeb85003` |

All directories are under `outputs/runs/`. The rollout matrices contain full observations,
raw requests/executions, outcomes, budgets, failures, inference diagnostics, privileged
replay plans, input/config/code hashes and independently checked metrics. No checkpoints
were trained and no model API was called. These outputs are local-only, NOT uploaded.

Recorded run times were about 0.50 seconds for the pilot, 9.78 seconds for the synthetic
matrix, 5.54 seconds for the atlas matrix and 0.99 seconds for the final analytic solve.
The initial timing fields precede the later strengthened validation pass, so these are
run-generation timings, not total agent work or full verification time. Main measured
RSS was about 522 MiB (synthetic) and 588 MiB (atlas), below the 1.5 GiB guard. Code
review/design/testing took much longer than these small numerical calculations.
Initial preflight memory estimates understated Arrow/table overhead; the final estimator
adds a larger fixed allowance and per-history cost. Actual measured limits were never
exceeded. This calibration changes preflight estimates, not saved experimental outcomes.

## Empirical atlas result

Mean exact-oracle minus uniform utility, in generated repetitions/second:

| Budget multiplier | 16-visit rollout | Up to 64 recorded visits, analytic |
| --- | ---: | ---: |
| 0.6 | 0.001971 | 0.003484 |
| 1.0 | 0.000753 | 0.001020 |
| 1.4 | 0.002055 | 0.003106 |

Every individual atlas case in both the 16-visit matrix and final 144-case sensitivity
had headroom below 0.01 reps/sec. The largest analytic gap was approximately 0.009166.
At requested horizon 64, actual observed lengths range from 25 to 64: no visits were
fabricated. At horizon 16 the analytic and rollout calculations agree after matching
the integer-budget construction. Mean headroom relative to the oracle's action-dependent
utility in the 64-visit conditions is approximately 0.15%–0.54%.

For these 144 related analytic cases, the same-visit `D*u^0.3` term contributes
87.9%–99.5% (median 96.4%) of oracle action-dependent value. This is computed as
`D*sum(u_t^0.3) / (T*oracle_action_value_per_visit)` from saved plans/actions. Its concavity
favors spreading dose, while the persistent term contributes relatively little in this
subset. This helps explain the near-optimal uniform baseline; it is not evidence that
the contemporaneous descriptive term represents a causal clinical benefit.

These numbers are a difficulty screen, NOT clinical meaningful-change thresholds. The
sample is only 12 outcome-blind hash-selected descriptive atlas episodes, not a random
clinical population or independent test set. Parameters were originally fitted on all
source outcomes, and the simulation starts from the specified cold-start convention.
Different grids, cohorts, warm-up histories or rewards may differ; they are not silently
covered by this result.

Random, extreme front/back loading and minimum-dose policies can look much worse while
uniform is almost optimal. Beating those weak policies alone would not show a difficult
agent benchmark. Oracle-minus-uniform normalization yields extremely negative scores
for some weak baselines because the denominator is tiny. Preserve those values, but use
absolute regret as the main feasibility scale; do not sell denominator amplification as
evidence of task difficulty.

## Synthetic information result

Illustrative preconfigured heterogeneous, shorter-gap, lower-noise, lower-budget cell
`h1_b12_g1_n0.25`:

- Oracle-minus-uniform headroom: **0.015766** reps/sec.
- Posterior vs fixed-prior planner, both with unknown future schedule: **+0.014854**.
- Remaining oracle gap after posterior planning: **0.000913**.
- Thus the small planner closes about **94.2%** of uniform-to-oracle headroom in this cell.
- Revealing the schedule to the posterior planner adds only **0.000493** in this cell.

At the higher-noise counterpart, feedback gain is **0.005685**, with a four-seed
conditional bootstrap interval approximately **[-0.000647, 0.012016]**. With stationary
initial uncertainty it is **0.003027**, with interval approximately **[-0.009675, 0.013435]**.
These intervals are conditional Monte Carlo diagnostics, not reliable population inference.
Very narrow/zero-width intervals in low-noise cells occur because all seeds select the
same discrete actions and paired exogenous noise cancels; they do not indicate clinical
certainty or a large independent sample.

In the homogeneous-prior worlds, posterior and fixed-prior action choices agree and
feedback gains are zero. Some conditions have exactly zero oracle-minus-uniform headroom.
The `prior_misspecified` condition uses a fixed midpoint singleton, so its zero adaptation
gain is **structural by construction**: it is a no-support/degenerate-prior ablation, not
a broad empirical robustness result for misspecified Bayesian methods. A richer finite
out-of-support prior remains future work.

The examples use two engineered positive M1 parameter profiles and give their finite
candidate set to the ordinary planner, without revealing the true index. This is an
optimistic specification control, not a learned clinical prior. The planner ignores
future value of information and is not Bayes-optimal dual control. Extra information
need not improve this approximate method in each realized scenario; information-ablation
differences must not be interpreted as universally optimal values of information.

Both views gave the same decisions/trajectories within every matched policy condition.
That validates deterministic parsing/information parity, not natural-language competence.
No RL-versus-LLM or real-language comparison was executed.

## Verification and corrections retained

The current suite contains 84 passing tests, including independent reference agreement,
brute-force allocation, analytic-vs-generated paired regret, heterogeneous inference,
homogeneous no-feedback invariance, no hidden-truth lookup, parity, invalid-output
retention, resource rejection, tampered aggregate rejection and replay.
Ruff lint/format and source integrity checks are part of the final handoff gate.
Final verification passed 84 tests, Ruff lint/format, both complete rollout replays
(46,080 and 24,192 transitions), all metric reconstruction checks and all 144 analytic
reconstructions. A machine-readable receipt is in `reports/feasibility_20260911/verification.json`.

The original v5 bundle (624 files) and Stage-33/34 data supplement remain unchanged.
The latest EN/ZH Word documents were copied, never moved, into an independent manifest.
Documents-skill read-only content comparison identified expanded preprocessing and
sensitivity explanations plus removal of some old post-hoc wording. The frozen model
specification still records previously viewed test data; that historical limitation is
retained. No Word layout review or manuscript editing is claimed.

The first analytic run `20260911T072622Z_analytic_horizon_v1_83c4e0bb` applied scaling
before integer rounding. The rollout uses rounded base budget, then scaling and rounding.
That difference changes some budgets and prevented direct cross-checking. V1 is retained
as development evidence; V2 aligns the rules and is the report's analytic reference.
Neither file was overwritten. The extension itself is post-hoc, as stated before running.

The saved source snapshots predate later validation/packaging hardening; each manifest
records its exact source hashes. Those changes did not alter the reported successful
policy trajectories, which are rechecked using the final replay/audit implementations.
Do not claim a Git commit exists: the project has not been committed or pushed this goal.

## Remaining owner decisions and next work

1. **Scientific scope:** retain M1 as a transparent representation/parameter-learning
   testbed with honest near-optimal simple baselines, or pursue a different decision
   task supported by additional evidence. Do not invent fatigue, adherence, treatment
   risk or new rewards merely to make an agent fail.
2. **Evidence standard:** generated model-conditional policy evaluation versus genuinely
   patient-heldout model fitting and evaluation. The latter requires a separately approved
   split and training-only refitting/prior construction; existing all-data fits cannot
   establish it. The current CPU work does not freeze a final clinical/policy test cohort.
3. **Language scope:** controlled same-information text versus validated realistic notes.
   Realistic wording, missingness and numerical corruption need distinct conditions and
   appropriate matched vector controls. Real clinical-text access is not assumed.

Recommendation: review these choices before buying GPU time or evaluating real LLMs.
A future narrowly scoped LLM pilot could study parsing/decision robustness, but this goal
does not authorize it and the present evidence does not justify calling the empirical
dose-allocation task broadly difficult. Clinical validity and autonomous treatment safety
remain unestablished.

Private upload, credentials, immutable HF revision, independent Linux/clean-machine
download and remote reproducibility are unfinished. See `FEASIBILITY_HANDOFF.md` and
`REMOTE_STORAGE.md`. A project ready for the next local development step is not yet a
remotely delivered GitHub/Hugging Face release.
