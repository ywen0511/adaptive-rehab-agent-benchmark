# ICAPS 2027 replanning extension — run `icaps27-extension-20261208031814`

**Question.** Is the one-visit-base finding of the original study (`icaps27-20261208-gc216`, 32 held-out patients) real? That finding was that a fixed calendar at visits 1–2 reaches the deeper planner's (P8) ceiling while the learned state trigger trails it. Do language-model reviewers behave differently once the base is weak enough to leave them something to fix?

**Answer.** Yes for the calendar, with two exceptions, and no for the language models.

- **Calendar, primary quantity.** On 153 new held-out patients, disjoint from the original 32 and scored with every rule frozen from the 298 development patients, P8 ceiling minus calendar gain is **0.003 [0.000, 0.010]**. The median is 0 and the maximum is 0.462 (all in 10⁻³ reps/s).
- **Where the calendar hits the bound.** It reaches the P8 bound for **151/153** patients: all 54 with positive opportunity and 97 of the 99 without.
- **The two exceptions.** Both are patients where every P8 change hurts. Because the calendar forces both calls, they lose 0.047 and 0.462.
- **Language models.** On the same one-visit base, Qwen3-8B and Llama-3.1-8B lose value in every arm. This holds even though advised Qwen improves 33 of 390 shared decisions and harms none.

Original results stay identifiable: every table labels **Original 32**, **New 153** and **Development 298**. A combined 185-patient figure is never used for a claim.

## Measured results (10⁻³ reps/s, paired 95% patient-bootstrap intervals, 10,000 draws, seed 20271208)

### 1. Primary replication, H=1, K=2, P8 reviewer

| Quantity | Original 32 | New 153 |
|---|---|---|
| Ceiling, any legal change C₂ | 0.264 [0.112, 0.448] | 0.241 [0.176, 0.313] |
| Ceiling, P8 change C^D₂ | 0.253 [0.102, 0.439] | 0.234 [0.168, 0.306] |
| Fixed calendar, visits 1–2 | 0.253 [0.102, 0.439] | 0.231 [0.165, 0.303] |
| Intake calendar | 0.253 [0.102, 0.439] | 0.231 [0.165, 0.303] |
| State trigger | 0.130 [0.037, 0.255] | 0.072 [0.041, 0.107] |
| Random visits (exact, all 120 pairs) | 0.019 [0.007, 0.035] | 0.013 [0.009, 0.018] |
| **C^D₂ − calendar (primary)** | 0.000 [0.000, 0.000] | **0.003 [0.000, 0.010]** |
| State − calendar | −0.123 [−0.293, −0.007] | −0.159 [−0.228, −0.098] |
| State − random | 0.111 [0.029, 0.222] | 0.058 [0.031, 0.089] |

- **Bound hits** (tolerance 10⁻¹² reps/s):
  - New 153: 151/153 patients reach it. That is 54/54 of opportunity-positive patients and 97/99 of zero-opportunity patients.
  - Original 32: 32/32 reach it, 11/11 of opportunity-positive patients.
- **Losses:** two patients, −0.047 and −0.462, from compulsory calls. **Gains above the bound:** none.
- **Recovery ratio:** as a ratio of population means, the calendar recovers 98.6% of the P8 ceiling and 95.7% of C₂. No equivalence threshold was introduced.

### 2. Depth and quota (both panels; full grid in supplement Table S8 and `extension153_cells.csv`)

- **H = 2, 3, 5 with K = 2:** the P8 ceiling is positive for **0 of 153** new patients (and 0 of 32 original). Every timing rule gains exactly 0.
- **Opportunity falls with depth:**

  | Base depth | C₂ (any change) | Base regret |
  |---|---|---|
  | H = 1 | 0.241 | 0.334 |
  | H ≥ 2 | 0.016 | 0.034 |

