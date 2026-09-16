#!/bin/bash
# Re-score every arm from the durable journals and episode records, then regenerate the paper's tables and
# results.txt. No number in the paper is typed by hand; this script is the only path from runs to tables.
# usage: bash finalise.sh <run_id>
set -eu
RUN_ID=$1
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
ENV=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu
ATLAS=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/runs/20260912T221315Z_atlas_build_1f070f
RUN=$REPO/outputs/runs/$RUN_ID
REPORT=$REPO/reports/harness_attr/$RUN_ID
export PYTHONPATH=$REPO:$REPO/src
cd "$REPO"
"$ENV/bin/python" -m harness_attr.score --run-dir "$RUN" --atlas-run "$ATLAS" --report "$REPORT"
"$ENV/bin/python" -m harness_attr.balrog_score --run-dir "$RUN" --report "$REPORT"
"$ENV/bin/python" -m harness_attr.noise_control --run-dir "$RUN" --report "$REPORT"
"$ENV/bin/python" -m harness_attr.paper --report "$REPORT" --out "$REPO/paper2"
"$ENV/bin/python" -m pytest harness_attr/tests followup24/tests -q | tail -3
cp "$REPORT/results.txt" "$REPO/paper2/results.txt" 2>/dev/null || true
echo FINALISE_DONE
