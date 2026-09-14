#!/bin/bash
set -euo pipefail
ENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu
CONDA=/data/rtxw01/nbak/robot_intel/kztrgg/miniconda3/bin/conda
UV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_bench/bin/uv
export UV_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/uv_cache UV_LINK_MODE=copy UV_NO_PROGRESS=1 CUDA_VISIBLE_DEVICES=""
echo "start $(date -u +%FT%TZ)"
if [ ! -x "$ENV/bin/python" ]; then $CONDA create -y -p "$ENV" --override-channels -c conda-forge python=3.12 pip; fi
$UV pip install --python "$ENV/bin/python" "vllm==0.29.0" "transformers==5.17.0" "numpy==2.3.5" "pandas==2.3.3" "pyarrow==23.0.1" "jsonschema==4.26.0" "pyyaml==6.0.3" "scipy" "scikit-learn" "pytest"
$ENV/bin/python - <<'PY'
import torch, vllm, transformers, numpy, pandas
print("torch", torch.__version__, "cuda build", torch.version.cuda, "| vllm", vllm.__version__, "| tf", transformers.__version__, "| numpy", numpy.__version__, "| pandas", pandas.__version__)
PY
CUDA_HOME=$ENV/lib/python3.12/site-packages/nvidia/cu13
[ -d "$CUDA_HOME/lib" ] && ln -sfn "$CUDA_HOME/lib" "$CUDA_HOME/lib64"
$UV pip freeze --python "$ENV/bin/python" > $(dirname "$0")/logs/rehab_gpu_freeze.txt
echo "done $(date -u +%FT%TZ)"
