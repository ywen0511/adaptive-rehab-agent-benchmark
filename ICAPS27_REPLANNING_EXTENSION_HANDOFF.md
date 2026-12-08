# ICAPS 2027 extension: when does a fixed replanning schedule exhaust the opportunity?

**Start here.** Use branch `results/icaps27-replanning-extension` of `ywen0511/adaptive-rehab-agent-benchmark`. The original study is pinned at `6cf80c8be2de05fa19cfa625d02b654b40b5151d`. Read its `reports/runs/icaps27-20261208-gc216/FINAL_REPORT.md`, `COMMANDS.md`, `RESTORE.md`, the previous handoff, and the current manuscript. Keep the original 32-patient results identifiable. This run extends them on the remaining 153 patients from the same frozen ordering, one episode per patient. No new planning domain or LLM training is needed.

## Parallel ownership

The local CPU owner reconstructs the population, checks the original 32 cases, validates frozen H=1,3,5 rules, fits the new H=2/K=2 rule on the original development patients, enumerates schedules, and publishes the extension evidence. The GPU owner can immediately reserve the existing eight devices, verify the two pinned 8B model snapshots and data mounts, rebuild the previously tested environment and run a smoke test on the *original* study. Do not fit a second trigger, pick new test patients or score extension patients during environment preparation.

**Delivered (run `icaps27-extension-20261208031814`).** [Final report](reports/runs/icaps27-extension-20261208031814/FINAL_REPORT.md) · Release: https://github.com/ywen0511/adaptive-rehab-agent-benchmark/releases/tag/icaps27-extension-20261208031814

**GPU kickoff status: ready for the node-side input check and formal run.** Use the run-scoped hashes and commands in the Ready section below. Pull the latest commit before starting. Use a new run directory and never reuse a historical GPU journal.

## Locked questions and analysis

1. **Primary replication: H=1, K=2, P8 reviewer.** Use the already-fitted first-two-visit calendar and state trigger. Compute both ceilings: any legal change and P8-proposed change. Primary quantity is the reviewer-specific ceiling minus the frozen calendar gain in 0.001 reps/s. Report mean and paired patient-bootstrap interval, median and maximum gap, cases hitting the ceiling in all patients and in opportunity-positive patients separately (original tolerance 1e-12 reps/s). Report state minus fixed and state minus exact-random. Report zeros, losses and unequal outcomes. Do not introduce a practical equivalence threshold after observing the data.
2. **Depth and quota.** Replicate H=1,3,5 at K=1,2,4, including fixed, intake, state, random, base, both ceilings and the full-horizon comparator. H=3/K=2 remains the original study's primary setting. H=2/K=2 is a new depth diagnostic; fit its rule and calendar using the original development folds only, freeze them before extension scoring. Compare accuracy and compute cost; keep GPU latency measurements separate from CPU measurements, and label any hardware changes.
3. **Mechanism.** At H=1/K=2 enumerate all 120 visit pairs in the original and extension panels separately. Export the heatmap source, best attainable value when skipping visit 1 and when retaining visit 1 but delaying visit 2, the number of co-optimal schedules, and the proportion that include each visit. Trace the largest missed opportunity (tie by case ID); also show the first opportunity-positive exact hit in ID order. Report dose, remaining budget and return differences. Test-selected schedules are explanatory upper bounds. The deployed calendar stays frozen.
4. **Reviewer substitution on a weak base.** On all extension patients run paired H=1/K=2 closed loop with fixed and state timing, Qwen and Llama, JSON and the same pre-action information as the original primary interface. Use the same tape and fallback-to-base convention. On the union of the fixed and state visits along the common H=1 base path, query each model with the base advice and record keep/improve/harm, signed Q* gain, gross recovery and gross damage. Deduplicate identical common-state queries across selectors. Keep common-state effects separate from whole-episode effects. Compare with P8 and the direct H=1 base. Report paired patient estimates; distinguish numerator, opportunity set and reviewer-specific ceiling. The P8 ceiling does not bound an LLM proposing arbitrary legal doses.
5. **Reporting.** Bootstrap at patient level (10,000 paired draws, seed 20271208); use the same patient indices across methods. Report the extension separately as the validation result. A combined 185-patient summary may appear as secondary. Label the original 32, new 153, and development 298 in every table. Fit estimators only on the development panel. Report a zero denominator as undefined. Prepare figures for the two ceilings and realized policies, all 120 calendars, and reviewer swaps. Update main and supplement using actual measurements, including the cases where timing fails. Rebuild and visually inspect both PDFs.

## GPU scheduling and delivery

Use four single-device replicas per model, whole patient to a single shard; four shards numbered 0 to 3 per model. Keep the local vLLM backend, greedy constrained short actions, exact tokenizer/model revisions and durable request journal from the original study. Calibrate throughput on a shard. Save failed attempts separately, replay a resumed case, and seal all expected case/arm/visit IDs before reduction. The report must state actual hardware and elapsed time.

The GPU owner completes the end-to-end delivery after the CPU owner publishes the freeze. Use only this GitHub repository. Commit the final report, source tables, figure data, exact commands, version pins, test logs, updated paper and restore instructions on the extension branch. Upload complete run-scoped per-case and per-step ledgers, model responses, compressed decision traces, bootstrap summaries, split/fold assignments, fitted trigger/calendars and every study-produced checkpoint as Release assets. Review archive contents for source patient identifiers, credentials or source-data restrictions, as in the prior delivery. Use shared model files in place and shard the export to limit scratch use. Record explicit omissions and how to reproduce them. Use a fresh lowercase tag beginning with `icaps27-`; never replace the original Release. Verify every downloaded asset against the SHA-256 manifest and add the report and Release links to this file. Preserve the current experiment branch and main.

