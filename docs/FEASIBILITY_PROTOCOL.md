# CPU feasibility protocol and prospective study decision draft

The subsequent expanded CPU protocol is `NIGHT_PROTOCOL.md`. This file preserves the
earlier 30-minute authorization, tiny-sample design and its post-hoc horizon amendment;
do not silently treat its scope as the newer 60-minute night authorization.

Status: exploratory CPU protocol authorized by the owner on 2026-09-11; NOT a
preregistered confirmatory clinical/policy study. The source M1 equations and powers
remain unchanged. Unknown-parameter inference is implemented as a finite-prior diagnostic,
not as a newly validated patient model. Results may reject the motivating difficulty claim.

## Reaudit before extension

The prior 67 tests and frozen 624-file verification pass on reinspection. Implemented:
true generator/separate filter, exact privileged allocation, history renderers, seven
simple policies, local artifacts and trajectory replay. Missing: inference/planning,
empirical decision headroom beyond two atlas episodes, independent metric reconstruction,
actual RL/LLM agents, realistic text, final policy splits and remote handoff. The prior
completion report describes an engineering milestone, not a finished research design.

Specific weaknesses: hashes alone cannot detect consistently rehashed incorrect metrics;
oracle-vs-uniform normalization can magnify tiny gaps; threshold feedback is not a serious
parameter-learning baseline; equal template decoding says nothing about LLM understanding;
an oracle with parameters AND schedule cannot isolate why an ordinary agent loses.

Latest EN/ZH manuscripts are copied separately in `reference/supplemental_manuscript_20260911/`.
Read-only text comparison found expanded preprocessing/OU/sensitivity explanations and
removed post-hoc wording, not a new frozen causal treatment model. Frozen Stage-33
`test_status` still records previously viewed tests. That provenance remains binding.
No claim about Word pagination/layout is made; this was content inspection, not authoring.

## Questions and hypotheses

H1 allocation headroom: quantify exact oracle minus uniform, front/back-loaded and
fixed-prior planning utility. Report raw repetitions/second and action-dependent utility;
do not rely on a normalized score alone. Near-zero headroom argues against expensive
agent evaluation for this dose/horizon/budget design.

H2 parameter information: compare posterior and fixed-prior planning under the SAME
schedule information, candidates and constraints. Positive paired gain suggests a useful
feedback baseline in the evaluated synthetic worlds. Zero/negative gain is a valid result,
not evidence that all possible adaptive policies fail or feedback is inherently useless.

H3 schedule information: compare known-schedule vs unknown-schedule prior/posterior
planners; known-parameter unknown-schedule vs exact full oracle provides an additional
privileged diagnostic. These contrasts measure information advantages, not representation.

H4 robustness: cross budget, gap distribution, response heterogeneity, observation/process
noise, and initialization in small synthetic worlds. All sensitivity assumptions are
explicit configuration entries; none asserts clinical subtypes or changes M1 physiology.

H5 parity: within every identical policy/prior/privilege condition, vector and controlled
language must produce matching actions and trajectories with the same noise tape. Zero
gap is the desired software control. Actual text reasoning requires a later LLM study.

## Information and decision matrix

| Policy | Patient parameter truth | Actual future gaps | Outcome feedback for action |
| --- | --- | --- | --- |
| Uniform/front/back/heuristic | Hidden | Hidden | Only heuristic |
| Fixed-prior unknown schedule | Hidden; finite prior supplied | Hidden; gap distribution supplied | No |
| Posterior unknown schedule | Hidden; same finite prior | Hidden; same gap distribution | Yes |
| Fixed-prior known schedule | Hidden; same finite prior | Privileged diagnostic | No |
| Posterior known schedule | Hidden; same finite prior | Privileged diagnostic | Yes |
| Known parameters unknown schedule | Privileged diagnostic | Hidden; gap distribution | Not needed |
| Exact oracle | Privileged diagnostic | Privileged diagnostic | Not needed |

Ordinary policies never receive the true candidate index, episode/patient ID or future
outcome. All synthetic patients share a task code, preventing task code from trivially
revealing which parameter profile generated them. Diagnostic privileges are saved as
policy context, never inserted into ordinary observations. Pair every condition/view.

The finite-prior posterior uses exact scalar Gaussian likelihoods of completed outcomes
under the executed actions and elapsed gaps. Candidate-specific latent beliefs remain
separate from simulator truth. Equal candidate prior weights are fixed before runs. For
unknown iid future gaps, expected retention uses E[exp(-gap/tau)], NOT exp(-E[gap]/tau).
Planning maximizes posterior-expected separable remaining utility with exact budget DP,
then replans after the next observation. It ignores future value of information and is
NOT a Bayes-optimal exploration policy. Full cold-start history is required by this tier.

## Scientific units and data use

