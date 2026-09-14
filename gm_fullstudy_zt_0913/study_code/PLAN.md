# GM full-study execution plan (`gm_fullstudy_v1`)

Frozen before any model response was collected: 2026-09-12 (UTC).
Operator: zhengtaoyao (GM). Repository under study: `ywen0511/adaptive-rehab-agent-benchmark`
@ `1beeeff791f9fdaa758a57c74555476de1550055` (read-only checkout; never modified by this study).

## 0. Authority and deviations, stated up front

- The repository's owner contract (`AGENTS.md`, `docs/ZERO_COST_HANDOFF.md`,
  `configs/execution_policy.json`) locks real model calls, GPU use and study runs pending
  owner approval. **The operator explicitly approved running the complete study on GM
  hardware on 2026-09-12 and instructed that owner approval gates be skipped.** This study
  therefore runs outside the owner's execution-policy guard. It does NOT flip the owner's
  guard or edit any owner file. New code lives in this separate directory.
- Nothing from this study is uploaded to the owner's GitHub or Hugging Face repositories.
  All outputs stay on the GM filer under `rehab-fullstudy/runs/`.
- Compute is limited to the 4x A100-80GB GPUs of `dcwipphhgc213`. GPU stages run as
  self-terminating LSF jobs; no idle reservation is held.
- Model: open-weight `Qwen/Qwen3-8B` (local weights, pinned snapshot + SHA-256), non-thinking
  chat mode, greedy decoding. No paid API, no external data export.
- Scientific rules from `AGENTS.md` that are NOT waived: frozen references and splits are
  immutable; no future/held-out outcome leakage; vector and language arms paired at the
  episode and RNG level; raw output, parsed output, requested/executed action and fallback
  preserved; failures are outcomes, not exclusions; no causal or clinical claims.

## 1. Tier S: synthetic representation pilot (runs without private inputs)

Implements `docs/REPRESENTATION_PILOT_PROTOCOL.md` sections 4-8 with a real local LLM.
Owner functions reused verbatim: `pilot_offline.prepare`, `pilot_adapter.build_request`,
`audit_request`, `pilot_offline.conditional_scores`, `execute_reply`, prompt
`configs/prompts/pilot_task_v1.txt` (hash-checked).

- New seed namespace `gm_pilot_live_v1_eval` (study seed 2026091201), 24 worlds; separate
  development namespace `gm_pilot_live_v1_dev`. Collision with each other and with the owner's
  engineering namespace is asserted.
- Stages and hard attempt caps (protocol table): dev 8, P-primary 240 (48 records x
  J0/L0/L-label/L-order/L-number), P-repeat 96, C closed loop 576 (24 worlds x 12 x J0/L0),
  information loss 192 (J/L-round, J/L-missing). Total 1,112. No repair calls in Tier S.
- Per-attempt caps: 4,096 input tokens (checked before generation; oversize = stop, never
  truncate) and 512 generated tokens.
- Analysis exactly as protocol section 7: first-attempt invalid/failure rate L0-J0;
  tie-aware conditional action loss; paired closed-loop utility with action-dependent expected
  utility reconstruction; stratified paired bootstrap within the 12 design cells, 2,000 draws;
  information-loss difference-in-differences. Offline comparators: uniform, balanced-front,
  prior/posterior unknown-schedule planners, privileged oracle.

## 2. Tier A: patient-atlas benchmark (requires pinned private inputs)

Blocked until the operator's HF account can read
`adaptive-rehab-research/adaptive-rehab-inputs@ba9e1b0b...`. No substitute data is ever used.

### 2.1 Episodes
All 9,703 Stage-34 patient-task episodes (1,207 patients, 20 tasks). Simulator parameters from
the coherent `descriptive_all` atlas fit, seed 101 (`b, D, kappa, tau` per episode; global
`sigma, q`). Horizon `min(16, n_visits)`; frozen empirical gaps; per-task training-dose action
grid (`data.training_grid`, quantum 0.05, quantiles 0.1/0.25/0.5/0.75/0.9); budget = training
median units x horizon (multiplier 1.0). The source outcome column is never loaded for policy
episodes. This is the owner's `atlas_episodes` construction applied to all episodes.

