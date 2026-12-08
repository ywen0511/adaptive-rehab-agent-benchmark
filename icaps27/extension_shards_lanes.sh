#!/usr/bin/env bash
# Variant of extension_shards.sh for a node with fewer than eight free devices.
# Same eight (model, shard) workers -- four shards per model, whole patients per shard, one model copy
# per device -- but queued over the listed devices instead of running all eight at once.
# Usage: DEVICES="0 2 3" bash icaps27/extension_shards_lanes.sh RUN
set -euo pipefail
export REHAB_REPO="$PWD"
source icaps27/gpu_env.sh
run=${1:?Supply the extension run directory}
read -r -a devs <<< "${DEVICES:?List the CUDA device indices, e.g. DEVICES=\"0 2 3\"}"
test -s "$run/summary/host_freeze.json"
"$GPU_PY" -m icaps27.gpu_worker manifests --run "$run"
mkdir -p "$run/gpu/logs"
jobs=("Qwen/Qwen3-8B 0" "Qwen/Qwen3-8B 1" "Qwen/Qwen3-8B 2" "Qwen/Qwen3-8B 3"
      "meta-llama/Llama-3.1-8B-Instruct 0" "meta-llama/Llama-3.1-8B-Instruct 1"
      "meta-llama/Llama-3.1-8B-Instruct 2" "meta-llama/Llama-3.1-8B-Instruct 3")
lane() {  # lane index -> runs every n-th job on one device; returns nonzero if any of its jobs fail
    local i=$1 gpu=${devs[$1]} rc=0
    for ((j=i; j<${#jobs[@]}; j+=${#devs[@]})); do
        read -r model shard <<< "${jobs[$j]}"
        tag=$(basename "$model" | tr "A-Z." "a-z-")-shard$shard
        echo "$(date -u +%FT%TZ) start $model shard $shard device $gpu" >> "$run/gpu/logs/schedule.txt"
        if CUDA_VISIBLE_DEVICES=$gpu "$GPU_PY" -m icaps27.gpu_worker run --run "$run" --model "$model" --shards 4 \
             --shard "$shard" > "$run/gpu/logs/$tag-device$gpu.log" 2>&1; then s=0; else s=$?; rc=1; fi
        echo "$(date -u +%FT%TZ) end $model shard $shard device $gpu rc=$s" >> "$run/gpu/logs/schedule.txt"
    done
    return $rc
}
pids=()
for i in "${!devs[@]}"; do lane "$i" & pids+=("$!"); done
rc=0
for pid in "${pids[@]}"; do wait "$pid" || rc=1; done
exit "$rc"
