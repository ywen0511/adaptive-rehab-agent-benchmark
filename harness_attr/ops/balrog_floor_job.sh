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
# Per-episode seeding is opt-in so historical runs stay reproducible byte for byte.
export HA_EPISODE_SEED_BASE="${HA_EPISODE_SEED_BASE:-}"
export HA_GENERATION_REPLICATE="${HA_GENERATION_REPLICATE:-0}"
# Fallback RNG stream version. v1 is the legacy stream, in which the episode identity was
# never bound and every episode keyed on "na"; it exists only to replay old artifacts.
export HA_FALLBACK_RNG_VERSION="${HA_FALLBACK_RNG_VERSION:-v2}"
# Crafter ignored the configured seed: crafter.Env draws its world seed from the global
# numpy stream at construction. harness_attr.balrog_patch injects the configured seed.
# Tagged so corrected runs never pool with the earlier unseeded-Crafter artifacts.
export HA_ENV_SEED_FIX="${HA_ENV_SEED_FIX:-1}"
# Floor replicate index. Replicates of one condition must land in DISTINCT directories: a
# strict panel loader cannot distinguish a second realisation from a duplicate identity, and
# should not have to guess.
export HA_FLOOR_REPLICATE="${HA_FLOOR_REPLICATE:-0}"
# Negative control only; tags its own output so it can never pool with a reported run.
export HA_EXPERT_LIVE_PLANNING="${HA_EXPERT_LIVE_PLANNING:-0}"
export HA_EXPERT_VIS_MASK="${HA_EXPERT_VIS_MASK:-1}"
export XDG_CACHE_HOME=/data/rtxw01/nbak/robot_intel/kztrgg/.cache
mkdir -p "$OUT"
RC=0
# Episodes per task is part of the measurement and must not be pooled across settings.
case "$EPISODES" in 10) ETAG="" ;; *) ETAG="__ep$EPISODES" ;; esac
# Per-episode seeding tags the result directory so seeded runs are never pooled with the
# historical fixed-seed runs.
case "$HA_EPISODE_SEED_BASE" in "") STAG="" ;; *) STAG="__seed${HA_EPISODE_SEED_BASE}r${HA_GENERATION_REPLICATE}" ;; esac
# The RNG version is part of the condition identity: a v2 run must never pool with the
# v1 artifacts, which were produced by the unbound-identity stream.
case "$HA_EPISODE_SEED_BASE" in "") ;; *) STAG="${STAG}__rng${HA_FALLBACK_RNG_VERSION}" ;; esac
case "$HA_ENV_SEED_FIX" in 1) STAG="${STAG}__cfix" ;; esac
case "$HA_FLOOR_REPLICATE" in 0) ;; *) STAG="${STAG}__fr${HA_FLOOR_REPLICATE}" ;; esac
case "$HA_EXPERT_LIVE_PLANNING" in 1) STAG="${STAG}__liveplan" ;; esac
case "$HA_EXPERT_VIS_MASK" in 0) STAG="${STAG}__vis0" ;; esac
for POLICY in $(echo "$POLICIES" | tr ',' ' '); do
  export HA_DEFAULT_POLICY=$POLICY
  export HA_SUBSTITUTION_LOG="$OUT/substitutions_null-agent_${ENVS}${ETAG}${STAG}_${POLICY}.jsonl"
  case "$ENVS" in babyai) SUB="$OUT" ;; *) SUB="$OUT/$ENVS" ;; esac
  mkdir -p "$SUB"
  RESULTS="$SUB/results_null-agent${ETAG}${STAG}_${POLICY}"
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