- **H=2 (new diagnostic):** the rule and calendar were fit on the original development folds only and frozen before extension scoring. All 16 cross-validated candidates tied at 0, so the predeclared tie rules chose penalty 10, percentile 95 and calendar visits 1–2.
- **CPU cost.** These timings were measured by the CPU owner on Apple arm64 (macOS 14.8.3), one core, with tables rebuilt per episode, so they are not comparable to the original cluster CPU timings. Median per episode:

  | Policy | Median time per episode |
  |---|---|
  | H=1 base | 2.11 ms |
  | State-triggered P8, two calls | 5.21 ms |
  | Full planner | 8.68 ms |

### 3. Mechanism (all 120 visit pairs, each panel separately)

- **Where the opportunity is.** It sits at visit 1. Among the 54 opportunity-positive new patients, 33 have a unique best pair and 21 have ties.
- **Cost of deviating from the best pair**, relative to each patient's best pair:

  | Deviation | New 153 | Original 32 |
  |---|---|---|
  | Skip visit 1 | 0.663 | 0.735 |
  | Keep visit 1, delay the second call | 0.381 | 0.315 |

- **Traces, chosen by the predeclared rule:**
  - *Largest calendar shortfall (`test182`).* Base doses are 3, 8, 8. The calendar's P8 raises the first dose to 8, leaving 63 instead of 68 units, and loses 0.462. The best schedule (visits 2, 3) changes nothing.
  - *First exact hit (`test105`).* The first dose rises from 2 to 6 and gains 0.579, which equals that patient's ceiling.
- Per-patient best schedules are explanatory upper bounds; the deployed calendar stayed frozen.
- **Data files:** `calendar_heatmaps.csv`, `optimal_visit_shares.csv`, `extension153_traces.csv`, `mechanism.json`, and supplement Figure S3.

### 4. Reviewer substitution on the weak base (real GPU inference, 153 new patients)

The protocol follows the original primary interface:
- Paired H=1, K=2 closed loop, with fixed (visits 1–2) or state timing.
- Structured JSON view with the base advice, the same pre-action information, and greedy constrained decoding.
- Same tape, and a failed call falls back to the base dose.

**Whole-episode gain over the P1 base:**

| Reviewer | Calendar | State trigger |
|---|---|---|
| P8 (CPU) | +0.231 [0.165, 0.303] | +0.072 [0.041, 0.107] |
| Qwen3-8B | −0.312 [−0.456, −0.186] | −0.054 [−0.092, −0.022] |
| Llama-3.1-8B | −1.455 [−1.838, −1.090] | −1.633 [−2.092, −1.202] |
| Qwen − P8 | −0.542 [−0.713, −0.387] | −0.125 [−0.177, −0.080] |
| Llama − P8 | −1.685 [−2.107, −1.285] | −1.704 [−2.158, −1.281] |
| Qwen − Llama | +1.143 [0.810, 1.498] | +1.579 [1.153, 2.037] |

- **State − calendar:** Qwen +0.258 [0.160, 0.370]; Llama −0.178 [−0.336, −0.032].
- **Patients gaining / tied / losing:**

  | Arm | Gain | Tie | Loss |
  |---|---|---|---|
  | Qwen, calendar | 1 | 120 | 32 |
  | Qwen, state | 0 | 142 | 11 |
  | Llama, calendar | 7 | 63 | 83 |
  | Llama, state | 6 | 67 | 80 |

- **Free ceiling:** no model episode exceeded the any-change ceiling C₂. That ceiling, not the P8 ceiling, is the bound for a model that can propose arbitrary legal doses.

**Common states.** These are the deduplicated union of fixed and state visits along the common H=1 base path: 390 unique histories, each queried advised and unaided. Per-patient sums:

| Model / query | Changed | Better | Equal | Worse | Gross recovery | Gross damage | Signed [95% CI] |
|---|---|---|---|---|---|---|---|
| Qwen advised | 33 | 33 | 357 | 0 | 0.138 | 0.000 | +0.138 [0.092, 0.189] |
| Qwen unaided | 202 | 55 | 188 | 147 | 0.288 | 2.951 | −2.664 [−3.393, −1.987] |
| Llama advised | 143 | 36 | 247 | 107 | 0.086 | 1.746 | −1.660 [−2.168, −1.196] |
| Llama unaided | 191 | 38 | 199 | 153 | 0.090 | 3.488 | −3.398 [−4.156, −2.693] |

