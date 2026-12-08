# Exact invocations (run `icaps27-20261208-gc216`)

Producing machine: GM Warren, login `gc211`, GPU node `dcwipphhgc216` held by LSF job 8712984
(`bsub -q gpu_large -m dcwipphhgc216 -n 8 -gpu "num=4:mode=shared:j_exclusive=yes"`). Checkout on the shared filer
`/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark`.

```bash
# CPU environment (locked)
uv sync --locked --all-extras                       # Python 3.11.16, uv 0.13.13
export REHAB_REPO=$PWD PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code
HF_TOKEN=<execution-environment secret> .venv/bin/python scripts/fetch_inputs.py   # pinned private inputs
.venv/bin/python scripts/verify_bundle.py
.venv/bin/python -m pytest -q icaps27/test_pilot.py icaps27/test_study.py
.venv/bin/python -m icaps27.cpu_pilot --out outputs/runs/icaps27-dev-replay/summary --restricted outputs/runs/icaps27-dev-replay/private

RUN=outputs/runs/icaps27-20261208-gc216
.venv/bin/python -m icaps27.cpu_study freeze  --run $RUN
.venv/bin/python -m icaps27.cpu_study develop --run $RUN
.venv/bin/python -m icaps27.cpu_study test    --run $RUN
.venv/bin/python -m icaps27.cpu_study plan    --run $RUN

# GPU environment: uv venv --python-preference only-managed --python 3.12 envs/icaps27_gpu
#                  uv pip install -r icaps27_gpu.freeze.txt   (vllm==0.34.0, torch==2.14.0+cu130; full list in the Release)
source icaps27/gpu_env.sh
$GPU_PY -m icaps27.gpu_worker manifests --run $RUN
bash icaps27/smoke.sh $RUN test00
bash icaps27/run_shards.sh $RUN "Qwen/Qwen3-8B:0:0 meta-llama/Llama-3.1-8B-Instruct:0:2" 2   # timed shard
bash icaps27/run_shards.sh $RUN "Qwen/Qwen3-8B:1:1 meta-llama/Llama-3.1-8B-Instruct:1:3" 2
.venv/bin/python -m icaps27.analysis seal --run $RUN
CUDA_VISIBLE_DEVICES=0 $GPU_PY -m icaps27.gpu_worker latency --run $RUN --model Qwen/Qwen3-8B
CUDA_VISIBLE_DEVICES=0 $GPU_PY -m icaps27.gpu_worker latency --run $RUN --model meta-llama/Llama-3.1-8B-Instruct
OMP_NUM_THREADS=1 .venv/bin/python -m icaps27.analysis latency --run $RUN
.venv/bin/python -m icaps27.analysis reduce --run $RUN
.venv/bin/python -m icaps27.report_build --run $RUN --paper paper
(cd paper/figures && ../../.venv/bin/python plot_replanning.py && ../../.venv/bin/python plot_measured.py)
# PDFs: docker run --rm -v $PWD/paper:/w -w /w texlive/texlive:latest-full \
#   sh -c 'for d in main supplement; do pdflatex $d; bibtex $d; pdflatex $d; pdflatex $d; done'
.venv/bin/python -m icaps27.package --run $RUN --report reports/runs/icaps27-20261208-gc216 --assets <asset dir> --extra <report docs>
```
