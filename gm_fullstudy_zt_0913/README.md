# GM full study on the adaptive-rehab agent benchmark: branch `zt_0913`

Status snapshot: **2026-09-14 (UTC)**. Operator: `zhengtaoyao` (GM). Base: `main` @ `1beeeff791f9fdaa758a57c74555476de1550055`.

This branch adds, **without modifying any existing file of the repository**:

- `reports/receiving_acceptance_20260912_warren_gc213*/`: receiving-environment verification reports (Linux, GM Warren HPC).
- `gm_fullstudy_zt_0913/`: code, configuration, plan, aggregated results, logs and the LaTeX paper draft of the full
  benchmark study run on GM A100 GPUs. This README is its index.

> **Authority and scope.** The repository contract (`AGENTS.md`, `docs/ZERO_COST_HANDOFF.md`) locks real-model/GPU
> execution pending owner approval. After verification passed, the GM operator explicitly authorized running the full study
> on GM hardware and pushing this branch. The owner's execution-policy guard was **not edited**. The study code is a separate
> package that runs outside it. **Nothing was uploaded to Hugging Face.** Publication of any result still requires the
> benchmark owner's agreement on authorship and data-use permission (see Next steps).
>
> **Not in this branch (restricted or too large):** per-episode simulator parameters and real visit-gap sequences
> (derived from the restricted patient inputs), split priors/retrieval corpus built from them, raw per-step rollouts and LLM
> call logs (~3 GB), model weights. They remain on the GM filer under
> `/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/runs/` (paths listed below).

---

## 1. Environment

| Item | Value |
|---|---|
| Cluster | GM Warren HPC (IBM LSF 10.1), login `dcwipphhgc211`; shared filer `/data/rtxw01/nbak/robot_intel` |
| GPU nodes used | `dcwipphhgc213` (4x A100-80GB; GPU 1 reset the node twice under load, see §7); then `dcwipphhgc174`, `dcwipphhgc175` (4x A100-40GB each; GPUs 2-3 held by other users, so ≤2 project GPUs per node). Operator limits: **≤4 GPUs at once**, no idle holds, self-terminating LSF jobs only |
| OS / driver | Ubuntu 24.04 LTS, NVIDIA 580.105.08 (CUDA 13.0) |
| Verification env | uv 0.12.13, CPython 3.11.16, `.venv` from `uv.lock` (35 packages), bootstrap Conda env `envs/rehab_bench` (conda-forge only) |
| Study GPU env | `envs/rehab_gpu`: Python 3.12.14, vLLM 0.29.0, torch 2.13.0+cu130, transformers 5.17.0, numpy 2.3.5, pandas 2.3.3 (`logs/rehab_gpu_freeze.txt`). The owner's M1 noise tapes and trajectories hash **identically** under numpy 2.3.5 and the locked 2.4.6 |
| Main LLM | `Qwen/Qwen3-8B` @ `b968826d9c46dd6066d109eabc6255188de91218` (weights SHA-256 in `study_code/model_manifests/`), bfloat16, greedy, non-thinking chat mode |
| Other downloaded backbones (not yet evaluated) | `meta-llama/Llama-3.1-8B-Instruct`, `google/gemma-3-12b-it`, `Qwen/Qwen3-14B` @ `40c06982…`, `Qwen/Qwen3-30B-A3B` @ `ad44e777…`, `microsoft/phi-4` @ `2db69c1c…`; cached: Qwen3-1.7B/4B |

## 2. Receiving-environment verification (PASSED)

Reports: `reports/receiving_acceptance_20260912_warren_gc213/` (part 1), `..._part2/` (attempt 1, stopped: HF org
membership missing), `..._part2_attempt2/` (**final, passed**).

- Locked install, isolated import, `prepare_delivery.py status`, `runtime_workflow.py preflight`: pass.
- Pinned inputs `adaptive-rehab-research/adaptive-rehab-inputs@ba9e1b0b…`: 628 files fetched and hash-verified. Bundle
  verification passed with 624 files and 961,668,502 bytes.
- Runtime fixture `adaptive-rehab-runs@01850577…`: 6/6 hashes match the receipt; semantic replay passed with 0 new model calls.
- Repository tests with hydrated inputs: **218 passed, 13 skipped, 0 failed**. Tracked files unchanged.

