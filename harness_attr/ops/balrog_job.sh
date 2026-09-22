#!/bin/bash
# BALROG arm: serve one local open-weight model with vLLM, then run BALROG under one or more default policies.
# usage: bash balrog_job.sh <snapshot_dir> <run_id> <model_id> <envs> <policies> <episodes> <max_steps> <walltime_hours> [think]
# think=1 leaves the model's own default decoding (thinking enabled for reasoning families); think=0 disables it.
set -u
SNAP=$1; RUN_ID=$2; MODEL=$3; ENVS=$4; POLICIES=$5; EPISODES=$6; MAXSTEPS=$7; WALL_H=$8; THINK=${9:-0}; CORRUPT=${10:-0}; REP=${11:-0}
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
GPUENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu
BENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/balrog
BALROG=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src
HUB=/data/rtxw01/nbak/robot_intel/hf_cache/hub
OUT=$REPO/outputs/runs/$RUN_ID/balrog
GPU_LEDGER=$REPO/reports/harness_attr/$RUN_ID/GPU_LEDGER.jsonl
export CUDA_HOME=$GPUENV/lib/python3.12/site-packages/nvidia/cu13
export PATH=$CUDA_HOME/bin:$GPUENV/bin:$PATH
export LD_LIBRARY_PATH=$GPUENV/lib:$CUDA_HOME/lib:${LD_LIBRARY_PATH:-}
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_WORKER_MULTIPROC_METHOD=spawn VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export VLLM_CACHE_ROOT=/data/rtxw01/nbak/robot_intel/kztrgg/.vllm_cache
export XDG_CACHE_HOME=/data/rtxw01/nbak/robot_intel/kztrgg/.cache
export TRITON_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.triton_cache
export TORCHINDUCTOR_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.inductor_cache
export FLASHINFER_CACHE_DIR=/data/rtxw01/nbak/robot_intel/kztrgg/.flashinfer_cache
export TOKENIZERS_PARALLELISM=false OPENAI_API_KEY=EMPTY
# Per-episode seeding (E3). Opt-in so historical fixed-seed runs stay byte-reproducible. When set,
# harness_attr.balrog_patch derives each episode's environment seed from (base, env, task, episode index,
# replicate), which makes episode i the SAME world in every condition and different across episodes.
export HA_EPISODE_SEED_BASE="${HA_EPISODE_SEED_BASE:-}"
export HA_GENERATION_REPLICATE="${HA_GENERATION_REPLICATE:-0}"
# Fallback RNG stream version. v1 is the legacy stream, in which the episode identity was
# never bound and every episode keyed on "na"; it exists only to replay old artifacts.
export HA_FALLBACK_RNG_VERSION="${HA_FALLBACK_RNG_VERSION:-v2}"
# Crafter ignored the configured seed: crafter.Env draws its world seed from the global
# numpy stream at construction. harness_attr.balrog_patch injects the configured seed.
# Tagged so corrected runs never pool with the earlier unseeded-Crafter artifacts.
export HA_ENV_SEED_FIX="${HA_ENV_SEED_FIX:-1}"
case "$HA_EPISODE_SEED_BASE" in "") STAG="" ;; *) STAG="__seed${HA_EPISODE_SEED_BASE}r${HA_GENERATION_REPLICATE}" ;; esac
# The RNG version is part of the condition identity: a v2 run must never pool with the
# v1 artifacts, which were produced by the unbound-identity stream.
case "$HA_EPISODE_SEED_BASE" in "") ;; *) STAG="${STAG}__rng${HA_FALLBACK_RNG_VERSION}" ;; esac
case "$HA_ENV_SEED_FIX" in 1) STAG="${STAG}__cfix" ;; esac
if [ "$THINK" = 1 ]; then export HA_DISABLE_THINKING=0; TAG="__think"; else
  case "$MODEL" in Qwen/Qwen3*|HuggingFaceTB/SmolLM3*) export HA_DISABLE_THINKING=1 ;; *) export HA_DISABLE_THINKING=0 ;; esac
  TAG=""
