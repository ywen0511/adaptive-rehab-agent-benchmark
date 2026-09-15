# Exact commands executed for followup24_v1 (tested on GM Warren login host dcwipphhgc211)

All commands run from an unrelated working directory (`/tmp`). They use the receiving acceptance's
isolated locked environment (`<repo>/.venv`, CPython 3.11.16, used read-only; nothing installed) with
`PYTHONPATH=<repo>`. Every compute command is wrapped by the cooperative CPU supervisor, which enforces
one process at a time, single numerical threads, <=1800 s per command, <=2 GiB tree RSS and the 4-hour
append-only ledger.

```bash
REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark   # this checkout
STUDY=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy                 # operator-supplied GM study root
ID=followup24_v1_20260914T041103Z
export PYTHONPATH=$REPO
PY=$REPO/.venv/bin/python
SUP="$PY -m followup24.supervise --ledger $REPO/reports/followup24/$ID/CPU_LEDGER.jsonl"
ATLAS=$STUDY/runs/20260912T221315Z_atlas_build_1f070f
CTX=$STUDY/runs/20260912T222236Z_context_build_0be287
AUDIT=$REPO/outputs/runs/$ID/audit
cd /tmp

# Stage A: code reconciliation, full stream recomputation, byte inventory
$SUP --label reconcile --timeout 600 -- $PY -m followup24.audit_evidence reconcile --study-root $STUDY --out $AUDIT
for run in eval_v2_abl_constrained eval_v1_primary_llm eval_v2_abl_repair_none eval_v1_primary_rl eval_v1_primary_nonllm; do
  $SUP --label recompute_$run --timeout 1800 -- $PY -m followup24.audit_evidence recompute --run $run \
      --study-root $STUDY --atlas-run $ATLAS --corpus $CTX/corpus.jsonl.gz --out $AUDIT
done
$SUP --label inventory --timeout 1800 -- $PY -m followup24.audit_evidence inventory --study-root $STUDY --out $AUDIT

# Stage A aggregation (coverage, reconstructed summaries/intervals, integrity, prior/corpus audit)
$SUP --label audit_summary --timeout 1200 -- $PY -m followup24.audit_summary --audit $AUDIT \
    --report $REPO/reports/followup24/$ID/stageA --atlas-run $ATLAS --context-run $CTX \
    --published-summary $REPO/gm_fullstudy_zt_0913/results/analysis/20260913T145551Z_analysis_58f05f/summary_cells.csv

# Stage B: invariant tests (the historical-retriever probe uses the GM study code path)
$SUP --label tests --timeout 900 -- env REHAB_GM_STUDY_CODE=$STUDY $PY -m pytest -q -p no:cacheprovider $REPO/followup24/tests

# Stage B: CPU feedback diagnostic and its semantic replay (0 model calls)
$SUP --label cpu_feedback --timeout 1800 -- $PY -m followup24.feedback_diagnostic run --atlas-run $ATLAS \
    --bundle $REPO/outputs/runs/$ID/cpu_feedback --report $REPO/reports/followup24/$ID
$SUP --label cpu_feedback_replay --timeout 1800 --final-validation -- $PY -m followup24.feedback_diagnostic replay \
    --atlas-run $ATLAS --bundle $REPO/outputs/runs/$ID/cpu_feedback
```

Commands for Stage C/D were not implemented or run (see `FINAL_REPORT.md`). `ops/pipeline*` was not run.
No `git commit`, `git push` or HF upload was run.
