#!/bin/bash
# Queue BALROG arm jobs, at most MAXJOBS GPU jobs of this study at a time (operator cap: 4).
# queue file lines: model|envs|policies|episodes|max_steps|walltime_hours
set -u
RUN_ID=$1; QUEUE=$2; MAXJOBS=${MAXJOBS:-4}
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
RUN=$REPO/outputs/runs/$RUN_ID
set +eu; . /lsf/nahpc_wrn/conf/profile.lsf >/dev/null 2>&1; set -u
HOSTS=(dcwipphhgc176 dcwipphhgc172 dcwipphhgc173 dcwipphhgc175 dcwipphhgc177 dcwipphhgc214 dcwipphhgc213)
i=0
while read -r spec; do
  [ -z "$spec" ] && continue
  MODEL=${spec%%|*}; rest=${spec#*|}; ENVS=${rest%%|*}; rest=${rest#*|}; POL=${rest%%|*}; rest=${rest#*|}
  EP=${rest%%|*}; rest=${rest#*|}; MS=${rest%%|*}; WALL=${rest##*|}
  while [ "$(bjobs -u "$USER" -noheader -o job_name 2>/dev/null | grep -cE "^(ha_|hb_)")" -ge "$MAXJOBS" ]; do sleep 60; done
  H=${HOSTS[$((i % ${#HOSTS[@]}))]}; i=$((i+1))
  case "$H" in dcwipphhgc17*) Q=gpu_large_shared ;; *) Q=gpu_rnd ;; esac
  SAFE=$(echo "$MODEL" | tr / -)
  SNAP=$RUN/jobs/$(date -u +%Y%m%dT%H%M%SZ)_balrog_${SAFE}
  mkdir -p "$SNAP"
  cp -r "$REPO/harness_attr" "$REPO/followup24" "$SNAP/"
  find "$SNAP" -name __pycache__ -prune -exec rm -rf {} +
  cp "$REPO/harness_attr/ops/balrog_job.sh" "$SNAP/job.sh"
  ( cd "$SNAP" && find harness_attr followup24 -type f | sort | xargs sha256sum > SOURCE_SHA256.txt )
  bsub -q "$Q" -m "$H" -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -W "${WALL}:00" \
    -J "hb_${SAFE}" -o "$SNAP/lsf.%J.out" -e "$SNAP/lsf.%J.err" \
    "bash $SNAP/job.sh $SNAP $RUN_ID $MODEL $ENVS $POL $EP $MS $WALL"
  sleep 15
done < "$QUEUE"
echo BALROG_SUBMIT_DONE
