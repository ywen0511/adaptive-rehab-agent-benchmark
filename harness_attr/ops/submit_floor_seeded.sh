#!/bin/bash
# Null-agent harness floor on the SAME per-episode-seeded worlds as the model runs, so the floor
# is a paired comparison rather than a different sample. CPU only: no model server, no GPU.
set -u
RUN_ID=$1; SEED_BASE=$2; EP=$3; REP=${4:-0}
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
RUN=$REPO/outputs/runs/$RUN_ID
set +eu; . /lsf/nahpc_wrn/conf/profile.lsf >/dev/null 2>&1; set -u
submit() {
  ENVS=$1; POL=$2
  SNAP=$RUN/jobs/$(date -u +%Y%m%dT%H%M%SZ)_floorseeded_${ENVS}
  mkdir -p "$SNAP"
  cp -r "$REPO/harness_attr" "$REPO/followup24" "$SNAP/"
  find "$SNAP" -name __pycache__ -prune -exec rm -rf {} +
  cp "$REPO/harness_attr/ops/balrog_floor_job.sh" "$SNAP/job.sh"
  ( cd "$SNAP" && find harness_attr followup24 -type f | sort | xargs sha256sum > SOURCE_SHA256.txt )
  bsub -q normal -n 8 -R "span[hosts=1]" -W "3:00" -J "hs_floor_${ENVS}" \
    -o "$SNAP/lsf.%J.out" -e "$SNAP/lsf.%J.err" \
    "HA_EPISODE_SEED_BASE=$SEED_BASE HA_GENERATION_REPLICATE=$REP bash $SNAP/job.sh $SNAP $RUN_ID $ENVS $POL $EP null"
  sleep 5
}
submit babyai  benchmark,random_valid,expert
submit crafter benchmark,random_valid
echo FLOOR_SUBMIT_DONE
