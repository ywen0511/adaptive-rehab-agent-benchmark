#!/bin/bash
# Harness floor for BALROG: a null agent that never emits a valid action, so the score is the default policy's own
# score. CPU only, no model server. usage: bash balrog_floor_job.sh <snap> <run_id> <envs> <policies> <episodes> <max_steps>
set -u
SNAP=$1; RUN_ID=$2; ENVS=$3; POLICIES=$4; EPISODES=$5; MAXSTEPS=$6
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
BENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/balrog
BALROG=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src
OUT=$REPO/outputs/runs/$RUN_ID/balrog
export HA_NULL_AGENT=1 OPENAI_API_KEY=EMPTY TOKENIZERS_PARALLELISM=false
export XDG_CACHE_HOME=/data/rtxw01/nbak/robot_intel/kztrgg/.cache
mkdir -p "$OUT"
RC=0
# Episodes per task is part of the measurement and must not be pooled across settings.
case "$EPISODES" in 10) ETAG="" ;; *) ETAG="__ep$EPISODES" ;; esac
for POLICY in $(echo "$POLICIES" | tr ',' ' '); do
  export HA_DEFAULT_POLICY=$POLICY
  export HA_SUBSTITUTION_LOG="$OUT/substitutions_null-agent_${ENVS}${ETAG}_${POLICY}.jsonl"
  case "$ENVS" in babyai) SUB="$OUT" ;; *) SUB="$OUT/$ENVS" ;; esac
  mkdir -p "$SUB"
  RESULTS="$SUB/results_null-agent${ETAG}_${POLICY}"
  mkdir -p "$RESULTS"
  STEPS_ARG="eval.max_steps_per_episode=$MAXSTEPS"
  [ "$MAXSTEPS" = "null" ] && STEPS_ARG="eval.max_steps_per_episode=null"
  ( cd "$BALROG" && PYTHONPATH="$SNAP:$BALROG" "$BENV/bin/python" -c "
import harness_attr.balrog_patch
import runpy, sys
sys.argv = ['eval.py', 'envs.names=$ENVS', 'client.client_name=vllm', 'client.model_id=null-agent',
            'client.base_url=http://127.0.0.1:1/v1', 'agent.type=naive', 'eval.num_workers=8',
            'eval.output_dir=$RESULTS', 'eval.save_trajectories=True', 'eval.num_episodes.babyai=$EPISODES',
            'eval.num_episodes.crafter=$EPISODES', '$STEPS_ARG', 'envs.env_kwargs.seed=7']
runpy.run_path('eval.py', run_name='__main__')
" > "$SNAP/floor_${POLICY}.log" 2>&1 ) || RC=$?
done
echo FLOOR_DONE rc=$RC
exit $RC
