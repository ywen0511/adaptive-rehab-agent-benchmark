#!/usr/bin/env bash
# Run from the extension checkout on the allocated node; exit nonzero if any worker fails.
set -euo pipefail
export REHAB_REPO="$PWD"
source icaps27/gpu_env.sh
run=${1:?Supply the extension run directory}
test -s "$run/summary/host_freeze.json"
"$GPU_PY" -m icaps27.gpu_worker manifests --run "$run"
mkdir -p "$run/gpu/logs"
pids=()
for spec in "Qwen/Qwen3-8B 0" "meta-llama/Llama-3.1-8B-Instruct 4"; do
    read -r model offset <<< "$spec"
    for shard in 0 1 2 3; do
        gpu=$((offset+shard))
        CUDA_VISIBLE_DEVICES=$gpu "$GPU_PY" -m icaps27.gpu_worker run --run "$run" --model "$model" --shards 4 --shard "$shard" \
          > "$run/gpu/logs/device-$gpu.log" 2>&1 &
        pids+=("$!")
    done
done
rc=0
for pid in "${pids[@]}"; do wait "$pid" || rc=1; done
exit "$rc"
