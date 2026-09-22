#!/bin/bash
# Section 6: paired, per-episode-seeded public-environment evaluation.
# Submits ONLY the model/environment pairs the fail-closed release gate granted (RELEASES.json).
# queue lines: model|envs|policies|episodes_per_task|max_steps|walltime_hours|think
set -u
RUN_ID=$1; QUEUE=$2; SEED_BASE=$3; REP=${4:-0}; MAXJOBS=${MAXJOBS:-4}
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
RUN=$REPO/outputs/runs/$RUN_ID
set +eu; . /lsf/nahpc_wrn/conf/profile.lsf >/dev/null 2>&1; set -u
# Assigned allocation only. Never any host outside it, and never a B200 node.
HOSTS=(dcwipphhgc176 dcwipphhgc172 dcwipphhgc173 dcwipphhgc175 dcwipphhgc177 dcwipphhgc214)
i=0
while read -r spec; do
  [ -z "$spec" ] && continue
  MODEL=${spec%%|*}; rest=${spec#*|}; ENVS=${rest%%|*}; rest=${rest#*|}; POL=${rest%%|*}; rest=${rest#*|}
  EP=${rest%%|*}; rest=${rest#*|}; MS=${rest%%|*}; rest=${rest#*|}; WALL=${rest%%|*}; THINK=${rest##*|}
  # Never hold more than the operator cap, and never queue behind another project's jobs.
  while [ "$(bjobs -u "$USER" -noheader -o job_name 2>/dev/null | grep -cE '^(ha_|hb_|hs_)')" -ge "$MAXJOBS" ]; do sleep 60; done
  H=${HOSTS[$((i % ${#HOSTS[@]}))]}; i=$((i+1))
  case "$H" in dcwipphhgc17*) Q=gpu_large_shared ;; *) Q=gpu_rnd ;; esac
  SAFE=$(echo "$MODEL" | tr / -)
  SNAP=$RUN/jobs/$(date -u +%Y%m%dT%H%M%SZ)_seeded_${SAFE}_${ENVS}
  mkdir -p "$SNAP"
  cp -r "$REPO/harness_attr" "$REPO/followup24" "$SNAP/"
  find "$SNAP" -name __pycache__ -prune -exec rm -rf {} +
  cp "$REPO/harness_attr/ops/balrog_job.sh" "$SNAP/job.sh"
  ( cd "$SNAP" && find harness_attr followup24 -type f | sort | xargs sha256sum > SOURCE_SHA256.txt )
  # The seed base travels in the command line, not the inherited environment, so the submitted
  # job records exactly which worlds it was asked to run.
  bsub -q "$Q" -m "$H" -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -W "${WALL}:00" \
    -J "hs_${SAFE}_${ENVS}" -o "$SNAP/lsf.%J.out" -e "$SNAP/lsf.%J.err" \
    "HA_EPISODE_SEED_BASE=$SEED_BASE HA_GENERATION_REPLICATE=$REP HA_FALLBACK_RNG_VERSION=${HA_FALLBACK_RNG_VERSION:-v2} HA_ENV_SEED_FIX=${HA_ENV_SEED_FIX:-1} bash $SNAP/job.sh $SNAP $RUN_ID $MODEL $ENVS $POL $EP $MS $WALL $THINK 0 $REP"
  sleep 10
done < "$QUEUE"
echo SEEDED_SUBMIT_DONE