fi
export NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
unset HF_TOKEN
now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
SAFE=$(echo "$MODEL" | tr / -)
MODEL_PATH=$(ls -d $HUB/models--$(echo "$MODEL" | sed 's|/|--|')/snapshots/*/ | head -1)
PORT=$((8000 + RANDOM % 900))
printf '{"event":"job_start","job":"%s","host":"%s","gpus":1,"walltime_hours":%s,"model":"%s","arm":"balrog","envs":"%s","policies":"%s","epoch":%s,"utc":"%s","cuda_visible_devices":"%s"}\n' \
  "$LSB_JOBID" "$(hostname -f)" "$WALL_H" "$MODEL" "$ENVS" "$POLICIES" "$(date +%s)" "$(now)" "${CUDA_VISIBLE_DEVICES:-}" >> "$GPU_LEDGER"
mkdir -p "$OUT"
"$GPUENV/bin/python" -m vllm.entrypoints.openai.api_server --model "$MODEL_PATH" --served-model-name "$MODEL" \
  --max-model-len 16384 --gpu-memory-utilization 0.80 --max-num-seqs 32 --port "$PORT" --seed 0 \
  --disable-log-stats > "$SNAP/vllm_$LSB_JOBID.log" 2>&1 &
SERVER=$!
for i in $(seq 1 120); do
  curl -sf "http://127.0.0.1:$PORT/v1/models" > /dev/null && break
  sleep 10
done
curl -sf "http://127.0.0.1:$PORT/v1/models" > "$SNAP/server_models_$LSB_JOBID.json" || { echo "server failed"; kill $SERVER; exit 4; }
RC=0
for SPEC in $(echo "$POLICIES" | tr ',' ' '); do
  # "policy[@forced_invalid][:run_index]"; the run index tags repeats of the SAME policy against one server,
  # which is how we measure run-order nondeterminism rather than attributing it to the policy.
  BASE=${SPEC%%:*}
  case "$SPEC" in *:*) RUNIDX=${SPEC##*:} ;; *) RUNIDX="" ;; esac
  POLICY=${BASE%%@*}
  case "$BASE" in *@*) P=${BASE#*@} ;; *) P=$CORRUPT ;; esac
  export HA_DEFAULT_POLICY=$POLICY HA_CORRUPT_P=$P
  case "$P" in 0|0.0) PTAG="" ;; *) PTAG="__cp$(echo "$P" | tr -d '.')" ;; esac
  case "${RUNIDX:-$REP}" in 0|"") RTAG="" ;; *) RTAG="__rep${RUNIDX:-$REP}" ;; esac
  case "$EPISODES" in 10) ETAG="" ;; *) ETAG="__ep$EPISODES" ;; esac
  export OPENAI_BASE_URL="http://127.0.0.1:$PORT/v1"
  export HA_SUBSTITUTION_LOG="$OUT/substitutions_${SAFE}_${ENVS}${TAG}${PTAG}${ETAG}${STAG}${RTAG}_${POLICY}.jsonl"
  # Results are scoped per environment, matching the floor job: a Crafter run must not land in BabyAI's namespace.
  case "$ENVS" in babyai) SUB="$OUT" ;; *) SUB="$OUT/$ENVS" ;; esac
  mkdir -p "$SUB"
  RESULTS="$SUB/results_${SAFE}${TAG}${PTAG}${ETAG}${STAG}${RTAG}_${POLICY}"
  mkdir -p "$RESULTS"
  ( cd "$BALROG" && PYTHONPATH="$SNAP:$BALROG" "$BENV/bin/python" -c "
import harness_attr.balrog_patch  # patches the default policy before hydra starts
import runpy, sys
sys.argv = ['eval.py', 'envs.names=$ENVS', 'client.client_name=vllm', 'client.model_id=$MODEL',
            'client.base_url=http://127.0.0.1:$PORT/v1', 'client.generate_kwargs.temperature=0.0',
            'client.generate_kwargs.max_tokens=512', 'agent.type=naive', 'agent.max_text_history=16',
            'eval.num_workers=8', 'eval.output_dir=$RESULTS', 'eval.save_trajectories=True',
            'eval.num_episodes.babyai=$EPISODES', 'eval.num_episodes.crafter=$EPISODES',
            'eval.max_steps_per_episode=$MAXSTEPS', 'envs.env_kwargs.seed=7']
runpy.run_path('eval.py', run_name='__main__')
" > "$SNAP/balrog_${SAFE}${TAG}${PTAG}${ETAG}${STAG}${RTAG}_${POLICY}_$LSB_JOBID.log" 2>&1 ) || RC=$?
done
kill $SERVER 2>/dev/null; sleep 10; kill -9 $SERVER 2>/dev/null
printf '{"event":"job_end","job":"%s","epoch":%s,"utc":"%s","rc":%s,"model":"%s","arm":"balrog"}\n' "$LSB_JOBID" "$(date +%s)" "$(now)" "$RC" "$MODEL" >> "$GPU_LEDGER"
exit $RC