### 2.2 Generalization splits (hash-based, outcome-blind, fixed before any rollout)
- Patients: SHA-256(`gm_fullstudy_v1/patient/` + uid) -> 20% test patients.
- Tasks: SHA-256(`gm_fullstudy_v1/task/` + task) -> 4 of 20 tasks held out (lowest hashes).
- Training pool = train patients x train tasks. 10% of it (hash) is validation.
- Evaluation sets:
  - `known_patient_task`: 1,000 hash-selected training-pool episodes (non-validation),
    evaluated on noise seeds never used in training;
  - `new_patient`: test patients x train tasks;
  - `new_task`: train patients x test tasks;
  - `new_patient_new_task`: test patients x test tasks.
- Evaluation seeds 101, 202, 303. Training/selection rollouts use seeds >= 10,000 only.

### 2.3 Policies (primary matrix: both representations, all splits, 3 seeds)
Sanity: `random_feasible, minimum_dose, uniform_budget, balanced_front, front_loaded,
back_loaded, last_outcome_heuristic, privileged_oracle`.
Decision agents:
- `m1_mpc`: owner's `posterior_unknown_schedule` finite-prior planner. Prior = up to 32
  deterministic k-medoid parameter candidates (log-space) from the split's training pool
  (task-level pool for known tasks; global pool for new tasks); for `known_patient_task` the
  episode's own fitted parameter vector is one of the 32 candidates (known-patient information,
  labeled). Gap distribution = empirical training-pool gaps on a 16-point quantile support.
- `vector_rl`: DQN and PPO on the vector observation over the masked task grid, trained only on
  training-pool episodes and training seeds; selected on validation oracle regret.
- `llm_direct`: task instructions + field dictionary + observation.
- `llm_pure_icl`: `llm_direct` + M1 equations and the split's finite candidate prior in context;
  the model must adapt from in-episode history itself.
