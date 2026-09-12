# Scientific audit: CPU foundation, not a completed clinical benchmark

Historical first audit, retained for its equation-level evidence. The newer substantive
experiments and scientific decision draft are in `FEASIBILITY_PROTOCOL.md` and
`FEASIBILITY_REPORT.md`; they do not overturn the frozen model or post-hoc provenance.

This audit supersedes conflicting statements in the earlier scaffold. It preserves M1,
the original source files, and the representation question. It does not introduce a new
fatigue, adherence, adverse-event, task-transfer, or causal-treatment model. No GPU or LLM
API is needed for this phase. Items requiring a new scientific decision remain explicitly
deferred rather than being invented to make the task harder.

## Evidence and corrections

All paths below are relative to the repository. `reference/adaptive_visit_ssm/` remains
byte-identical to bundle v5. The supplemental bundle is independent and hash checked.

| Finding | Evidence | Resolution |
| --- | --- | --- |
| Simulator state is not a filtered estimate | `reference/adaptive_visit_ssm/src/run_stage35_simulation_representativeness.py`, `simulate_episode` versus `filter_training_boundary` | True post-impulse state is `z_prior + kappa*u^0.5`. A separate estimator may correct its belief using the observed outcome. Observation noise must not feed back into the simulated patient. |
| Correct exponents differ from historical helper defaults | `results/stage33_equilibrium_model_migration/frozen_model_specification.json` under the frozen bundle | Use `g_o=.3`, `g_l=.5`; never infer constants from old defaults `.26/.34`. |
| Main source comparison uses patient-wide time blocks, not disjoint patients | `reports/38_classical_prediction_benchmarks.md`, `src/run_stage16_structure.py:load_patientwide_episodes`, Stage-34 `data_manifest.json` | Preserve the supplied `frozen_split` and normalization; do not reconstruct these from the older episode-level Stage-2 60/20/20 manifest. |
| The handoff lacked the actual Stage-34 table and seed-specific atlas table | Frozen `data_manifest.json` names the observation hash; `src/run_stage33_atlas.py:total_rows/summarize` defines seed-specific outputs | Copied two files into `reference/supplemental_stage33_34/`; the observation hash matches the earlier frozen manifest. No source file was moved or modified. |
| Descriptive atlas used all recorded outcomes | `src/run_stage33_atlas.py:all_observations/descriptive`, `reports/35_simulation_representativeness.md` | Atlas simulation is explicitly a descriptive, model-conditional engineering diagnostic. It is NOT a held-out-patient or prospective treatment evaluation. |
| Predictive test data have already been inspected | Frozen model spec `test_status`, Stage-33/38 reports | Do not call a new benchmark on those records an untouched confirmatory test. New policy selection/test protocol requires a separate freeze and honest post-hoc label. |
| Different policies can induce different histories | Direct consequence of the M1 action-dependent equations | Pair parameters, schedules and exogenous noise, NOT entire outcome trajectories after actions diverge. Render identical facts at the same decision history. |
| RL-versus-LLM comparison changes more than representation | Different policy classes and training procedures | Same-policy vector versus deterministic language decoding is the implementation control. A later RL/LLM contrast is a system comparison, not a pure representation causal effect. |
| Recorded completed repetitions are not prescribed treatment | Stage-33 spec: `D_interpretation=contemporaneous descriptive association` | Action means a hypothetical intervention on completed normalized dose inside M1 only. No adherence or real clinical benefit claim. |

## Central result: known-parameter fixed-schedule M1 is open-loop solvable

For visits `t=0..T-1`, let `a_t` be visit time, `u_t` the action and `z_t^-` the
pre-observation deviation. Under unbounded Gaussian identity observations:

