#!/bin/bash
# Real-model smoke: one 16-visit always-review episode per model; Qwen interrupted after visit 7 and resumed,
# compared with an uninterrupted run of the same episode. Usage: bash icaps27/smoke.sh RUN CASE
set -u
source "$(dirname "$0")/gpu_env.sh"
RUN=$1; CASE=$2; S=$RUN/gpu_smoke
W="$GPU_PY -m icaps27.gpu_worker run --run $RUN --cases $CASE --arms json_always"
(CUDA_VISIBLE_DEVICES=0 $W --model Qwen/Qwen3-8B --out $S/qwen_uninterrupted > $S.qwen_u.log 2>&1;
 CUDA_VISIBLE_DEVICES=0 $W --model Qwen/Qwen3-8B --out $S/qwen_interrupted --crash-after-visit 7 > $S.qwen_i1.log 2>&1;
 echo "interrupted rc=$?" >> $S.qwen_i1.log;
 CUDA_VISIBLE_DEVICES=0 $W --model Qwen/Qwen3-8B --out $S/qwen_interrupted > $S.qwen_i2.log 2>&1) &
(CUDA_VISIBLE_DEVICES=2 $W --model meta-llama/Llama-3.1-8B-Instruct --out $S/llama_uninterrupted > $S.llama_u.log 2>&1) &
wait
du -sb $S/* > $S.bytes.txt
echo SMOKE_DONE