## 3. Study design (frozen before responses; full text `study_code/PLAN.md`)

- **Episodes.** All 9,703 Stage-34 patient–task episodes (1,207 patients, 20 tasks), built with the owner's `atlas_episodes`
  construction applied to every episode (exact equality verified on the owner's own 12-episode selection). Horizon 16 real
  visit gaps; per-task training-split dose grid (quantum 0.05); budget = training median × horizon. Parameters come from the
  `descriptive_all` atlas fit, seed 101.
- **Splits** (hash-based, outcome-blind): 20% test patients, 4/20 test tasks. Evaluation sets: known patient–task (KPT)
  1,000 (fresh noise seeds), new patient (NP) 1,713, new task (NT) 1,270, new patient + new task (NPNT) 369. The training pool
  has 6,351 episodes (581 validation).
- **Representations.** Owner's Track-A vector JSON (`render_vector`) vs lossless language note (`render_language`), with identical fields.
- **Policies.** Owner baselines: random, minimum dose, uniform, balanced-front, front/back-loaded, last-outcome heuristic
  (threshold = median simulated outcome of training-pool uniform rollouts, 0.759), privileged exact oracle.
  **M1-MPC**: the owner's `posterior_unknown_schedule` planner with a split-specific 32-candidate k-medoid training prior
  (KPT adds the episode's own fit as one candidate). **Vector RL**: masked double-DQN and PPO trained on training episodes and
  seeds ≥10,000, selected on validation oracle regret (PPO selected). **LLM agents** (frozen prompts in
  `study_code/configs/prompts/`):
  - *direct*: task and field dictionary;
  - *in-context M1*: adds the M1 equations and the split prior;
  - *M1 tool*: adds planner output computed from the visible record;
  - *retrieval*: 4 nearest training-pool trajectories from 31,755 cases.

  Primary action protocol: strict parse → one repair turn listing the feasible doses → uniform-budget fallback.
- **Metrics.** Action-dependent expected utility, reconstructed two independent ways. Oracle regret, normalized score
  (null if the denominator ≤1e-10), invalid/repair/fallback rates, tokens. Paired language − JSON differences use
  patient-cluster bootstrap (2,000 draws), with seeds averaged within episode.
- **Integrity checks (all passed):** the additive-noise term is identical for every (episode, seed) across all policies,
  representations and protocols (max spread ≤1e-9); no policy exceeds the oracle; the vectorized simulator matches the
  owner's `DoseEnvironment` exactly (`study_code/tests/test_sim_vec.py`).

## 4. Experiment status

| Experiment | Run dir (filer `rehab-fullstudy/runs/`) | Status |
|---|---|---|
| Atlas build + splits | `20260912T221315Z_atlas_build_1f070f` | done |
| Priors + retrieval corpus | `20260912T222236Z_context_build_0be287` | done (`..._754be6` superseded: heuristic threshold fix) |
| RL training + selection | `20260912T224116Z_rl_{dqn,ppo}_*`, `rl_selection_v1.json` | done (PPO round 1350) |
| **Main matrix**: 10 baselines + RL + 4 LLM agents × 2 reps × seeds 101/202/303 × 4,352 test episodes | `eval_v1_primary_{nonllm,rl,llm}` | **done** (365,568 rollouts) |
| Non-LLM stationary init; 7 sensitivities (budget ×0.6/×1.4, coarse/fine grid, 32 visits, D=0, population-only) | `eval_v1_stationary_nonllm`, `eval_v1_sens_*` | done |
| Classical prediction track | `20260912T224905Z_predictive_classical_918164` | done |
| **Repair ablation: no repair** (seed 101) | `eval_v2_abl_repair_none` | **done** |
| Repair ablation: constrained decoding | `eval_v2_abl_constrained` | partial: shard 0/4 complete, others resumable |
| Repair ablation: generic repair; backbones (Llama-3.1-8B, Gemma-3-12B, Qwen3-1.7B/4B/14B/30B-A3B, phi-4); high-headroom budget regimes with LLMs; thinking mode; stationary + Track B with LLMs; neural predictors | `eval_v2_*` (queued in `study_code/ops/pipeline_v3.py`) | **not run** (stopped by operator 2026-09-14 02:08Z) |
| v1 stationary LLM (3 seeds) | `eval_v1_stationary_llm` | superseded (stopped at step 2) |
| Synthetic Tier-S representation pilot (1,112 real calls) | `20260912T222916Z_pilot_live_fab11e` | done; **excluded from the paper** (synthetic data) |

## 5. Results (held-out test splits)

All regrets ×10⁻³ reps/s (lower is better). Machine-readable: `paper/results.txt`, `paper/tables/*.tex`,
`results/analysis/*/summary_cells.csv`, `contrasts.csv`, `cross_condition.csv`.

### 5.1 Main decision results (Qwen3-8B, 3 seeds)

| Policy | KPT | NP | NT | NPNT | All |
|---|---:|---:|---:|---:|---:|
| Oracle (privileged) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| **M1-MPC** | **0.057** | **0.054** | **0.025** | **0.023** | **0.044** |
| Balanced-front | 0.583 | 0.563 | 0.655 | 0.639 | 0.601 |
| Vector RL (PPO) | 0.717 | 0.714 | 1.355 | 1.320 | 0.953 |
| Uniform | 0.980 | 0.973 | 0.834 | 0.820 | 0.921 |
| Random feasible | 47.177 | 47.643 | 47.144 | 47.114 | 47.345 |
| Front-loaded | 70.624 | 69.722 | 65.852 | 65.493 | 68.441 |
| Back-loaded | 86.768 | 85.903 | 80.783 | 80.149 | 84.120 |
| Last-outcome heuristic | 91.566 | 92.428 | 89.106 | 88.814 | 90.954 |
| Minimum dose | 214.937 | 212.065 | 218.705 | 217.171 | 215.095 |
| LLM direct (JSON) | 27.909 | 27.680 | 27.198 | 26.150 | 27.462 |
| LLM direct (language) | 44.623 | 44.325 | 46.292 | 46.165 | 45.124 |
| LLM in-context M1 (JSON) | 23.653 | 23.080 | 11.748 | 11.988 | 18.964 |
| LLM in-context M1 (language) | 44.718 | 41.880 | 46.694 | 46.712 | 44.347 |
| LLM retrieval (JSON) | 11.830 | 11.965 | 18.662 | 18.255 | 14.422 |
| LLM retrieval (language) | 20.912 | 21.235 | 16.874 | 16.614 | 19.497 |
| LLM M1 tool (JSON) | 0.057 | 0.054 | 0.025 | 0.023 | 0.044 |
| LLM M1 tool (language) | 2.688 | 3.248 | 4.900 | 4.540 | 3.711 |

Headroom is small: mean oracle − uniform 0.921 (median 0.347). The top-decile episodes (≥2.629) average 3.536.

### 5.2 LLM action diagnostics (all splits and seeds)

| Agent | 1st invalid | Repair ok | Fallback | Tokens in | Tokens out |
|---|---:|---:|---:|---:|---:|
| Direct JSON / language | 0.825 / 0.509 | 0.825 / 0.509 | 0.0000 / 0.0000 | 1397 / 1111 | 12.6 / 11.6 |
| In-context JSON / language | 0.891 / 0.415 | 0.891 / 0.415 | 0.0001 / 0.0000 | 7043 / 6743 | 11.8 / 11.5 |
| Retrieval JSON / language | 0.249 / 0.267 | 0.248 / 0.267 | 0.0008 / 0.0002 | 3564 / 3286 | 14.3 / 11.7 |
| M1 tool JSON / language | 0.000 / 0.129 | 0.000 / 0.129 | 0 / 0 | 7211 / 6937 | 14.4 / 11.9 |

Formatting was essentially always valid JSON; invalid actions are decision errors (off-grid doses, budget violations).

### 5.3 Language − JSON regret (95% patient-cluster CI; positive = language worse)

| Agent | KPT | NP | NT | NPNT | All |
|---|---|---|---|---|---|
| Direct | +16.7 [+14.9, +18.4] | +16.6 [+15.4, +17.8] | +19.1 [+17.4, +20.8] | +20.0 [+17.1, +23.0] | **+17.7 [+16.7, +18.6]** |
| In-context M1 | +21.1 [+19.4, +22.7] | +18.8 [+17.9, +19.7] | +34.9 [+32.9, +37.1] | +34.7 [+30.9, +38.6] | **+25.4 [+24.4, +26.3]** |
| Retrieval | +9.1 [+7.6, +10.6] | +9.3 [+8.4, +10.1] | −1.8 [−2.3, −1.3] | −1.6 [−2.4, −0.8] | **+5.1 [+4.5, +5.6]** |
| M1 tool | +2.6 [+2.3, +3.0] | +3.2 [+3.0, +3.4] | +4.9 [+4.6, +5.2] | +4.5 [+4.0, +5.0] | **+3.7 [+3.5, +3.8]** |

### 5.4 Action-interface ablation: repair vs no repair (seed 101; `results/repair_ablation_seed101_no_repair_vs_feasible_list.txt`)

| Agent | Regret, repair (JSON / lang) | Regret, no repair (JSON / lang) | Lang − JSON, repair | Lang − JSON, no repair |
|---|---|---|---|---|
| Direct | 27.6 / 45.1 | **6.8** / 29.4 | +17.5 [+16.5, +18.5] | **+22.6 [+21.5, +23.7]** |
| In-context M1 | 19.1 / 44.3 | **2.4** / 28.8 | +25.2 [+24.2, +26.3] | **+26.4 [+25.5, +27.4]** |
| Retrieval | 14.4 / 19.5 | 9.8 / 19.3 | +5.2 [+4.5, +5.8] | **+9.6 [+9.0, +10.2]** |
| M1 tool | 0.044 / 3.67 | 0.044 / 0.054 | +3.6 [+3.4, +3.8] | +0.011 [+0.006, +0.016] |

Reading:
- **The language penalty survives removing the repair turn** for every agent.
- Without repair, 58–84% of steps revert to the uniform fallback. So the LLM's *own* valid dose choices are worse than the
  fallback, and repair, which forces a model choice, increases regret.
- The M1-tool agent's language gap is almost entirely repair-induced.

### 5.5 Robustness (non-LLM, 3 seeds): regret

| Policy | Primary | Stationary | Budget×0.6 | Budget×1.4 | Coarse grid | Fine grid | 32 visits | No direct effect | Population-only |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Uniform | 0.921 | 0.921 | 2.122 | 2.244 | 0.602 | 0.735 | 1.292 | 3.289 | 1.004 |
| Balanced-front | 0.601 | 0.601 | 0.735 | 0.925 | 0.545 | 0.303 | 0.790 | 2.970 | 0.670 |
| M1-MPC | 0.044 | 0.044 | 0.059 | 0.079 | 0.027 | 0.036 | 0.103 | 2.293 | 0.031 |
| Vector RL (PPO) | 0.953 | 1.151 | 8.619 | 48.990 | 43.927 | n/a | n/a | 3.089 | 1.118 |
| Random feasible | 47.345 | 47.345 | 32.161 | 72.832 | 53.387 | 38.638 | 46.457 | 3.722 | 40.646 |

Top-decile headroom episodes (3 seeds): uniform 3.536, balanced-front 2.712, M1-MPC 0.076, PPO 3.088. LLM JSON/language:
direct 21.9/24.3, in-context 15.0/25.0, retrieval 17.1/11.8, tool 0.076/7.2.

### 5.6 Vector RL selection (validation oracle regret, 581 episodes × 3 validation seeds)

PPO **0.000772** (round 1350, selected), DQN 0.012656 (round 650), uniform 0.000999. See `results/vector_rl/`.

### 5.7 Prediction track (frozen chronological test split, 172,701 observations)

| Model | Block RMSE | Teacher RMSE |
|---|---:|---:|
| Histogram gradient boosting (this study) | **0.3133** | 0.2703 |
| Penalized mixed-effects AR (this study) | 0.3461 | 0.2767 |
| Last observed outcome (this study = reference, exact reproduction) | 0.4195 | 0.3151 |
| Transformer / M1 SSM / GRU / LSTM (copied Stage-34 reference) | 0.3496 / 0.3588 / 0.3761 / 0.3787 | 0.2370 / 0.2210 / **0.2026** / 0.2053 |

### 5.8 Excluded synthetic pilot (owner's representation-pilot protocol; not used in the paper)

Qwen3-8B on 24 synthetic worlds, 1,112 calls, no repair. Fixed-history first-attempt failure: J0 45.8% vs L0 8.3%
(L0 − J0 −37.5 pp [−43.8, −31.3]). Scientific-number notes: 100% failure. Closed loop L0 − J0 expected utility −0.028 [−0.048, −0.009].
Details: `results/excluded_synthetic_pilot/`.

## 6. Paper draft (`paper/`)

- `main.tex`, `refs.bib`, `macros.tex` (numbers generated from the tables), `tables/*.tex`, `figures/*.pdf`,
  `results.txt`, compiled `main.pdf` (7 pages, snapshot of 2026-09-13 17:40Z).
- **Included:** main results, LLM diagnostics, language − JSON contrasts, top-decile headroom, sensitivities, prediction track.
- **Not yet included:** §5.4 repair ablation (build was interrupted by the stop), all unrun experiments (shown as red
  `PENDING`), final narrative, author list (TODO).
- Regenerate: `python -m fullstudy.paper_build` (CPU). **The cluster cannot download the tectonic TeX bundle**
  (`relay.fullyjustified.net` blocked); compile on a machine with internet: `tectonic main.tex`.
- The bibliography only contains references whose details were certain; author lists that were not certain use "et al.".

## 7. Incidents and deviations (append-only log in `study_code/PLAN.md`)

1. Pilot dev gate initially treated an off-grid but well-formed action as a formatting failure. Fixed; the 8 dev replies
   were reused so the 1,112-call cap was kept.
2. **gc213 GPU 1 reset the whole node twice** (2026-09-12 ~22:02Z, ~22:15Z) seconds after large vLLM batches. The same
   pilot ran fine on GPU 0. **Please report to cluster admins.**
3. The LLM input cap was raised from 7,000 to 12,000 tokens after step 0 of the main LLM run (late-step in-context/tool prompts
   would have exceeded it). No call had been refused.
4. Batches are dispatched prefix-sorted (identical system prompts adjacent) for KV-cache reuse on 40GB GPUs. Prompts and
   decoding are unchanged.
5. CPU sensitivities use the vector representation only (non-LLM policies decode both views to identical actions);
   vector RL is excluded where its limits are exceeded.
6. The v1 stationary LLM run was superseded; the synthetic pilot and fake-backend runs are excluded from the paper.
7. gc174 became unavailable (~2026-09-13 21:00Z) during the constrained-decoding ablation; its shards were evicted.
8. Operator stop (2026-09-14 02:08Z): all project processes on gc174/gc175 were killed and the driver stopped. None remain.

## 8. How to resume (from the GM filer)

```bash
ssh gc211
cd /data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy
# full queue driver (resumes partial shards from saved step files; <=4 GPUs, <=2 per node, healthy nodes only)
(setsid nohup python3 -u ops/pipeline_v3.py >> ops/logs/pipeline_v3.log 2>&1 < /dev/null &)
# a single shard by hand (example: constrained-decoding shard 1)
HOST=dcwipphhgc175 WALL=48:00 bash ops/submit.sh abl_constrained_s1 1 fullstudy.runner \
  --atlas-run runs/20260912T221315Z_atlas_build_1f070f --context-run runs/20260912T222236Z_context_build_0be287 \
  --run-dir runs/eval_v2_abl_constrained --policies llm_direct,llm_pure_icl,llm_tool,llm_retrieval \
  --condition primary --shard 1 --num-shards 4 --seeds 101 --workers 10 --backend vllm \
  --model-id Qwen/Qwen3-8B --tp 1 --max-input-tokens 12000 --max-model-len 12288 --constrained
# paper tables / results.txt / figures (CPU)
HOST=dcwipphhgc175 CPU_CORES=16 bash ops/submit.sh paper_build 0 fullstudy.paper_build
```

Each LSF job snapshots the code, runs, and exits (no GPU holds). After a stop, verify with
`bjobs -u kztrgg` and `ps -u kztrgg` on the nodes. Kill leftover processes **by PID** (never `pkill -f` inside an `ssh '...'`
command, which kills its own shell).

## 9. Detailed next steps

### 9.1 Decisions needed before resuming
1. **Owner agreement (blocking for any submission):** authorship for the benchmark owner (simulator, data, benchmark
   design) and written confirmation that results derived from the restricted inputs may be published. The Stage-33/34
   manuscript must be cited.
2. **Compute:** gc174 is down, so gc175 gives only 2 GPUs (about 2× slower). Decide whether to wait for gc174 or approve another
   node (a free 80GB node roughly halves time for 12–14B models). The 4-GPU cap stays.
3. **Scope:** drop phi-4 and Qwen3-30B-A3B, and limit thinking mode to the direct agent (the in-context agent's 7k-token
   prompts make thinking ≈145 GPU-h alone). Decide whether to add the method experiment (9.2 item 4).

### 9.2 Experiments (priority order; seed 101; full 4,352-episode test set; GPU-hours on A100-40GB)
| # | Experiment | GPU-h | Purpose |
|---|---|---:|---|
| 1 | Finish constrained decoding (3 shards) + generic repair | ~27 | Complete the action-interface story (§5.4) |
| 2 | Backbones: Llama-3.1-8B, Gemma-3-12B (TP2), Qwen3-4B, Qwen3-14B (TP2), Qwen3-1.7B | ~130 | Show the language penalty generalizes across families and sizes |
| 3 | High-headroom budget ×0.6/×1.4 with LLM agents | ~38 | Show conclusions hold where decisions matter 2–4× more |
| 4 | **Method (new scope):** distill M1-MPC trajectories into Qwen3-8B with LoRA (training pool only), JSON and language; evaluate | ~10 + ~19 | Gives a trained LLM policy that should beat uniform and prompted LLMs and tests whether training removes the representation gap |
| 5 | Thinking mode (direct agent) | ~29 | Does reasoning close the gap? |
| 6 | Stationary init + Track B (reworded / distractor / rounded) with LLMs | ~57 | Robustness appendix |
| 7 | Neural predictors (GRU/LSTM/Transformer × 3 seeds) | ~2 | Prediction ≠ decision table |
| — | Optional: phi-4, Qwen3-30B-A3B | ~54 | Low marginal value |

Total for items 1–7 ≈ 310 GPU-h ≈ 3.3 days on 4 GPUs (≈6.5 days on 2).

### 9.3 Analysis and paper
1. Rebuild with `paper_build` after each completed experiment; insert §5.4 now.
2. Write the interpretation sections: action interface, backbones, headroom, thinking, robustness. Replace every red `PENDING`.
3. Add an error taxonomy: off-grid arithmetic (units × dose unit), budget reasoning, and invalid rate vs prompt length and visit index.
4. Report absolute stakes honestly: headroom, top-decile analysis, normalized scores with denominators.
5. Target venue framing: datasets-and-benchmarks / analysis track unless item 4 yields a method contribution.
6. Add related work on clinical dosing / adaptive rehabilitation and the owner's M1 manuscript. Complete the author list.
7. Final checks: re-run the integrity checks on the full set; archive raw artifacts on the filer (and HF only with owner
   approval); final cleanup of all project processes and jobs.

## 10. File map of this folder

```
gm_fullstudy_zt_0913/
├── README.md                     (this file)
├── study_code/                   PLAN.md, fullstudy/ (runner, agents, priors, sim_vec, rl, metrics, paper_build, ...),
│                                 configs/ (pilot + frozen prompts), ops/ (env, submit, job, pipeline drivers), tests/,
│                                 model_manifests/ (SHA-256 of Qwen3-8B weights)
├── paper/                        main.tex, refs.bib, macros.tex, tables/, figures/, results.txt, main.pdf, build_status.json
├── results/
│   ├── analysis/<run>/           summary_cells.csv, contrasts.csv, cross_condition.csv, strata_*.csv, analysis_meta.json
│   ├── repair_ablation_seed101_no_repair_vs_feasible_list.txt
│   ├── predictive/<run>/         metrics.csv, summary.json, reference copies
│   ├── vector_rl/                histories, results, rl_selection_v1.json, selected PPO checkpoint
│   ├── atlas_build/, context_build/   aggregate summaries only (no per-episode parameters)
│   ├── eval_run_manifests/<run>/ per-shard manifests (status, args, item counts) and provenance
│   └── excluded_synthetic_pilot/ Tier-S pilot analysis (not used in the paper)
└── logs/                         pipeline driver logs + state, jobs_index.tsv (every LSF job: command, host, rc, last step), env build logs
```
