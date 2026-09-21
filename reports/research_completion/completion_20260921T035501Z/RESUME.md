# RESUME — how to pick this up

Run `completion_20260921T035501Z`. Everything below is on the cluster; nothing is pushed.

## Where things are

    REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
    $REPO/reports/research_completion/completion_20260921T035501Z/   # this phase's outputs
    $REPO/paper2/main.pdf                                            # 35 pages, builds clean
    $REPO/outputs/runs/harness_attr_20260916T034836Z/balrog/         # episode records

Read in this order: `FINAL_REPORT.md`, `SECTION6_RESULTS.md`, `BLOCKERS.md`.

## Environments

| Purpose | Interpreter |
| --- | --- |
| analysis, tests, figures | `/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu/bin/python` (has pytest, scipy, PyMuPDF) |
| anything importing BALROG | `/data/rtxw01/nbak/robot_intel/kztrgg/envs/balrog/bin/python`, with `PYTHONPATH=$REPO:$BALROG` where `BALROG=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src` |
| LaTeX | `export PATH=/data/rtxw01/nbak/robot_intel/kztrgg/texlive2025/bin/x86_64-linux:$PATH` |

Access: `ssh -o ControlMaster=no -o ControlPath=none gc211` (the mux options matter — a stale one
hangs). LSF: `. /lsf/nahpc_wrn/conf/profile.lsf`. Short hostnames do **not** resolve from gc211; use
`dcwipphhgc172` etc.

## Reproduce everything

    cd $REPO
    PY=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu/bin/python

    $PY -m pytest evidence_audit/tests/ -q                    # 71 tests

    # paired analysis, macros, tables, figure  (all read the episode records directly)
    $PY evidence_audit/paired_analysis.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --episodes 32 --out reports/research_completion/completion_20260921T035501Z/PAIRED_RESULTS.json
    $PY evidence_audit/paper_assets.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out-macros paper2/macros_paired.tex --out-tables paper2/tables
    $PY evidence_audit/figures_paired.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out paper2/figures/fig_floor_vs_models.pdf
    $PY -m evidence_audit.corrected_assets \
        --audit-dir reports/research_completion/completion_20260921T035501Z \
        --balrog-summary reports/harness_attr/harness_attr_20260916T034836Z/balrog_summary.csv \
        --run-root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out paper2/tables_corrected
    cp paper2/tables_corrected/macros_corrected.tex paper2/macros_corrected.tex

    export PATH=/data/rtxw01/nbak/robot_intel/kztrgg/texlive2025/bin/x86_64-linux:$PATH
    cd paper2 && pdflatex -interaction=nonstopmode main.tex && bibtex main \
        && pdflatex -interaction=nonstopmode main.tex && pdflatex -interaction=nonstopmode main.tex

`test_generated_assets.py` will fail if any committed table or macro drifts from what the data
regenerate, so run the tests after regenerating.

## Re-run the measurement (needs GPUs)

Release gate first — it fails closed and must grant before anything is submitted:

    python3 evidence_audit/request_release.py        # writes RELEASES.json + the queue
    bash harness_attr/ops/submit_seeded.sh harness_attr_20260916T034836Z \
         outputs/runs/harness_attr_20260916T034836Z/queues/seeded_paired.queue c20260921 0
    bash harness_attr/ops/submit_floor_seeded.sh harness_attr_20260916T034836Z c20260921 32 0

Seed base `c20260921`, replicate 0 reproduces exactly what is reported (verified: 160/160 identical
on an independent rerun). Use a different base for genuinely new worlds.

Two controls exist and must stay off in reported runs:
`HA_EXPERT_LIVE_PLANNING=1` (reinstates the pre-fix planner) and `HA_EXPERT_VIS_MASK=0` (unmodified
bot). Both tag their own output directories so they can never pool with a reported condition.

## Rules that still bind

- Never hold idle GPUs; prefer self-terminating `bsub`. No GPU is held now.
- Never touch other projects' jobs: `ror_*`, `arsi_*`, `sc_*`, `ledgerrsi_*`, `lc2r*`.
- Allocation is gc172/173/175/176/177/213/214 only. gc219–222 are off-limits.
- `configs/execution_policy.json` stays fail-closed; a test asserts it.
- No hosted or paid APIs, no uploads, no credentials from chat.
- Nothing is pushed; see `BLOCKERS.md` item 1.

## If you change the expert fallback

Read `SECTION6_RESULTS.md` first. `bot.vis_mask[:] = True` is not a neutral strengthening — it is
why the planner fails 87.4% of the time. Changing it changes the floor in both directions and needs
both variants re-measured.
