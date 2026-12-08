#!/bin/bash
# Launch GPU worker shards. Usage: bash icaps27/run_shards.sh RUN "MODEL:SHARD:GPU ..." SHARDS
# Qwen on GPUs 0-1 and Llama on GPUs 2-3 (4 single-GPU replicas on the 4 allocated A100-80GB devices).
set -u
source "$(dirname "$0")/gpu_env.sh"
RUN=$1; SPEC=$2; SHARDS=$3
mkdir -p $RUN/gpu/logs
for item in $SPEC; do
  IFS=: read -r MODEL SHARD GPU <<< "$item"
  TAG=$(echo $MODEL | tr / -)_shard$SHARD
  ( start=$(date +%s); CUDA_VISIBLE_DEVICES=$GPU $GPU_PY -m icaps27.gpu_worker run --run $RUN --model $MODEL \
      --shard $SHARD --shards $SHARDS > $RUN/gpu/logs/$TAG.log 2>&1; rc=$?
    echo "$TAG gpu=$GPU rc=$rc seconds=$(( $(date +%s) - start ))" >> $RUN/gpu/logs/exit_codes.txt ) &
done
wait
echo SHARDS_DONE >> $RUN/gpu/logs/exit_codes.txt