**Exploratory, post hoc: why Q*-positive changes lose in the loop.**
- All 33 of Qwen's visit-1 changes on the calendar arm raise the dose by exactly one unit. P8 raises it by four on average.
- Q* credits each one-unit change with +0.64 on average, assuming optimal continuation.
- In the loop, the one-visit base executes the remaining visits from the changed budget. 32 of the 33 changed episodes end below the base.
- Common-state recovery is therefore not a whole-episode gain when the continuation is a weak planner.

### 5. GPU cost (gc217, A100-SXM4-80GB, vLLM 0.34.0, warm, batch 1, planner tables rebuilt per episode; 24 timed episodes per arm)

| Model | Two-call episode | Every-visit review (16 calls) | Cold start |
|---|---|---|---|
| Qwen | 0.667 s | 5.31 s | 57.6 s |
| Llama | 0.432 s | 3.41 s | 57.6 s |

Latency replies are timing probes and are never counted as observations.

## Run facts

- **Hardware:**
  - GM Warren LSF hold job 8717652 (`gpu_large`) on **dcwipphhgc217**, devices 0, 2 and 3 (A100-SXM4-80GB, driver 580.105.08).
  - The handoff assumed 8 devices. gc216 had been closed by the administrators for kernel remediation at 01:27Z, gc218 was unreachable, and gc217 device 1 was busy with another job.
  - The 8 shard jobs were therefore **queued over 3 devices** (`icaps27/extension_shards_lanes.sh`). The jobs themselves were unchanged: 4 single-device shards per model, whole patients per shard, one model copy per device.
- **Elapsed time:**
  - Hold 03:15–03:40Z.
  - Formal inference 03:23:27–03:28:08Z: **4 min 41 s** wall time for both models.
  - Per-shard generation 14–28 s; engine ready 50–61 s.
  - Shard sizes: 42, 33, 40 and 38 patients.
- **Models:**
  - `Qwen/Qwen3-8B@b968826d…` and `meta-llama/Llama-3.1-8B-Instruct@0e9e39f2…`.
  - Shared HF snapshots were used in place, offline. Manifests verified (all shards present, blob ids match).
- **Counts per model, all sealed:**
  - 153 patients, 306 closed-loop episodes, 4,896 executed steps, 612 closed-loop calls.
  - 780 common-state requests: 390 histories × (advised, unaided).
  - 0 invalid replies and 0 fallbacks.
  - Of the 612 closed-loop calls per model, Qwen changed the dose on 77 and confirmed 535. Llama changed 312 and confirmed 300.
- **Node preparation:**
  - The population was rebuilt deterministically on Linux and **reproduced the archived prior digest exactly** (`814051…`). The macOS rebuild's different digest is therefore a platform serialization effect, not an input difference.
  - Original ordering, settings digest and the 390 selected histories matched the published freeze (`gpu_freeze.json`) before any model call.
- **Independent host CPU cross-check:**
  - Native replay of both panels matched every published CPU value.
  - Original 32: 3,648 values. New 153: 17,442 values.
  - Largest absolute difference **0.0** (tolerance 1e-7). Passed (`host_cpu_comparison.json`).
- **Smoke test on the original study,** run before the formal run, on gc217, with fresh journals:
  - A Qwen run interrupted after visit 8 resumed identically.
  - Qwen and Llama replies for `test00`/`json_always` matched the historical gc216 run **on all 16 steps and every field**.
- **Formal-run resume replay:** one new patient per model (`test100`), interrupted after the 8th visit and resumed in a separate directory. It reproduced the formal records exactly (32 steps per model, every field).
- **Seal:** `extension_seal.json` (verified). The reducer replayed every step, matched every request hash to its schedule and every reply to the journal, and checked all expected case/arm/visit ids.

