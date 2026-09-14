# Source me. GPU/CPU runtime environment for the GM full study (no credentials).
export STUDY=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy
export ENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu
export CUDA_HOME=$ENV/lib/python3.12/site-packages/nvidia/cu13
export PATH=$CUDA_HOME/bin:$ENV/bin:$PATH
export LD_LIBRARY_PATH=$ENV/lib:$CUDA_HOME/lib:${LD_LIBRARY_PATH:-}
export VLLM_USE_FLASHINFER_SAMPLER=0
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export HF_HOME=/data/rtxw01/nbak/robot_intel/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export VLLM_CACHE_ROOT=/data/rtxw01/nbak/robot_intel/kztrgg/.vllm_cache
export XDG_CACHE_HOME=/data/rtxw01/nbak/robot_intel/kztrgg/.cache
export TRITON_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.triton_cache
export TORCHINDUCTOR_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.inductor_cache
export REHAB_REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
export REHAB_RUNS=${REHAB_RUNS:-$STUDY/runs}
export TOKENIZERS_PARALLELISM=false
export TMPDIR=${TMPDIR_OVERRIDE:-/tmp}
unset HF_TOKEN