```text
z_t^- = exp(-dt_t/tau) z_(t-1)^+ + eta_t
y_t = b + z_t^- + D u_t^g_o + epsilon_t
z_t^+ = z_t^- + kappa u_t^g_l
sum_t y_t = C(initial_state, schedule, noises)
            + sum_s [D u_s^g_o + w_s u_s^g_l]
w_s = kappa * sum_(t>s) exp(-(a_t-a_s)/tau)
```

The term `C` is independent of the actions. With known parameters, fixed schedule,
additive action-independent noises, action-independent support and a hard total budget,
the optimal schedule solves a deterministic resource-allocation problem. Finite dose
units admit exact dynamic programming. For continuous doses, exponents in `(0,1)` give
a separable concave allocation objective. The final visit has `w_(T-1)=0`: its practice
impulse cannot benefit a scored future visit.

This holds pathwise for the paired noise tape, including policies that adapt actions to
observations: every realized feasible action sequence is bounded by the same maximizer.
The oracle does not need future noise, realized future outcomes or a filtered state.
Its full schedule and true parameters are privileged, explicitly labeled information.

**Consequence:** observing the current hidden deviation has no incremental decision value
in this known-parameter, mean-outcome problem. Adding state estimation alone does not make
the control problem difficult. Unknown response parameters and an unknown future schedule
may create learning/planning value, but that is a separate hypothesis to measure, not an
established result. No conclusion about existing agents failing is possible yet.

The CPU implementation includes the exact schedule oracle and an independent brute-force
test. It does not silently add nonlinear physiology or a new reward to manufacture
difficulty. Normalized scores are null when oracle-minus-uniform utility is at or below
the configured tolerance; never divide by an arbitrary epsilon and imply a stable score.

## Decision timing and information contract

The first decision is an explicit cold start at visit 0, gap 0, `z0=0`, with no fabricated
prior outcome. Stationary-OU initialization is a sensitivity, with variance `q*tau/2`.
At visit t, the elapsed gap since the preceding visit is known. The next and later gaps
are hidden from ordinary policies. Episode horizon is disclosed as a design assumption.
Only completed history is visible. The action is chosen, current outcome generated,
then the learning impulse applied. Reward is `y_t/T`, so its episode sum is mean outcome.

The history window is finite and identical in both views. Integer task code, current
visit/gap/time, horizon, dose quantum and grid, remaining budget, action mask, past doses
and outcomes are the only policy fields. No patient/episode key, split, RNG seed, hash,
latent state or patient-specific parameter enters a policy view. The runner retains
identifiers and hashes separately for pairing and diagnostics.

At evaluation time, outcomes already observed in that rollout ARE legitimate feedback.
They must not be used to refit across test episodes, tune prompts, select models, or
construct retrieval corpora. “No test outcomes anywhere” is not a valid rule for a
sequential environment; “no future/cross-episode selection leakage” is the valid rule.

Track A uses a deterministic lossless visit-note grammar, not real clinician text and
not generated LLM prose. Its inverse parser proves field parity. Realistic Track B and
actual LLM policies are deferred. Zero-dose is an explicitly synthetic research option;
empirical grid preparation defaults to positive training support and reserves enough
budget for minimum dose at all remaining visits. A feasible action is not a medically
safe action.

## What this phase delivers and does not deliver

Deliver: exact scalar M1 generator and separate filter, seeded environment, masked vector
and Track-A views, strict action handling, simple schedules/heuristic, exact privileged
oracle, bounded CPU evaluation, local structured artifacts and provenance, source adapter
for explicitly descriptive atlas diagnostics, unit tests and a readable handoff.

Do not claim: trained RL, evaluated LLMs, genuine clinician-language performance, strict
new-patient/new-task generalization, external validity, clinical effectiveness, a validated
causal dose effect, or a complete GitHub/HF publication workflow.

Before a full primary study, the owner must approve a prospective policy evaluation plan
and decide whether to retain dose allocation as a parameter-learning/representation task
or develop a separately validated richer environment. No such expansion is implemented
in this phase. Existing evidence does not justify rejecting M1; it does constrain claims.