## Deviations and cautions (read before reusing)

1. **3 devices, not 8.** See Run facts. The shard plan is unchanged; only the queueing differs.
2. **Reducer interpreter.** The worker records hash the observation, which includes a float sum of elapsed days.
   - The handoff's CPU venv (numpy 2.4.6) rounds this sum differently in the last bit from the GPU worker env (numpy 2.3.5, same as the original study).
   - Under numpy 2.4.6, 476 of 4,896 records per model hash differently. 14 (Qwen) and 10 (Llama) of 612 call requests would also differ in their last printed digit, because the JSON view prints elapsed days at full precision.
   - Actions, budgets and outcomes are identical (0 differences; maximum outcome difference 0.0).
   - The strict reduction was therefore run with the **worker's interpreter** (`REDUCE_PY`), where it passes with zero differences. The first attempt with the CPU venv failed at `cl/json_fixed/test108/03` (record hash), and that log is archived.
   - `extension_finish.sh` gained a `REDUCE_PY` override (default unchanged). Diagnostic: `numpy_record_diagnostic.jsonl` in `verification-records.tar.gz`.
3. **Greedy decoding is not batch-invariant.**
   - The closed-loop visit-1 request is byte-identical to the advised common-state request for all 153 patients.
   - The replies agree for 150/153 (Qwen) and 138/153 (Llama).
   - Each panel's replies are taken from its own journaled run.
4. **`src/rehab_benchmark/delivery.py`:**
   - `tests/test_delivery.py::test_code_allowlist_excludes_data_and_caches` failed on the received branch. The cause was the CPU owner's committed `*.csv.gz` evidence tables.
   - I allowed `.csv.gz` tables (size and secret scans still apply) and the `EXTRA_RELEASE_FILES` manifest name.
   - Full suite after the fix: 218 passed, 13 skipped (`TEST_OUTPUT.txt`, which also records the pre-fix failure).
5. **Public-data omissions:**
   - **Not exported:** full SQLite journals (they contain filled prompts with patient histories), per-patient simulator parameters, real gap schedules, and source patient identifiers.
   - **Exported instead:** `reviewer-journals.jsonl.gz` carries every reply with its request hash, ids and token counts.
   - **Restricted originals:** they stay on the producing filer under `outputs/runs/icaps27-extension-20261208031814/` (`private/`, `gpu/*/shard*/journal.sqlite`).
   - See RESTORE.md for how to regenerate them from the authorized inputs.
6. **CPU latency** comes from the CPU owner's Mac (labelled). GPU latency comes from gc217. These two hardware lines are reported separately.
7. **Exploratory analyses:** the mechanism of Qwen's loss (section 4) and the trace selections are post hoc and labelled as such.

## Files

- **This directory:**
  - `host_freeze.json`, `host_cpu_comparison.json`, `gpu_freeze.json`
  - `gpu_results.json`, `gpu_episodes.csv`, `gpu_common.csv`, `extension_seal.json`
  - `COMMANDS.md`, `RESTORE.md`, `TEST_OUTPUT.txt`, `RELEASE_FILES`, `RELEASE_SHA256SUMS`, `SHA256.json`
- **CPU evidence:** [`reports/icaps27_replanning_extension/`](../../icaps27_replanning_extension/CPU_REPORT.md)
- **Paper:**
  - `paper/main.pdf` (8 pages) gains Section 5 "Does the Calendar Result Replicate?", the weak-base reviewer paragraph, and Tables 4 and 6 with Figures 4 and 7.
  - `paper/supplement.pdf` (7 pages) gains "Validation on 153 Further Patients" with Tables S8–S9 and Figure S3.
  - All values come from `paper/generated/ext_*.tex`, which `icaps27/extension_paper.py` writes. No value is typed by hand.
- **Release:** https://github.com/ywen0511/adaptive-rehab-agent-benchmark/releases/tag/icaps27-extension-20261208031814. Assets are listed in `RELEASE_FILES` and verified against `RELEASE_SHA256SUMS` after download.
