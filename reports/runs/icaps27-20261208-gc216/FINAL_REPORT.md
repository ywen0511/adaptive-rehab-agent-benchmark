# ICAPS 2027 budgeted replanning: held-out GPU study, run `icaps27-20261208-gc216`

- Release (full ledgers, journals, checkpoints): https://github.com/ywen0511/adaptive-rehab-agent-benchmark/releases/tag/icaps27-20261208-gc216
- Branch: `results/icaps27-budgeted-replanning`. Experiment base `6738cbd865385d26ed6039547c82bd013566fb95`; starting commit of this run `b56756adf6040896e2637d820f3dddd731503225`. Producing commit: the commit that adds this directory (`git log -1 -- reports/runs/icaps27-20261208-gc216`). The code under `code/icaps27/` is the committed driver.
- Operator: zhengtaoyao, GM Warren LSF, node dcwipphhgc216 (4x A100-SXM4-80GB, driver 580.105.08), 2026-12-07/08 UTC. Local inference only. No paid API, cloud allocation or hosted CI.
- Units: 1e-3 reps/s per episode. Positive gain means the policy beat its paired base. Intervals: patient bootstrap, one shared index set, 10,000 draws, seed 20271208.

## Headline

1. **Primary setting (H=3, K=2): the opportunity is essentially zero, and every timing contrast is exactly zero.**
   - Base P3 regret is 0.011 [0.000, 0.034]. This equals the standalone full-horizon planner, and P3 and P5 execute identical doses on all 32 test patients.
   - The free two-change ceiling is 0.011, all from one patient. 31/32 patients (96.9%) have none.
   - The deeper-reviewer (P8) ceiling is 0.000. Random, fixed, intake and state timing therefore all gain 0.000, and state minus fixed is 0.000 [0.000, 0.000].
   - This is not an underpowered null: the exact reviewer ceiling is zero on every patient. The development fit tied at zero too, so the frozen H=3 rule uses the predeclared tie-breaks.
2. **Reviewers on the primary base.**
   - Common states (64 trigger-selected histories, 29 by quota completion): no reviewer improves any history.
     - The deeper planner and advised Qwen (JSON and English) never change the dose.
     - Unaided Qwen changes 10 (JSON) and 32 (English) doses, all harmful.
     - Llama changes 24/30 (JSON advised/unaided) and 19/29 (English), all harmful.
   - Closed loop (own paths): every Qwen arm gains exactly 0.000 (it confirms every proposal). Llama's losses are below.

     | Llama arm | Gain [95% CI] |
     |---|---|
     | JSON, state trigger | -1.769 [-2.766, -0.910] |
     | JSON, fixed calendar | -0.890 [-1.492, -0.377] |
     | JSON, random visits (8 draws/patient) | -1.527 [-2.405, -0.755] |
     | JSON, every visit | -15.417 [-21.268, -10.320] |
     | English, state trigger | -4.609 [-7.244, -2.479] |

     Deeper minus Llama under the state trigger: +1.769 [0.910, 2.766].
   - Controlled advice (179 histories, margin 0.429 from dev): advice anchors Qwen.
     - Advised Qwen corrects 6% of visible faults (JSON), but unaided it picks an optimal dose on 65% of the same histories.
     - Llama corrects 74% of visible JSON faults, but abandons 25% of optimal offers.
     - Both models correct visible and hindsight faults at similar rates.
3. **Where opportunity exists (H=1), a calendar beats the learned trigger.**
   - Regret is 0.334. C2 = 0.264, the reviewer ceiling C2^D = 0.253, and 62.5% of patients have zero opportunity.
   - The fixed calendar (visits 1, 2) gains 0.253 [0.102, 0.439], which equals C2^D (96% of C2). The intake calendar picks the same visits for all 32 patients.
   - The state rule gains 0.130 [0.037, 0.255]. State minus fixed is **-0.123 [-0.293, -0.007]**; state minus random is +0.111 [0.029, 0.222].
   - Of the 11 patients with any opportunity, the rule matches the calendar on 7. On 3 of the 4 largest it skips visit 1 and gains nothing.
   - The state rule's gain is identical at K=1, 2 and 4.
   - Enrichment check: positive reviewer spend margins occur at 7.7% of selected vs 12.5% of unselected states (H=1), and 0% vs 0% (H=3).
