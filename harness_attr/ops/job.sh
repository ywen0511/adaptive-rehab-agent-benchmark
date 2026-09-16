#!/bin/bash
# One self-terminating GPU job for the harness-attribution study.
# usage: bash job.sh <snapshot_dir> <run_id> <model_id> <stages> <conditions> <walltime_hours>
set -u
SNAP=$1; RUN_ID=$2; MODEL=$3; STAGES=$4; CONDITIONS=$5; WALL_H=$6
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
ENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu
RUN=$REPO/outputs/runs/$RUN_ID
GPU_LEDGER=$REPO/reports/harness_attr/$RUN_ID/GPU_LEDGER.jsonl
export CUDA_HOME=$ENV/lib/python3.12/site-packages/nvidia/cu13
export PATH=$CUDA_HOME/bin:$ENV/bin:$PATH
export LD_LIBRARY_PATH=$ENV/lib:$CUDA_HOME/lib:${LD_LIBRARY_PATH:-}
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_WORKER_MULTIPROC_METHOD=spawn VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export VLLM_CACHE_ROOT=/data/rtxw01/nbak/robot_intel/kztrgg/.vllm_cache
export XDG_CACHE_HOME=/data/rtxw01/nbak/robot_intel/kztrgg/.cache
export TRITON_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.triton_cache
export TORCHINDUCTOR_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.inductor_cache
export FLASHINFER_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.flashinfer_cache
export TOKENIZERS_PARALLELISM=false HA_WALLTIME_HOURS=$WALL_H HA_ALLOW_GATE_FAIL=${HA_ALLOW_GATE_FAIL:-1}
export PYTHONPATH=$SNAP:$REPO/src
unset HF_TOKEN
now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
SAFE=$(echo "$MODEL" | tr / -)
printf '{"event":"job_start","job":"%s","host":"%s","gpus":1,"walltime_hours":%s,"model":"%s","stages":"%s","conditions":"%s","epoch":%s,"utc":"%s","cuda_visible_devices":"%s"}\n' \
  "$LSB_JOBID" "$(hostname -f)" "$WALL_H" "$MODEL" "$STAGES" "$CONDITIONS" "$(date +%s)" "$(now)" "${CUDA_VISIBLE_DEVICES:-}" >> "$GPU_LEDGER"
( while true; do nvidia-smi --query-gpu=timestamp,index,memory.used,utilization.gpu --format=csv,noheader >> "$SNAP/gpu_monitor_$LSB_JOBID.csv" 2>/dev/null; echo "$(now) tree_rss_kib=$(ps -u "$USER" -o rss= | awk '{s+=$1} END{print s}')" >> "$SNAP/host_rss_$LSB_JOBID.log"; sleep 60; done ) &
MON=$!
LIMIT=$(awk -v h="$WALL_H" 'BEGIN{print int(h*3600-300)}')
cd /tmp
timeout --kill-after=60 "$LIMIT" "$ENV/bin/python" -m harness_attr.study worker --run-dir "$RUN" --model "$MODEL" \
  --stages "$STAGES" --conditions "$CONDITIONS" --hub /data/rtxw01/nbak/robot_intel/hf_cache/hub \
  > "$SNAP/worker_${SAFE}_$LSB_JOBID.log" 2>&1
RC=$?
kill "$MON" 2>/dev/null
printf '{"event":"job_end","job":"%s","epoch":%s,"utc":"%s","rc":%s,"model":"%s"}\n' "$LSB_JOBID" "$(date +%s)" "$(now)" "$RC" "$MODEL" >> "$GPU_LEDGER"
exit $RC
