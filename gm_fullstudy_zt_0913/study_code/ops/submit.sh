#!/bin/bash
# Run on gc211. Snapshot the code, then submit ONE self-terminating LSF job.
# usage: HOST=dcwipphhgc175 ops/submit.sh <job_name> <n_gpus> <python -m module> [args...]
#   n_gpus=0 submits a CPU-only job (queue normal) pinned to HOST.
set -euo pipefail
STUDY=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy
NAME=$1; NGPU=$2; shift 2
HOST=${HOST:?set HOST (study nodes: dcwipphhgc174 / dcwipphhgc175)}
SNAP=$STUDY/jobs/$(date -u +%Y%m%dT%H%M%SZ)_$NAME
mkdir -p "$SNAP"
cp -r "$STUDY/fullstudy" "$STUDY/configs" "$SNAP/"
cp "$STUDY/ops/job.sh" "$SNAP/job.sh"
find "$SNAP" -name __pycache__ -prune -exec rm -rf {} +
printf '%q ' "$@" > "$SNAP/command.txt"
set +eu  # profile.lsf returns nonzero from an internal Cray probe and references unset vars
. /lsf/nahpc_wrn/conf/profile.lsf
set -eu
case "$HOST" in
  dcwipphhgc17[2-7]) GPUQ=gpu_large_shared ;;
  *) GPUQ=gpu_rnd ;;
esac
if [ "$NGPU" -gt 0 ]; then
  QUEUE=$GPUQ
  GPUARG=(-gpu "num=$NGPU:mode=shared:j_exclusive=yes")
  CORES=${CPU_CORES:-$((NGPU * 12))}
else
  QUEUE=normal
  GPUARG=()
  CORES=${CPU_CORES:-32}
fi
bsub -q "$QUEUE" -m "$HOST" -n "$CORES" -R "span[hosts=1]" "${GPUARG[@]}" -W "${WALL:-72:00}" \
  -J "rehab_$NAME" -o "$SNAP/lsf.%J.out" -e "$SNAP/lsf.%J.err" \
  "bash $SNAP/job.sh $SNAP $*"
echo "snapshot: $SNAP"