4. **Latency per episode** (median; p95 in `results/`).

   | Policy | Hardware | Median per episode |
   |---|---|---|
   | Base | 1 CPU core, tables rebuilt | 3.9 ms |
   | State + P8 | 1 CPU core, tables rebuilt | 7.0 ms |
   | Every-visit P8 | 1 CPU core, tables rebuilt | 6.9 ms |
   | Full planner | 1 CPU core, tables rebuilt | 11.7 ms |
   | Qwen, 2 calls / 16 calls | 1 A100, warm, batch 1 | 0.67 s / 5.30 s |
   | Llama, 2 calls / 16 calls | 1 A100, warm, batch 1 | 0.43 s / 3.34 s |

   Engine cold start: Qwen 58 s, Llama 51 s. Classical policies dominate at every latency budget.

The projected (P) figures in the previous manuscript are not supported. Both TeX files, all figures and the abstract/conclusions now report the measured values above.

## Population and freeze (`results/split_manifest.json`)

- **Roles.** Each patient (uid) gets one role across all tasks from a typed SHA-256 hash in namespace `icaps27_budgeted_replanning_v1`:
  - test: hash < 0.15 and never inspected
  - dev: hash < 0.40
  - train: everything else
- **Counts.**
  - Patients by role: train 724, dev 298, test 185 eligible.
  - Inspected and excluded from test: 76 patients (Stage C 16, Stage D 32, CPU pilot 32, with overlaps). 11 of them had a test hash and were moved to dev.
  - Test overlap with inspected, dev or train patients: 0.
- **Reconstructing the historical panels.** They were rebuilt with `followup24.interface.select`. The check: the reconstructed Stage D panel reproduces uniform regret 0.784 and balanced-front regret 0.571 exactly.
- **Refit on training patients only.** Dose grids, the median-dose budget rule, the gap law and the 32-candidate task priors. The per-task mapping from the historical grid to the new grid (legal units, budget rounding) is in `grid_mapping`.
- **Cases.** One horizon-16 episode per patient in hashed order:
  - test: the first 32 of 185 patients in hashed patient order
  - dev: all 298
- **Freeze order.** The split and test ids were written before any score. `frozen_settings.json` (SHA-256 `98e90881...`) was written before any test case was scored. The GPU request plan (`gpu_plan_summary.json`) was frozen before any model call.

## What was run (all conditions complete)

| Stage | Command (from repo root, `PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code`) | Output |
|---|---|---|
| Local checks | `scripts/verify_bundle.py`; `pytest icaps27/test_pilot.py`; `python -m icaps27.cpu_pilot ...` | bundle 624 files / 961,668,502 B PASS; pilot CSV identical, ordered digest `e5db4563...` matches |
| Freeze | `python -m icaps27.cpu_study freeze --run outputs/runs/icaps27-20261208-gc216` | split, priors, grids |
| Develop | `python -m icaps27.cpu_study develop --run ...` | `timing_cv.csv`, `calendar_cv.csv`, `frozen_settings.json` |
| CPU test | `python -m icaps27.cpu_study test --run ...`; `... plan --run ...` | `test_cases.csv`, `test_ceilings.csv`, `cpu_checks.json` (all pass), GPU plan |
| Manifests | `icaps27_gpu/bin/python -m icaps27.gpu_worker manifests --run ...` | per-file SHA-256 of both snapshots |
| Smoke | `bash icaps27/smoke.sh <run> test00` | 16-visit episode per model; interrupted+resumed Qwen ledger identical to uninterrupted (16/16 steps, all fields) |
| GPU | `bash icaps27/run_shards.sh <run> "Qwen/Qwen3-8B:0:0 meta-llama/Llama-3.1-8B-Instruct:0:2" 2`, then shard 1 on GPUs 1 and 3 | 2,808 journaled requests and 6,144 steps per model |
| Seal | `python -m icaps27.analysis seal --run ...` | no uncertain dispatch, duplicate, conflict, missing step or mixed revision |
| Latency | `gpu_worker latency` per model on an idle GPU; `python -m icaps27.analysis latency` | `latency_gpu_*.json`, `latency_cpu.json` |
| Reduce | `python -m icaps27.analysis reduce --run ...` | `results.json`, panel and closed-loop CSVs |
| Paper | `python -m icaps27.report_build --run ... --paper paper`; `paper/figures/plot_measured.py`; pdflatex (TeX Live 2026) | `paper/generated/*`, figures, `main.pdf` (6 pages including references; limit 8), `supplement.pdf` (7 pages) |
| Package | `python -m icaps27.package --run ... --report reports/runs/<id> --assets <dir>` | this directory and the Release assets; restore test passed |

## Design as executed

