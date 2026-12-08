# Exact commands — `icaps27-extension-20261208031814`

Producing cluster: GM Warren LSF.
- Checkout: `kztrgg/projs/code/rehab-ext`, a git worktree of branch `results/icaps27-replanning-extension`.
  - Base commit `e56d50c`, protocol commit `fc2dfdb`.
- Filer root: `/data/rtxw01/nbak/robot_intel/`.
- CPU env: `.venv` from `uv sync --locked --all-extras` (Python 3.11.16, numpy 2.4.6).
- GPU env: `kztrgg/envs/icaps27_gpu`, the frozen environment of the original study, rebuilt from `icaps27_gpu.freeze.txt` (Python 3.12.16 uv-managed, numpy 2.3.5, torch 2.14.0+cu130, vllm 0.34.0).

```bash
# 0. Node and environment
bsub -J rehabext_hold -q gpu_large -m dcwipphhgc217 -n 3 -gpu "num=3:j_exclusive=yes" -W 96:00 bash hold.sh   # job 8717652, devices 0,2,3
export REHAB_REPO=$PWD PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CPU_PY=$PWD/.venv/bin/python RUN_ID=icaps27-extension-20261208031814
export RUN=$PWD/outputs/runs/$RUN_ID RELEASE_ASSETS=$PWD/outputs/runs/$RUN_ID-assets
export BASELINE_POPULATION=<original checkout>/outputs/runs/icaps27-20261208-gc216/private/population.json
uv sync --locked --all-extras
$CPU_PY scripts/verify_bundle.py                        # PASS 624 files / 961,668,502 B

# 1. Prepare and cross-check (CPU)
$CPU_PY -m icaps27.extension_gpu prepare --run $RUN      # prior exact hash match; READY (390 states, 153 cases)
$CPU_PY -m icaps27.extension_gpu crosscheck --run $RUN   # 21,090 values, max |diff| 0.0

# 2. Smoke on the ORIGINAL study, fresh journals (verification-records.tar.gz: diagnostics/ext_smoke.sh)
bash ext_smoke.sh; python cmp_ext_smoke.py $RUN/smoke_original <original run>

# 3. Formal inference: 4 shards/model, one model copy per device, queued over the 3 free devices
DEVICES="0 2 3" bash icaps27/extension_shards_lanes.sh $RUN   # all 8 workers rc=0
#   (equivalent to icaps27/extension_shards.sh on an 8-device node)

# 4. Formal resume replay (one new patient per model) and GPU latency probes
bash ext_resume.sh test100
CUDA_VISIBLE_DEVICES=0 $GPU_PY -m icaps27.gpu_worker latency --run $RUN --model Qwen/Qwen3-8B
CUDA_VISIBLE_DEVICES=2 $GPU_PY -m icaps27.gpu_worker latency --run $RUN --model meta-llama/Llama-3.1-8B-Instruct

# 5. Strict reduction and seal: with the worker interpreter (see FINAL_REPORT, deviation 2)
$GPU_PY -m icaps27.extension_gpu reduce --run $RUN
$GPU_PY diag_numpy.py $RUN; $CPU_PY diag_numpy.py $RUN      # numpy 2.3.5 vs 2.4.6 diagnostic

# 6. Paper tables, macros, figures; compile (laptop: docker texlive/texlive:latest-full, pdfLaTeX)
$CPU_PY -m icaps27.extension_paper --report $RUN/summary
for f in main supplement; do pdflatex $f; bibtex $f; pdflatex $f; pdflatex $f; done   # in paper/

# 7. Tests
$CPU_PY -m pytest -q        # 218 passed, 13 skipped
$CPU_PY -m pytest -q icaps27/test_study.py icaps27/test_extension.py   # 14 passed

# 8. Package, commit, push (cluster); Release (laptop with gh as zhengtaoyao, same commit and asset bytes)
REDUCE_PY=$GPU_PY bash icaps27/extension_finish.sh $RUN
RUN_ID=... RELEASE_ASSETS=... REPORT_COMMIT=... bash icaps27/extension_finish.sh <run>   # resume path: verify, push, publish
```

The diagnostic scripts referenced above (`ext_smoke.sh`, `cmp_ext_smoke.py`, `ext_resume.sh`, `diag_*.py`, `dbg_*.py`) are archived under `diagnostics/` in the `verification-records.tar.gz` Release asset.