- `llm_tool`: `llm_pure_icl` + the output of the M1 state-estimation/planning tool computed from
  the visible record only (posterior summary and the planner's recommended allocation).
- `llm_retrieval`: `llm_direct` + 4 nearest training-pool cases (same task when the task is known;
  training seeds only; case = early history features, dose schedule, achieved mean outcome).
LLM inputs: vector = JSON of the vector view; language = Track-A note. Same model, prompt
skeleton, decoding and limits across representations. One logged formatting repair call
(`configs/agents/llm.yaml`), then logged `uniform_budget` fallback.

### 2.4 Metrics and inference
Per `docs/EVALUATION_PROTOCOL.md`: utility, oracle regret, normalized score vs uniform
(null when denominator <= 1e-10), terminal outcome, budget use, invalid/repair/fallback rates,
tokens, latency; paired language-minus-vector differences; patient-cluster paired bootstrap
(2,000 draws) per split, every seed and pooled; strata by task, episode length, gap tertile.
Prediction and decision tables are separate.

### 2.5 Sensitivities (Phase 8)
- Stationary-OU initialization: full primary matrix.
- Track B (LLM agents, language only, paired with matched vector controls where information
  changes): shuffled/alternate labels, 1-dp rounded outcomes, seeded distractor sentences.
- Budget multipliers 0.6/1.4, coarse/fine grids, horizon 32, no-direct-effect (D=0),
  population-only parameters: non-LLM policies only (CPU).

### 2.6 Predictive track (Phase 4, separate tables)
Last outcome, penalized mixed-effects AR, histogram gradient boosting, GRU, LSTM, Transformer on
`stage34_observations.parquet` with the frozen chronological split (train/validation/test);
compared against the copied Stage-34 reference metrics.

## Deviation log (append-only)

1. 2026-09-12 21:53Z, Tier S run `20260912T215318Z_pilot_live_0f5ea4` (LSF 7174594): stopped at the
   development gate after 8 dev calls. The runner's gate wrongly treated one well-formed but
   off-grid action (`{"normalized_dose": 0.75}`, 7/8 valid) as a formatting failure. All 8 replies
   were schema-conformant JSON with finish_reason=stop. Fix: the gate now tests formatting only,
   matching protocol wording. No prompt, model, decoding or evaluation-world change. The failed run
   is preserved. Its 8 development replies are reused (request hashes verified) by the rerun, so the
   1,112-attempt cap is not exceeded.

2. 2026-09-12 22:02Z and 22:15Z: `dcwipphhgc213` reset twice (no clean shutdown record), each time seconds
   after a vLLM batch started on its GPU 1. The same pilot completed on GPU 0 (run
   `20260912T222916Z_pilot_live_fab11e`). The interrupted runs are preserved with `interruption.json`.
   The operator then moved the study to `dcwipphhgc174`/`dcwipphhgc175` (A100-40GB), with at most
   4 GPUs in use at any time and real runs only.
3. 2026-09-12 23:05Z, Tier A LLM primary (`runs/eval_v1_primary_llm`): step-0 prompts for
   llm_pure_icl/llm_tool reached ~6,950 tokens (32-candidate prior JSON). They grow as history rows fill,
   so the initial 7,000-token input cap would have silently turned late-step calls into
   not-sent/fallback artifacts. All 4 shards were stopped during step 1. The cap was raised to 12,000 input
   tokens (max_model_len 12,288), and the shards resumed from saved step files without repeating any saved call.
   Greedy outputs for prompts that fit under both caps are unaffected. No call had yet been refused
   (step-0 fallback count 0).
3b. 2026-09-12 ~23:50Z: LLM step time rose from ~17 to >30 min, consistent with prefix-cache eviction on 40GB
   GPUs (~5k-token shared prior blocks interleaved in arbitrary order). After step 1 completed, shards were
   restarted with prefix-sorted dispatch: identical system prompts adjacent, results restored to original
   order. Prompts, model and decoding are unchanged. Batch composition can alter GPU numerics slightly
   (the pilot showed 94-96% identical raw text on repeated calls); this is recorded as normal serving
   nondeterminism.
4. Phase-8 CPU sensitivities run the vector representation only (non-LLM policies decode both
   representations to identical actions; verified in the primary matrix). vector_rl is excluded
   where its trained action/horizon limits (<=5 levels, <=16 visits) are exceeded (grid_fine, horizon_32).
6. 2026-09-13 ~16:40Z: the v1 stationary-initialization LLM run (3 seeds) was stopped at step ~2 by operator
   reprioritization (`runs/eval_v1_stationary_llm/SUPERSEDED.json`). All publication follow-ups (v2) use seed 101
   on the full 4,352-episode test set: repair ablations, 7 extra backbones, high-headroom budget regimes,
   thinking mode, stationary, and Track B. The synthetic Tier-S pilot and fake-backend engineering checks are excluded
   from the paper (operator rule: real models and real data only).
7. 2026-09-13 ~21:00Z: `dcwipphhgc174` became unavailable (LSF `unavail`, no ping) during `abl_constrained`. Its
   shards showed LSF `UNKWN` and were evicted by the driver. The operator chose to stay on gc174/gc175 only.
8. 2026-09-14 02:08Z: operator ordered all processes on gc174/gc175 stopped. The driver and all jobs were
   killed, and no processes remained on gc175 (gc174 down). Completed: v2 `abl_repair_none`. Partial and resumable:
   v2 `abl_constrained` (shard 0 complete). Not started: all other v2 experiments.
5. Neural predictive track and Tier-A LLM Track B use seed 101 (and 1 run per architecture seed)
   where stated in the report, to respect the operator's 4-GPU limit.

## 3. Outputs
`runs/<run_id>/` per stage: resolved config, code snapshot + hashes, model manifest, episode
plan (privileged), raw request/response JSONL, trajectories/episode metrics (Parquet), metrics
JSON, bootstrap draws seed, manifest with SHA-256 inventory. Final report:
`reports/FINAL_REPORT.md`. No clinical-use or causal claims.
