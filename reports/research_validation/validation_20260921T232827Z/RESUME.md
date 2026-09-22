# RESUME — validation_20260921T232827Z

Work branch `validation_20260921T232827Z`, based on `3e1bd1a` (`zt_0921`). Nothing pushed.

## Read first

`FINAL_REPORT.md`, then `ACCEPTANCE_MATRIX.md` (every row links to executed evidence), then
`BLOCKERS.md`. Gate detail: `GATE_Z_COST_EVIDENCE.md`, `GATE_R_REPORT.md`, `GATE_D_REPORT.md`,
`GATE_E_REPORT.md`.

## Environments

| Purpose | Interpreter |
| --- | --- |
| analysis, assets, tests | `/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu/bin/python` |
| anything importing BALROG or an environment | `/data/rtxw01/nbak/robot_intel/kztrgg/envs/balrog/bin/python` with `PYTHONPATH=$REPO:$BALROG` |
| LaTeX | `export PATH=/data/rtxw01/nbak/robot_intel/kztrgg/texlive2025/bin/x86_64-linux:$PATH` |

`REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark`,
`BALROG=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src`.
Access `ssh -o ControlMaster=no -o ControlPath=none gc211`; LSF `. /lsf/nahpc_wrn/conf/profile.lsf`;
short hostnames do not resolve from gc211 — use `dcwipphhgc176` etc.

## Reproduce

    PY=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu/bin/python
    BPY=/data/rtxw01/nbak/robot_intel/kztrgg/envs/balrog/bin/python
    RUN=validation_20260921T232827Z

    $PY -m pytest evidence_audit/tests/ harness_attr/tests/ -q        # 136 pass, 1 skipped
    cd $BALROG && PYTHONPATH=$REPO:$BALROG $BPY -m pytest \
        $REPO/evidence_audit/tests/test_fallback_rng.py -q            # 11 pass (real wrapper)

    cd $REPO
    $PY evidence_audit/request_release.py                             # Gate Z: expect 4 DENIED
    $PY evidence_audit/gate_d_divergence.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --model Qwen-Qwen3.5-9B --out reports/research_validation/$RUN/GATE_D_qwen_babyai.json
    cd $BALROG && PYTHONPATH=$REPO:$BALROG $BPY $REPO/evidence_audit/crafter_replay.py \
        --out $REPO/reports/research_validation/$RUN/CRAFTER_REPLAY.json
    cd $BALROG && PYTHONPATH=$REPO:$BALROG $BPY $REPO/evidence_audit/env_replay.py \
        --seeds 2469829893 11 12345 777 20260920 314159 98765 424242 \
        --out $REPO/reports/research_validation/$RUN/BABYAI_REPLAY.json

    cd $REPO
    $PY evidence_audit/paired_analysis.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --rng-version v2 --env-seed-fix --out reports/research_validation/$RUN/PAIRED_RESULTS_v2.json
    $PY evidence_audit/paper_assets.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out-macros paper2/macros_paired.tex --out-tables paper2/tables \
        --lineage reports/research_validation/$RUN/ASSET_LINEAGE.json
    $PY evidence_audit/figures_paired.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out paper2/figures/fig_floor_vs_models.pdf

    export PATH=/data/rtxw01/nbak/robot_intel/kztrgg/texlive2025/bin/x86_64-linux:$PATH
    cd paper2 && pdflatex -interaction=nonstopmode main.tex && bibtex main \
        && pdflatex -interaction=nonstopmode main.tex && pdflatex -interaction=nonstopmode main.tex

Regenerate assets before running the tests: `test_generated_assets.py` fails if a committed table or
macro differs from what the data produce, and an undefined-macro LaTeX error means the prose still
references a withdrawn number.

## Harness flags that change what a run means

| Variable | Default | Meaning |
| --- | --- | --- |
| `HA_EPISODE_SEED_BASE` | unset | per-episode seeding; unset reproduces historical fixed-seed runs |
| `HA_FALLBACK_RNG_VERSION` | `v2` | `v1` is the legacy episode-independent stream, for replaying old artifacts only |
| `HA_ENV_SEED_FIX` | `1` | deliver the configured seed to `crafter.Env`; `0` reproduces the unseeded-Crafter artifacts |
| `HA_EXPERT_VIS_MASK` | `1` | `0` measures the unmodified BabyAI bot |
| `HA_EXPERT_LIVE_PLANNING` | `0` | `1` reinstates the pre-fix planner (withdrawn-claim control only) |

Every one of these tags its own result directory, so runs made under different settings cannot pool.

## Next steps, in order

1. Obtain the no-charge authority (`BLOCKERS.md` #1). Everything blocked follows from it.
2. Gate T: repair-reply and closed-loop replay (`BLOCKERS.md` #2). No external dependency.
3. With GPU released: re-run the model conditions at `HA_FALLBACK_RNG_VERSION=v2 HA_ENV_SEED_FIX=1`,
   and a prospectively specified same-condition replicate with serving order recorded.
4. Add the per-experiment settings table (`BLOCKERS.md` #6).

## Rules still binding

No idle GPU holds; never touch `ror_*`, `arsi_*`, `sc_*`, `ledgerrsi_*`, `lc2r*`; allocation is
gc172/173/175/176/177/213/214 only (gc219–222 off-limits); `configs/execution_policy.json` stays
fail-closed and a test asserts it; no hosted or paid APIs; no credentials from chat; no restricted
raw data leaves private staging.
