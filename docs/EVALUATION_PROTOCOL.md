# Evaluation protocol

The matrix below is a future full-study specification, NOT an executed experiment.
`NIGHT_PROTOCOL.md` is the latest implemented CPU study. Any no-direct-effect, bounded
observation/reward, new-patient refitting or realistic-clinical-text extension mentioned
below requires separate owner approval; this night goal does not authorize it.
The current CPU subset and its caps are in `CPU_FOUNDATION.md`; scientific corrections
are in `SCIENTIFIC_AUDIT.md`. No RL/LLM comparison or confirmatory conclusion exists yet.

## Experimental matrix

At minimum evaluate:

```text
representation: vector, language_track_a
policy: random, uniform, heuristic, m1_mpc, vector_rl, llm_direct, llm_tool
initialization: deterministic
split: known_patient_task, new_patient, new_task, new_patient_new_task
seed: 101, 202, 303
```

Then add stationary initialization and language Track B as sensitivities.

## Pairing

Create an immutable `episode_plan.parquet` before policy evaluation. Each row identifies:

- benchmark episode ID;
- simulator-parameter draw ID;
- visit schedule ID;
- process-noise seed;
- observation-noise seed;
- language-render seed;
- task, horizon, action grid, and budget configuration IDs.

All representations and policies use the same episode plan. Environment randomness must
be counter-based or pre-generated so different policy code paths cannot shift later noise
draws merely by consuming the RNG differently.

## Splits and leakage

Source Stage-33/34/38 uses patient-wide CHRONOLOGICAL splits, not patient-disjoint splits.
Use its actual Stage-34 `frozen_split` and training-normalized dose values. Do not replace
them with Stage-2 episode-level boundaries. Descriptive atlas parameters used all source
outcomes and cannot serve as evidence of strictly held-out patient prediction.

Fit normalizers, action grids, retrieval indexes, language examples and thresholds using
only the specified training subset. Validation may select methods; freeze before a future
final policy test. Existing source tests have already been inspected and must be labeled
post-hoc. A new policy split/generalization plan requires explicit approval and provenance.

Future LLMs may use generic pretraining knowledge, but not held-out retrieval cases,
fitted held-out parameters or future target answers. Past outcomes observed inside the
current evaluation rollout are legitimate feedback in both views. They must not leak
across test episodes into model/prompt selection or training.

## Selection protocol

Before final test evaluation, save and hash:

- resolved experiment config;
- selected policy checkpoints;
- prompt templates;
- retrieval corpus manifest;
- action grid and budget;
- random seed list;
- metric implementation version.

Any post-test method change requires a new explicitly post-hoc experiment label.

## Metrics

For episode `e`, define:

```text
utility_e = mean_t(y_e,t)
regret_e = utility_oracle,e - utility_policy,e
denominator_e = utility_oracle,e - utility_reference,e
normalized_score_e = (utility_policy,e - utility_reference,e) / denominator_e
                     if denominator_e > tolerance, otherwise null
```

Do not hide negative or greater-than-one normalized scores. Report the numerator,
denominator and count of defined scores separately. The CPU oracle has known parameters
and full schedule, uses paired noises, and does not observe future noise/outcomes.

Required aggregate metrics:

- utility, regret, normalized score, and terminal outcome;
- paired language-minus-vector differences;
- 95% patient-cluster bootstrap intervals;
- action distribution and dose timing;
- budget use/unspent budget;
- invalid, repaired, fallback, API-error, and truncated-episode rates;
- wall time, tokens, and cost;
- prediction RMSE/NLL/calibration for agents containing predictive components.

Required strata:

- task;
- patient support/episode length bins;
- short/medium/long gaps;
- known versus new patient/task;
- deterministic versus stationary initialization;
- language corruption type/severity;
- seed.

## Statistical discipline

- Patient is the resampling cluster.
- Use paired bootstrap draws for representation and policy contrasts.
- Save all draws or a deterministic seed sufficient to recreate them.
- Report effect sizes and intervals, not only p-values.
- Mark the primary contrast before test evaluation.
- Treat extensive subgroup analysis as exploratory unless preregistered.

## Required robustness checks

- action-grid granularity;
- budget level;
- horizon length;
- deterministic versus stationary initialization;
- bounded-output observation sensitivity;
- removal of same-visit direct effect `D`;
- population-only versus patient/task effects;
- language paraphrase stability;
- missing/rounded/distractor language fields;
- API retry/failure policy.

## Interpretation

Prediction metrics and decision metrics must appear in separate tables. An agent can have
better prediction but worse decisions, or vice versa. The report must not infer clinical
benefit or causal dose response from simulator reward.
