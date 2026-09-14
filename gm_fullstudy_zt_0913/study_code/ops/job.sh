#!/bin/bash
# LSF job body (executed from the job's own snapshot copy): runs the work, then exits.
# GPU_EXCLUDE=<index>  drop a suspected-faulty GPU from the LSF allocation (gc213 GPU 1 crashed the node twice).
# USE_GPUS=<n>         keep only the first n remaining allocated GPUs visible to the workload.
set -uo pipefail
SNAP=$1; shift
source /data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/ops/env_gpu.sh
cd "$SNAP"
exec > >(tee -a "$SNAP/job.log") 2>&1
echo "job ${LSB_JOBID:-none} host $(hostname) start $(date -u +%FT%TZ) LSF CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
if [ -n "${GPU_EXCLUDE:-}" ] && [ -n "${CUDA_VISIBLE_DEVICES:-}" ]; then
  keep=$(echo "$CUDA_VISIBLE_DEVICES" | tr ',' '\n' | grep -v -x "$GPU_EXCLUDE" | head -n "${USE_GPUS:-99}" | paste -sd, -)
  export CUDA_VISIBLE_DEVICES="$keep"
  echo "GPU_EXCLUDE=$GPU_EXCLUDE -> workload CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES"
fi
nvidia-smi --query-gpu=index,name,memory.used,temperature.gpu,power.draw --format=csv,noheader 2>/dev/null
# 5 s GPU telemetry (flushed to the filer) so a node reset leaves evidence behind.
nvidia-smi --query-gpu=timestamp,index,utilization.gpu,memory.used,temperature.gpu,power.draw,clocks_event_reasons.active \
  --format=csv,noheader -l 5 >> "$SNAP/gpu_monitor.csv" 2>/dev/null &
MON=$!
"$ENV/bin/python" -u -m "$@"
rc=$?
kill "$MON" 2>/dev/null
echo "job end $(date -u +%FT%TZ) rc=$rc"
exit $rc
