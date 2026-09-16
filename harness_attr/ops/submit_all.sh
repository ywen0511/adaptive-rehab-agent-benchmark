#!/bin/bash
# Single submitter for both arms so the operator's 4-GPU cap is enforced across them.
# Combined queue lines:  e1|<model>|<stages>|<conditions>|<walltime>
#                        e2|<model>|<envs>|<policies>|<episodes>|<max_steps>|<walltime>
set -u
RUN_ID=$1; QUEUE=$2; MAXJOBS=${MAXJOBS:-4}
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
RUN=$REPO/outputs/runs/$RUN_ID
set +eu; . /lsf/nahpc_wrn/conf/profile.lsf >/dev/null 2>&1; set -u
HOSTS=(dcwipphhgc214 dcwipphhgc213 dcwipphhgc172 dcwipphhgc173 dcwipphhgc175 dcwipphhgc176 dcwipphhgc177)
mine() { bjobs -u "$USER" -noheader -o 'job_name' 2>/dev/null | grep -cE '^(ha_|hb_)'; }
free_host() {
  for h in "${HOSTS[@]}"; do
    [ "$(bhosts -w "$h" 2>/dev/null | awk 'NR>1{print $2}')" = ok ] || continue
    c=$(bhosts -gpu "$h" 2>/dev/null | awk 'NR>1 && $NF==0 && $(NF-3)==0 {c++} END{print c+0}')
    [ "${c:-0}" -ge 1 ] && { echo "$h"; return 0; }
  done
  return 1
}
i=0
while IFS= read -r spec; do
  [ -z "$spec" ] && continue
  ARM=${spec%%|*}; rest=${spec#*|}
  MODEL=${rest%%|*}; rest=${rest#*|}
  while [ "$(mine)" -ge "$MAXJOBS" ]; do sleep 60; done
  H=$(free_host) || { sleep 120; H=${HOSTS[$((i % ${#HOSTS[@]}))]}; }
  i=$((i+1))
  case "$H" in dcwipphhgc17*) Q=gpu_large_shared ;; *) Q=gpu_rnd ;; esac
  SAFE=$(echo "$MODEL" | tr / -)
  SNAP=$RUN/jobs/$(date -u +%Y%m%dT%H%M%SZ)_${ARM}_${SAFE}_$$
  mkdir -p "$SNAP"
  cp -r "$REPO/harness_attr" "$REPO/followup24" "$SNAP/" 2>/dev/null
  find "$SNAP" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
  ( cd "$SNAP" && find harness_attr followup24 -type f | sort | xargs sha256sum > SOURCE_SHA256.txt )
  if [ "$ARM" = e1 ]; then
    STAGES=${rest%%|*}; rest=${rest#*|}; CONDS=${rest%%|*}; WALL=${rest##*|}
    cp "$REPO/harness_attr/ops/job.sh" "$SNAP/job.sh"
    WALLSPEC=$(awk -v h="$WALL" 'BEGIN{printf "%d:%02d", int(h), (h-int(h))*60}')
    bsub -q "$Q" -m "$H" -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -W "$WALLSPEC" \
      -J "ha_${SAFE}" -o "$SNAP/lsf.%J.out" -e "$SNAP/lsf.%J.err" \
      "bash $SNAP/job.sh $SNAP $RUN_ID $MODEL $STAGES $CONDS $WALL"
  else
    ENVS=${rest%%|*}; rest=${rest#*|}; POL=${rest%%|*}; rest=${rest#*|}
    EP=${rest%%|*}; rest=${rest#*|}; MS=${rest%%|*}; rest=${rest#*|}; WALL=${rest%%|*}; THINK=${rest##*|}
    [ "$THINK" = "$WALL" ] && THINK=0
    cp "$REPO/harness_attr/ops/balrog_job.sh" "$SNAP/job.sh"
    bsub -q "$Q" -m "$H" -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -W "${WALL}:00" \
      -J "hb_${SAFE}" -o "$SNAP/lsf.%J.out" -e "$SNAP/lsf.%J.err" \
      "bash $SNAP/job.sh $SNAP $RUN_ID $MODEL $ENVS $POL $EP $MS $WALL $THINK"
  fi
  sleep 20
done < "$QUEUE"
echo SUBMIT_ALL_DONE