Synthetic worlds use explicit finite positive parameter profiles and iid schedules.
True-in-prior is an optimistic specification control; a misspecified-prior sensitivity
must be reported separately. These are engineered identifiability examples, not an
estimate of the patient population. Repeated budget/noise/schedule variants are related
worlds, not independent patients. Noise-seed uncertainty is conditional on this fixed set.

Atlas diagnostics preserve source identities internally, fixed gap sequence, taskwise
training-dose grid, deterministic cold start and coherent seed-specific all-data fits.
Outcome values are not loaded for rollout preparation. Descriptive fitting used all
source outcomes, so simulation on these rows is NOT independently held-out validation.
No patient split is regenerated and no real-data normalizer/model is refit in this phase.

Future draft choices requiring owner approval: model-conditional simulator evaluation
with separate generated development/validation/test seeds, versus genuinely patient-heldout
model fitting and evaluation. The former cannot imply the latter. For patient-heldout
claims, fit hierarchy/noise/preprocessing on training patients only; exclude heldout rows
from atlas/prior/retrieval/normalization and document the approved split separately.
Existing all-data atlas cannot satisfy that gate by relabeling rows.

## Fixed conventions and scope

Dose denotes hypothetical completed normalized repetitions, not a prescribed intervention.
Actions are positive in atlas and configurable in synthetic tests; budget uses integer
units with future-minimum reservation. Reward is raw y/T, no clipping or fatigue term.
Current gap known, current outcome generated after action, learning impulse afterward.
Deterministic zero initial deviation is primary; stationary OU is a sensitivity.
All policy exceptions/fallbacks remain in denominators; infrastructure failure stops the
run with failed status. No post-outcome repairs or external model calls.

## Resource plan before running

The old smoke/atlas commands keep their original caps. A separately named feasibility
tier may use up to 128 scenarios, 8 seeds, 16 visits, 12 policies and two views, but the
combined transition cap is 200,000; each full run has a 600-second wall limit and a
1.5 GiB process RSS guard. Preflight estimates transitions, DP work and artifact memory.
Pilot first (at most 8 scenarios/2 seeds), then at most one planned synthetic matrix and
one atlas matrix; bug-fix reruns are separately labeled and never overwrite evidence.
The complete local feasibility experiment budget is 30 CPU wall minutes, not repeated
per-batch permission. No code-only test is a substitute for those substantive matrices.

## Metrics and decision rules

Post-hoc amendment after the 16-visit atlas run: one analytic-only horizon sensitivity
checks 8/16/32/64 requested visits for the SAME 12 selected atlas episodes and three
budgets (at most 144 related cases). Actual horizon is capped at available visits and
reported. This separate command has a 120-second, 1.5-GiB, 100-million-total-DP-candidate
cap; the ordinary rollout horizon cap remains 16. It does not simulate agent trajectories
or refit anything. Saved oracle/uniform schedules are independently checked by direct
M1 impulse convolution. It addresses the short-horizon limitation; it is post-hoc and
cannot be pooled with the original matrix as a prespecified confirmatory test.

Primary feasibility scale: absolute oracle regret (repetitions/second). Also report
oracle-minus-uniform headroom, headroom relative to action-dependent oracle value,
distribution/median/range, budget utilization, invalid/fallback rates, and terminal utility.
Normalized scores remain secondary and null for near-zero denominators. Synthetic
parameter-learning contrasts use paired seeds averaged across the explicitly balanced
worlds, with seed-bootstrap intervals labeled conditional Monte Carlo uncertainty only;
no clinical-population p-value is justified. Atlas summaries cluster by actual patient;
deterministic schedules have noise-canceling paired regret, so more noise seeds do not
create new patient evidence.

Engineering parity tolerance is 1e-12 for replayed numeric traces. A provisional task
screen reports the fraction with raw headroom above 0.01 and 0.05 reps/sec (sensitivity
thresholds, NOT clinical meaningful-change cutoffs). Do not tune these thresholds after
viewing results. Enter expensive evaluation only after the owner reviews whether observed
headroom, nonadaptive-baseline strength, inference benefit and realism justify that cost.
Failure to clear this screen is a reason to reconsider task scope, not invent unsupported
dynamics. No automatic GPU/LLM launch is authorized under any result.

## Representation study draft

Track A holds all observable facts, numeric precision, history and permissions fixed.
Compare the SAME policy/model through both interfaces where possible; retain the parser
control. RL vs unrelated LLM is a system comparison with different learning/budget factors.
Track B formatting/distractors can test robustness at fixed information; missingness and
rounding additionally alter information and require separate matched vector corruptions.
No real clinical-note source or realism validation is available here. Do not call the
deterministic template a realistic language benchmark.

Freeze future policy/prompt selection, compute budget, corpus, input manifest, data/seed
assignment and primary contrasts before final runs. Any later change is a new exploratory
version, not a replacement result. The present work remains feasibility evidence only.
