#!/bin/bash
# GM full-study pipeline driver (runs on gc211 under nohup). Hard limits: <=4 GPUs in use at any time,
# nodes dcwipphhgc174/dcwipphhgc175 only, real runs only. Resubmits a dead shard (resume) up to 3 times.
S=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy
A=$S/runs/20260912T221315Z_atlas_build_1f070f
C=$S/runs/20260912T222236Z_context_build_0be287
R=$S/runs/rl_selection_v1.json
LLM=llm_direct,llm_pure_icl,llm_tool,llm_retrieval
set +eu
. /lsf/nahpc_wrn/conf/profile.lsf
cd $S
log() { echo "[$(date -u +%FT%TZ)] $*"; }
declare -A RETRIES

gpus_in_use() { bjobs -u kztrgg -o "job_name:80 gpu_num" -noheader 2>/dev/null | awk '$1 ~ /^rehab_/ {print $2}' | awk '$1 ~ /^[0-9]+$/ {s += $1} END {print s + 0}'; }
job_alive() { bjobs -u kztrgg -J "rehab_$1" -noheader 2>/dev/null | grep -q -E "RUN|PEND"; }
shard_done() { python3 -c "import json,sys; m=json.load(open('$1')); sys.exit(0 if m.get('status')=='complete_local_unpublished' else 1)" 2>/dev/null; }

# ensure_llm <tag> <run_dir> <condition> <shard> <num_shards> <host> <extra args...>
ensure_llm() {
  local tag=$1 dir=$2 cond=$3 shard=$4 n=$5 host=$6; shift 6
  local manifest=$dir/manifest_shard$(printf %02d $shard).json
  if shard_done "$manifest"; then return 0; fi
  if job_alive "$tag" || job_alive "${tag}_retry"; then return 1; fi
  local key="$tag"
  RETRIES[$key]=$(( ${RETRIES[$key]:-0} + 1 ))
  if [ "${RETRIES[$key]}" -gt 4 ]; then log "GIVING UP $tag after retries"; return 2; fi
  while [ "$(gpus_in_use)" -ge 4 ]; do sleep 60; done
  local name=$tag; [ "${RETRIES[$key]}" -gt 1 ] && name=${tag}_retry
  log "submit $name (attempt ${RETRIES[$key]}) cond=$cond shard=$shard/$n host=$host"
  HOST=$host WALL=36:00 bash ops/submit.sh "$name" 1 fullstudy.runner --atlas-run $A --context-run $C \
    --run-dir "$dir" --policies $LLM --condition "$cond" --shard "$shard" --num-shards "$n" --workers 10 \
    --backend vllm --max-input-tokens 12000 --max-model-len 12288 "$@" < /dev/null 2>&1 | tail -1
  sleep 90
  return 1
}

run_stage() {  # run_stage <label> then lines "tag dir cond shard n host extra..."
  local label=$1; shift
  log "STAGE $label start"
  while true; do
    local pending=0 failed=0
    while IFS= read -r spec; do
      [ -z "$spec" ] && continue
      set -- $spec
      ensure_llm "$@"; rc=$?
      [ $rc -eq 1 ] && pending=1
      [ $rc -eq 2 ] && failed=1
    done <<< "$STAGE_SPECS"
    if [ $failed -eq 1 ]; then log "STAGE $label has a permanently failed shard"; return 1; fi
    if [ $pending -eq 0 ]; then log "STAGE $label complete"; return 0; fi
    sleep 120
  done
}

P=$S/runs/eval_v1_primary_llm
STAGE_SPECS="llm_primary_r_s0 $P primary 0 4 dcwipphhgc175
llm_primary_r_s1 $P primary 1 4 dcwipphhgc175
llm_primary_r_s2 $P primary 2 4 dcwipphhgc174
llm_primary_r_s3 $P primary 3 4 dcwipphhgc174"
run_stage primary_llm

T=$S/runs/eval_v1_stationary_llm
STAGE_SPECS="llm_stat_s0 $T stationary 0 4 dcwipphhgc175
llm_stat_s1 $T stationary 1 4 dcwipphhgc175
llm_stat_s2 $T stationary 2 4 dcwipphhgc174
llm_stat_s3 $T stationary 3 4 dcwipphhgc174"
run_stage stationary_llm

STAGE_SPECS="llm_tb_reworded $S/runs/eval_v1_tb_reworded_llm tb_reworded 0 1 dcwipphhgc175 --seeds 101
llm_tb_distractor $S/runs/eval_v1_tb_distractor_llm tb_distractor 0 1 dcwipphhgc175 --seeds 101
llm_tb_rounded_s0 $S/runs/eval_v1_tb_rounded_llm tb_rounded 0 2 dcwipphhgc174 --seeds 101
llm_tb_rounded_s1 $S/runs/eval_v1_tb_rounded_llm tb_rounded 1 2 dcwipphhgc174 --seeds 101"
run_stage trackb_llm

# Neural predictive track (1 GPU) once GPUs are free.
if ! ls $S/runs/*_predictive_neural_*/manifest.json >/dev/null 2>&1; then
  while [ "$(gpus_in_use)" -ge 4 ]; do sleep 60; done
  log "submit predictive_neural"
  HOST=dcwipphhgc175 WALL=24:00 bash ops/submit.sh predictive_neural 1 fullstudy.predictive --part neural --seeds 101,202,303 < /dev/null 2>&1 | tail -1
  sleep 120
  while bjobs -u kztrgg -J rehab_predictive_neural -noheader 2>/dev/null | grep -q -E "RUN|PEND"; do sleep 120; done
  log "predictive_neural finished"
fi

log "submit final analysis (CPU)"
EVAL="$S/runs/eval_v1_primary_nonllm $S/runs/eval_v1_primary_rl $S/runs/eval_v1_primary_llm $S/runs/eval_v1_stationary_nonllm $S/runs/eval_v1_stationary_llm $S/runs/eval_v1_tb_reworded_llm $S/runs/eval_v1_tb_distractor_llm $S/runs/eval_v1_tb_rounded_llm $S/runs/eval_v1_sens_budget_0_6 $S/runs/eval_v1_sens_budget_1_4 $S/runs/eval_v1_sens_grid_coarse $S/runs/eval_v1_sens_grid_fine $S/runs/eval_v1_sens_horizon_32 $S/runs/eval_v1_sens_no_direct_effect $S/runs/eval_v1_sens_population_only"
HOST=dcwipphhgc175 CPU_CORES=16 WALL=24:00 bash ops/submit.sh final_analysis 0 fullstudy.metrics_full --atlas-run $A --eval-runs $EVAL < /dev/null 2>&1 | tail -1
sleep 120
while bjobs -u kztrgg -J rehab_final_analysis -noheader 2>/dev/null | grep -q -E "RUN|PEND"; do sleep 120; done
log "PIPELINE_COMPLETE"
