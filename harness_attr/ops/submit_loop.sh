#!/bin/bash
# Keep at most MAXJOBS of this study's GPU jobs in the queue at once (operator cap: 4 GPUs).
# usage: bash submit_loop.sh <run_id> <queue_file>  (queue file: one "model|stages|conditions|walltime" per line)
set -u
RUN_ID=$1; QUEUE=$2; MAXJOBS=${MAXJOBS:-4}
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
RUN=$REPO/outputs/runs/$RUN_ID
set +eu; . /lsf/nahpc_wrn/conf/profile.lsf >/dev/null 2>&1; set -u
HOSTS=(dcwipphhgc214 dcwipphhgc217 dcwipphhgc213 dcwipphhgc172 dcwipphhgc173 dcwipphhgc175 dcwipphhgc176 dcwipphhgc177)
free_host() {
  for h in "${HOSTS[@]}"; do
    line=$(bhosts -gpu "$h" 2>/dev/null | awk 'NR>1 && $NF==0 && $(NF-3)==0 {c++} END{print c+0}')
    st=$(bhosts -w "$h" 2>/dev/null | awk 'NR>1{print $2}')
    [ "$st" = ok ] || continue
    if [ "${line:-0}" -ge 1 ]; then echo "$h"; return 0; fi
  done
  return 1
}
while read -r spec; do
  [ -z "$spec" ] && continue
  MODEL=${spec%%|*}; rest=${spec#*|}; STAGES=${rest%%|*}; rest=${rest#*|}; CONDS=${rest%%|*}; WALL=${rest##*|}
  while [ "$(bjobs -u "$USER" -noheader -o 'job_name' 2>/dev/null | grep -cE '^(ha_|hb_)')" -ge "$MAXJOBS" ]; do sleep 60; done
  H=$(free_host) || { sleep 120; H=${HOSTS[0]}; }
  SAFE=$(echo "$MODEL" | tr / -)
  SNAP=$RUN/jobs/$(date -u +%Y%m%dT%H%M%SZ)_${SAFE}_$(echo "$CONDS" | cut -c1-12)
  mkdir -p "$SNAP"
  cp -r "$REPO/harness_attr" "$REPO/followup24" "$SNAP/" 2>/dev/null
  find "$SNAP" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
  cp "$REPO/harness_attr/ops/job.sh" "$SNAP/job.sh"
  ( cd "$SNAP" && find harness_attr followup24 -type f | sort | xargs sha256sum > SOURCE_SHA256.txt )
  WALLSPEC=$(awk -v h="$WALL" 'BEGIN{printf "%d:%02d", int(h), (h-int(h))*60}')
  case "$H" in dcwipphhgc17*) Q=gpu_large_shared ;; *) Q=gpu_rnd ;; esac
  bsub -q "$Q" -m "$H" -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -W "$WALLSPEC" \
    -J "ha_${SAFE}" -o "$SNAP/lsf.%J.out" -e "$SNAP/lsf.%J.err" \
    "bash $SNAP/job.sh $SNAP $RUN_ID $MODEL $STAGES $CONDS $WALL"
  sleep 20
done < "$QUEUE"
echo SUBMIT_LOOP_DONE
