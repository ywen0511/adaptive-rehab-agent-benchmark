# Environment specification

`SCIENTIFIC_AUDIT.md` and `CPU_FOUNDATION.md` specify the implemented subset and override
older recommendations below. No new physiology, adherence, transfer or causal effect is
introduced. Generator and belief filter are separate. The CPU generator applies the
impulse to the true pre-observation state, not to a filtered estimate.

## Primary unit

One episode represents one frozen patient-task trajectory. Task identity and empirical
visit gaps are fixed. At each decision point the policy selects the completed practice
dose for the upcoming task visit.

## Decision timing

The implementation must use this sequence:

1. expose observable history through the selected representation;
2. agent requests a dose from the current feasible grid;
3. environment records requested and executed actions;
4. propagate the previous post-impulse latent deviation across the scheduled gap;
5. generate the current observation using baseline, propagated deviation, requested
   same-visit dose direct term, and observation noise;
6. optionally update the internal filter for diagnostic/belief-state agents;
7. apply the learning impulse after the observation;
8. compute benchmark reward and advance the budget/clock.

The CPU convention is explicit cold start: visit 0, gap 0, `z0=0`, empty masked history.
Stationary-OU sensitivity samples initial variance `q*tau/2`. At visit t the just-elapsed
gap is known; later scheduled gaps are hidden. Horizon is disclosed as a benchmark
assumption. Warm-up-conditioned evaluation is deferred, not silently approximated.

## Parameters and sampling

Future full-study modes (not all implemented):

- `frozen_empirical_atlas`: sample copied patient-task fitted parameter rows for
  model-conditional evaluation;
- `hierarchical_population`: draw new task/patient effects from frozen hierarchy
  distributions using a recorded seed;
- `global_only`: use only global population parameters for simultaneous new-patient and
  new-task evaluation.

The CPU runner implements `synthetic` and `atlas_diagnostic` only. The latter selects
coherent seed-specific `descriptive_all` parameters and matched global noise. It is not a
new-patient evaluation. Population-draw and global-only suites are deferred. Do not call
atlas rows ground truth in a clinical sense; they are simulator parameters conditional on M1.

## Actions

Primary action is normalized completed dose `u >= 0`. Construct the discrete grid from
training-only support and freeze it in a generated config before evaluation. Recommended
initial grid candidates are training quantiles plus a prespecified zero-dose research
action, but the agent must verify support and report extrapolation.

Every step exposes an action mask. Configurable constraint behavior:

- `strict`: raise on invalid action, for development tests;
- `fallback`: execute the minimum feasible benchmark action, not a clinically safe treatment.

Never silently clip. Save both actions and the violation reason.

## Budget

The primary budget is specified in normalized-dose units and derived before test
evaluation. It must be identical across paired representations. Report total requested,
executed, remaining, and any infeasible request count.

## Reward

Primary utility is the unweighted mean of generated longitudinal outcomes under a hard
dose budget. Terminal outcome is secondary. This avoids the archived MAL prototype's
terminal-weight artifact.

Per-step reward is `y_t/horizon`. With known parameters and fixed visits this additive
objective is exactly solvable by open-loop dose-allocation DP. A privileged oracle uses
the same grid and budget, true parameters and full schedule, never future outcomes/noise.

Because M1 can generate a small fraction of negative Gaussian outcomes, preserve raw
generated values in the primary condition. A bounded-output sensitivity may clip or use a
bounded observation family, but it must not overwrite primary trajectories.

Reward code must be independent of representation and must not inspect agent rationale.

## Termination

Terminate after the frozen horizon or when no scheduled decisions remain. Truncation is
reserved for infrastructure failure and must not be scored as normal termination.

## Privileged information

The environment may place latent states and simulator parameters in a protected diagnostic
record for oracle calculation. They must not appear in standard Gym observations, prompts,
logs supplied to agents, or retrieval corpora.

## Required invariants

- exact-OU variance is nonnegative and agrees with the copied reference;
- `dt >= 0`, dose is finite/nonnegative, and first-gap behavior is explicit;
- observation precedes learning impulse;
- same episode/actions/seed gives bitwise or tolerance-documented replay;
- representation does not affect transitions or RNG consumption;
- action masks match budget and support constraints;
- no future values are present in observations.
