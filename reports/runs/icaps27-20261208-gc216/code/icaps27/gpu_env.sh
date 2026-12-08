# Source on the GPU node. Paths are the producing cluster's; override for another machine.
export REHAB_REPO=${REHAB_REPO:-/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark}
export GPU_PY=${GPU_PY:-/data/rtxw01/nbak/robot_intel/kztrgg/envs/icaps27_gpu/bin/python}
export HF_HOME=${HF_HOME:-/data/rtxw01/nbak/robot_intel/hf_cache}
export HF_HUB_CACHE=${HF_HUB_CACHE:-$HF_HOME/hub}
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_CACHE_ROOT=${VLLM_CACHE_ROOT:-/data/rtxw01/nbak/robot_intel/kztrgg/vllm_cache}
export TRITON_CACHE_DIR=${TRITON_CACHE_DIR:-/tmp/kztrgg_triton}
export PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code
cd "$REHAB_REPO"