## Ready — CPU results and executable GPU commands

The CPU validation is complete. Read [the measured CPU report](reports/icaps27_replanning_extension/CPU_REPORT.md), [cohort receipt](reports/icaps27_replanning_extension/cohort.json), [frozen settings](reports/icaps27_replanning_extension/frozen_settings.json) and [GPU selection receipt](reports/icaps27_replanning_extension/gpu_freeze.json). On 153 new cases the calendar reaches the deeper reviewer ceiling on all 54 opportunity-positive cases, and on 97 of the 99 zero-opportunity cases. Two forced calendars cause losses. H=2,3,5 all have zero positive P8 opportunity with two calls. Retain those exceptions in the paper. Directory and file names in the original study's COMMANDS.md refer to that study; run the extension commands below.

### 1. Prepare on the producing cluster

Use a fresh checkout of this extension branch, the existing authorized reference mount, and the previous two model snapshots. If the previous run directory is accessible, point `BASELINE_POPULATION` to its actual `private/population.json`; the preparation command verifies its original prior and test order. Otherwise it tries the deterministic rebuild with the pinned CPU environment. All paths below are relative to the extension checkout unless noted.

```bash
set -eu
export REHAB_REPO="$PWD" PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CPU_PY="$PWD/.venv/bin/python"
export RUN_ID=icaps27-extension-$(date -u +%Y%m%d%H%M%S)
export RUN="$PWD/outputs/runs/$RUN_ID"
export RELEASE_ASSETS="$PWD/outputs/runs/$RUN_ID-assets"
# Across retries keep these original RUN_ID/RUN values.
uv sync --locked --all-extras
"$CPU_PY" scripts/verify_bundle.py
"$CPU_PY" -m icaps27.extension_gpu prepare --run "$RUN"
```

The CPU owner matched all 2,304 numerical entries and all 288 decision sequences in the original comparison. The rebuilt Mac prior serialization nevertheless has a different digest from the historical Linux prior. The host check compares the original prior digest, original patient ordering, settings, and the 390 selected common histories before inference. On a discrepancy preserve both records, diagnose it against the original archive, and rerun the CPU reference arithmetic with the canonical inputs before claiming matching results. The fixed reference checkpoints are already on this branch; no refitting of the H=1 trigger is required.

Launch `"$CPU_PY" -m icaps27.extension_gpu crosscheck --run "$RUN"` in a second shell after preparation. It replays both panels, compares each patient/depth/quota cell at absolute tolerance 1e-7 in scaled units, and writes `summary/host_cpu_comparison.json`. It can overlap GPU inference. Investigate differences before finalizing the results.

### 2. Launch and seal

```bash
bash icaps27/extension_shards.sh "$RUN"
"$CPU_PY" -m icaps27.extension_gpu reduce --run "$RUN"
```

The launcher uses devices 0–3 for Qwen and 4–7 for Llama (one model copy per device), waits for all eight exit statuses and returns failure if any shard fails. Use the original offline model environment from `icaps27/gpu_env.sh`; set `GPU_PY` to the node's actual interpreter if needed. Rerun failed shards against the same run directory and journal. Reserve smoke journals in separate directories. The new worker reads H=1/K=2 and the two JSON arms from the extension plan; running the original September or H=3 experiment would score different conditions.

Expected per model: 153 patients, 306 closed-loop episodes, 4,896 executed steps, 612 closed-loop review calls, and 780 common-state requests (advised and unaided answers at 390 unique histories). The reducer replays every execution and matches replies against the scheduled requests. It produces `gpu_results.json`, `gpu_common.csv`, `gpu_episodes.csv` and `extension_seal.json`. Incorporate actual GPU measurements in the reviewer figure and report. Show losses and positive/zero opportunity subgroups; mark post-hoc analyses as exploratory.

### 3. Complete the paper and automatically deliver

Build the main text and supplement from the 32- and 153-patient results plus new GPU outputs. Keep the two panels separate in primary figures. Replace any previous conclusions contradicted by the replication. Give the fixed calendar and exact upper bound their own legend entries even where they coincide. Save updated TeX, PDF, figure source/data and all table inputs. Create `reports/runs/$RUN_ID/{FINAL_REPORT.md,COMMANDS.md,RESTORE.md,TEST_OUTPUT.txt}`, list every condition and omission, and insert both the relative report link and the anticipated Release URL in this handoff. Commit or explicitly stage the measured manuscript and figures before the final job.

```bash
bash icaps27/extension_finish.sh "$RUN"
```

The final job checks and reduces the run, packages the complete ledger of model responses (with request hashes), executed steps, both workers' identities and status records, CPU outputs, checkpoints, settings, model revisions, case IDs, seed derivation, code/template references and results. It pushes the report on this branch, creates the run-tagged Release, downloads each asset through a SHA-256 stream and publishes after verification. For additional study-produced checkpoints, restoration records, logs or figure-data files, place the reviewed files in `$RELEASE_ASSETS` and list their flat names, one per line, in the report’s `EXTRA_RELEASE_FILES`. On an interrupted GitHub upload, use the same tag, report and existing assets and rerun the final command. Stable URL: `https://github.com/ywen0511/adaptive-rehab-agent-benchmark/releases/tag/<RUN_ID>`. A successful final run reports the actual Git commit, this verified URL, actual device allocation, any excluded fields and the result of the independent host CPU cross-check. No real extension GPU replies or final extension Release have been produced on the local CPU machine.
