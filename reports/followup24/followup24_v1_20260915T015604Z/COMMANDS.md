# Commands executed (Stage C/D continuation)

```bash
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
STUDY=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy
ID=followup24_v1_20260915T015604Z
G=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu/bin/python
ATLAS=$STUDY/runs/20260912T221315Z_atlas_build_1f070f
SUP="$REPO/.venv/bin/python -m followup24.supervise --ledger <ledger>"
cd /tmp

# tests (fake backend), both interpreters
$SUP --label tests_all --timeout 900 -- env REHAB_GM_STUDY_CODE=$STUDY $REPO/.venv/bin/python -m pytest -q -p no:cacheprovider $REPO/followup24/tests
$SUP --label tests_all_py312_gpuenv --timeout 900 -- env PYTHONPATH=$REPO:$REPO/src REHAB_GM_STUDY_CODE=$STUDY $G -m pytest -q -p no:cacheprovider $REPO/followup24/tests

# freeze (CPU; no model load)
$SUP --label freeze_stage_cd --timeout 1800 -- env PYTHONPATH=$REPO:$REPO/src $G -m followup24.stage_c freeze --repo $REPO \
  --run-dir $REPO/outputs/runs/$ID --atlas-run $ATLAS --hub /data/rtxw01/nbak/robot_intel/hf_cache/hub \
  --original-run-id followup24_v1_20260914T041103Z --model Qwen/Qwen3-8B

# GPU jobs (code snapshot per job; one GPU; self-terminating)
bsub -q gpu_rnd -m dcwipphhgc214 -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -W 1:00 -J f24_stage_c \
  -o $SNAP/lsf.%J.out -e $SNAP/lsf.%J.err "bash $SNAP/gpu_job.sh $SNAP stage_c $ID 1"
bsub -q gpu_rnd -m dcwipphhgc214 -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -W 1:30 -J f24_stage_d \
  -o $SNAP/lsf.%J.out -e $SNAP/lsf.%J.err "bash $SNAP/gpu_job.sh $SNAP stage_d $ID 1.5"

# amendment 01: Llama license/access/hash verification (existing HF login), then freeze the amendment
$SUP --label llama_license_verification --timeout 900 -- env PYTHONPATH=$REPO:$REPO/src HF_HOME=/data/rtxw01/nbak/robot_intel/hf_cache $G -m followup24.model_license \
  --hub /data/rtxw01/nbak/robot_intel/hf_cache/hub --model meta-llama/Llama-3.1-8B-Instruct --revision 0e9e39f249a16976918f6564b8830bc894c89659 \
  --out $REPO/outputs/runs/$ID/models/llama_license
$SUP --label amendment_01_freeze --timeout 1800 -- env PYTHONPATH=$REPO:$REPO/src $G -m followup24.stage_c amend --run-dir $REPO/outputs/runs/$ID --atlas-run $ATLAS \
  --hub /data/rtxw01/nbak/robot_intel/hf_cache/hub
# (then the amendment SHA-256 was appended to reports/followup24/$ID/LEDGER.jsonl as event release_amendment)

# amendment jobs (gpu_job.sh <snap> <stage> <run_id> <walltime_h> <model>)
bsub ... -W 1:00 -J f24_stage_c_llama   "bash $SNAP/gpu_job.sh $SNAP stage_c  $ID 1   meta-llama/Llama-3.1-8B-Instruct"
bsub ... -W 1:00 -J f24_stage_cx_qwen   "bash $SNAP/gpu_job.sh $SNAP stage_cx $ID 1   Qwen/Qwen3-8B"
bsub ... -W 1:30 -J f24_stage_d_llama   "bash $SNAP/gpu_job.sh $SNAP stage_d  $ID 1.5 meta-llama/Llama-3.1-8B-Instruct"
bsub ... -W 1:00 -J f24_stage_cx_llama  "bash $SNAP/gpu_job.sh $SNAP stage_cx $ID 1   meta-llama/Llama-3.1-8B-Instruct"
# (bsub ... = -q gpu_rnd -m dcwipphhgc214 -n 8 -R "span[hosts=1]" -gpu "num=1:mode=shared:j_exclusive=yes" -o/-e in $SNAP)

# CPU scoring / baselines / replay
$SUP --label stage_c_score --timeout 1200 -- env PYTHONPATH=$REPO:$REPO/src $G -m followup24.stage_c score --run-dir $REPO/outputs/runs/$ID --atlas-run $ATLAS --model Qwen/Qwen3-8B --report $REPO/reports/followup24/$ID
$SUP --label stage_d_cpu_baselines --timeout 900 -- env PYTHONPATH=$REPO:$REPO/src $G -m followup24.stage_d baselines --run-dir $REPO/outputs/runs/$ID --atlas-run $ATLAS
$SUP --label stage_d_score --timeout 1200 -- env PYTHONPATH=$REPO:$REPO/src $G -m followup24.stage_d score --run-dir $REPO/outputs/runs/$ID --atlas-run $ATLAS --model Qwen/Qwen3-8B --report $REPO/reports/followup24/$ID
for M in Qwen/Qwen3-8B meta-llama/Llama-3.1-8B-Instruct; do   # Llama C/D and both cx arms after amendment 01
  $SUP --label score --timeout 1200 -- env PYTHONPATH=$REPO:$REPO/src $G -m followup24.stage_cx score --run-dir $REPO/outputs/runs/$ID --atlas-run $ATLAS --model $M --report $REPO/reports/followup24/$ID
done
```

`$SNAP` is `outputs/runs/$ID/jobs/<timestamp>_stage_{c,d}`, a copy of `followup24/` with `SOURCE_SHA256.txt`. No git
commit, push or HF upload was run.
