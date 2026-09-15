#!/bin/bash
# One self-terminating GPU job for followup24 Stage C or D. It holds exactly one GPU while its worker runs, then
# exits. Every job start and end is appended to the run's GPU ledger; unfinished jobs count their full walltime.
# usage (from a code snapshot): bash gpu_job.sh <snapshot_dir> <stage_c|stage_d|stage_cx> <run_id> <walltime_hours> <model_id>
set -u
SNAP=$1; STAGE=$2; RUN_ID=$3; WALL_H=$4; MODEL=${5:-Qwen/Qwen3-8B}
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
ATLAS=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/runs/20260912T221315Z_atlas_build_1f070f
ENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu
RUN=$REPO/outputs/runs/$RUN_ID
GPU_LEDGER=$REPO/reports/followup24/$RUN_ID/GPU_LEDGER.jsonl
export CUDA_HOME=$ENV/lib/python3.12/site-packages/nvidia/cu13
export PATH=$CUDA_HOME/bin:$ENV/bin:$PATH
export LD_LIBRARY_PATH=$ENV/lib:$CUDA_HOME/lib:${LD_LIBRARY_PATH:-}
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_WORKER_MULTIPROC_METHOD=spawn VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export VLLM_CACHE_ROOT=/data/rtxw01/nbak/robot_intel/kztrgg/.vllm_cache
export XDG_CACHE_HOME=/data/rtxw01/nbak/robot_intel/kztrgg/.cache
export TRITON_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.triton_cache
export TORCHINDUCTOR_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.inductor_cache
export TOKENIZERS_PARALLELISM=false F24_WALLTIME_HOURS=$WALL_H
export PYTHONPATH=$SNAP:$REPO/src
unset HF_TOKEN
now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
printf '{"event":"job_start","job":"%s","host":"%s","gpus":1,"walltime_hours":%s,"stage":"%s","model":"%s","epoch":%s,"utc":"%s","cuda_visible_devices":"%s"}\n' \
  "$LSB_JOBID" "$(hostname -f)" "$WALL_H" "$STAGE" "$MODEL" "$(date +%s)" "$(now)" "${CUDA_VISIBLE_DEVICES:-}" >> "$GPU_LEDGER"
nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv,noheader > "$SNAP/gpu_start_$LSB_JOBID.csv" 2>&1
( while true; do nvidia-smi --query-gpu=timestamp,index,memory.used,utilization.gpu --format=csv,noheader >> "$SNAP/gpu_monitor_$LSB_JOBID.csv" 2>/dev/null; echo "$(date -u +%FT%TZ) tree_rss_kib=$(ps -u kztrgg -o rss= | awk '{s+=$1} END{print s}')" >> "$SNAP/host_rss_$LSB_JOBID.log"; sleep 30; done ) &
MON=$!
LIMIT=$(awk -v h="$WALL_H" 'BEGIN{print int(h*3600-300)}')
cd /tmp
HUB=/data/rtxw01/nbak/robot_intel/hf_cache/hub
case "$STAGE" in
  stage_c)  timeout --kill-after=60 "$LIMIT" "$ENV/bin/python" -m followup24.stage_c worker --run-dir "$RUN" --model "$MODEL" --hub "$HUB" > "$SNAP/worker_$LSB_JOBID.log" 2>&1 ;;
  stage_d)  timeout --kill-after=60 "$LIMIT" "$ENV/bin/python" -m followup24.stage_d worker --run-dir "$RUN" --model "$MODEL" --atlas-run "$ATLAS" --hub "$HUB" > "$SNAP/worker_$LSB_JOBID.log" 2>&1 ;;
  stage_cx) timeout --kill-after=60 "$LIMIT" "$ENV/bin/python" -m followup24.stage_cx worker --run-dir "$RUN" --model "$MODEL" --hub "$HUB" > "$SNAP/worker_$LSB_JOBID.log" 2>&1 ;;
  *) echo "unknown stage" > "$SNAP/worker_$LSB_JOBID.log"; false ;;
esac
RC=$?
kill "$MON" 2>/dev/null
printf '{"event":"job_end","job":"%s","epoch":%s,"utc":"%s","rc":%s}\n' "$LSB_JOBID" "$(date +%s)" "$(now)" "$RC" >> "$GPU_LEDGER"
exit $RC