- **Base planner.** P_H for H in {1, 3, 5} is a window DP with a uniform terminal value over all remaining visits. Ties go to the smaller dose. P8 is the deeper reviewer. P16 is the full planner; it matches full DP on every case.
- **Finite-intervention DP.** For every case, depth and K up to 16:
  - every witness replayed
  - C0 = 0 and C16 = oracle regret
  - monotone ceilings, with the reviewer ceiling never above the free ceiling
  - exhaustive enumeration of the K=2 reviewer ceiling
  - brute force on truncated 6-visit cases
  - All 1,248 case-level checks and the 3 brute-force comparisons passed (`cpu_checks.json`).
- **Timing rules.**
  - Five-fold patient-grouped fit on 298 dev patients.
  - Weighted ridge (penalties 0.01–10; thresholds at the 50/70/85/95th percentiles). Labels: the unrestricted spend-now margin. Features: visit, visits left, calls left, budget per visit, last gap, first-visit indicator, legal-dose count, top-two margin, and budget × margin.
  - Fixed calendar: exhaustive over 16, 120 and 1,820 calendars.
  - Intake calendar: 5 nearest dev patients.
  - Random timing: exact average over all calendars (classical), or 8 frozen draws per patient shared across reviewers (GPU).
  - Ablations at H=3/K=2: visit-only, omit margin, mask last gap, optional calls.
- **Reviewer requests.** Template `icaps27_reviewer_v1` (`code/icaps27/reviewers.py`):
  - System prompt: the frozen followup24 core and M1 texts, the shared training prior, and a review-role addendum.
  - User message: the JSON vector or lossless English note, the feasible-dose list and, in advised queries only, the recommendation.
  - Every request is audited before dispatch: it must decode to the canonical record and contain no hidden parameters, future gaps, keys or split labels.
  - Decoding: vLLM 0.34.0, bf16, greedy, seed 0, at most 128 new tokens, at most 12,000 input tokens, no thinking, JSON-schema enum constrained to the legal doses.
  - Invalid output executes the base proposal and still consumes a call. No invalid output occurred.
- **Resume safety.** Each request is reserved in a durable SQLite journal before dispatch, and each reply is committed before its action is applied. A restart replays from the initial tape and verifies every record hash and outcome.

## Deviations and disclosures

- **4 GPUs, not 8.** The operator allocated gc216, which has four A100-80GB. Qwen ran on GPUs 0–1 and Llama on 2–3, with whole episodes partitioned by a stable hash into 2 shards per model. Shard 0 was timed first (ETA in `results/ETA.json`).
- **First smoke attempt failed before any request.** The GPU env had been built on the system Python, which lacks headers, so Triton could not compile. The env was rebuilt on managed Python 3.12.16 with an identical package freeze. No request was journaled by the failed attempt. Logs are in the Release `logs.tar.gz` under `cpu_logs/failed_smoke1`.
- **Two small code changes during the run.**
  - While shard 1 was running, `planner.Case(privileged=False)` was added. It is used only by the latency timers, so planner tables are timed without privileged truth tables. Results-producing paths are unchanged.
  - The common-state enrichment diagnostic was added to `analysis.reduce` after the first reduce. Previously reduced numbers were unchanged.
- **The H=3 state rule is set by tie-breaks.** Every development candidate tied at 0.000. The frozen rule (penalty 10, 95th percentile) and calendar (visits 1, 2) are the predeclared tie-breaks. The test panel also gives 0, by construction of the reviewer ceiling.
- **The controlled-advice panel uses only 179 of 512 base-path histories.** 26 had fewer than three legal doses. 307 lacked a hindsight or visible fault at the predeclared margin. Exclusions are in `gpu_plan_summary.json`.
- **The repository is public, so some fields are omitted from public artifacts.** Per-patient simulator parameters, real visit-gap schedules, filled prompts (which contain gap and outcome histories), source keys and the env seeds derived from them are left out. They are reproducible from the pinned private HF inputs (see `INVENTORY.json`).
- **Two filenames added to the delivery allowlist.** `src/rehab_benchmark/delivery.py` now allows the handoff-mandated `RELEASE_FILES` and `RELEASE_SHA256SUMS`, which have no file suffix.

## Files here

- `results/`: every table source and measured value.
  - `results.json`: all estimates with CIs, counts and denominators.
  - Per-case CSVs (run-scoped ids test00–test31).
  - Panel rows, closed-loop episode ledger, timing CV, trace, latency, seal, restore test, worker identities and ETA.
- `paper/`: `main.tex`, `supplement.tex` and both PDFs, figures and their scripts, and `generated/` (tables and macros written by `icaps27/report_build.py`).
- `code/icaps27/`: the driver.
- `SOFTWARE.json`, `COMMANDS.md`, `RESTORE.md`, `TEST_OUTPUT.txt`, `INVENTORY.json`.
- Manifests: `RELEASE_FILES`, `RELEASE_SHA256SUMS`, `SHA256.json`.
