# RESUME — closure_20260923T014046Z

Work branch `closure_20260923T014046Z`, based on `ec9a26b` (`zt_0922`). Nothing pushed.

## Read first
`FINAL_REPORT.md` → `ACCEPTANCE_MATRIX.md` → `BLOCKERS.md`. Detail: `DEFECTS_CONFIRMED.md`,
`CLOSED_LOOP_INPUT_RECOVERY.md`, `CLOSED_LOOP_VALIDATION.md`, `PUBLIC_PANEL_INTEGRITY.md`,
`STATISTICAL_SPECIFICATION.md`, `CLAIM_DISPOSITION.md`.

## Paths
    REPO=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark
    ATLAS=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/runs/20260912T221315Z_atlas_build_1f070f
    BALROG=/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src
    PY=/data/rtxw01/nbak/robot_intel/kztrgg/envs/rehab_gpu/bin/python
    BPY=/data/rtxw01/nbak/robot_intel/kztrgg/envs/balrog/bin/python
    export PATH=/data/rtxw01/nbak/robot_intel/kztrgg/texlive2025/bin/x86_64-linux:$PATH

`ssh -o ControlMaster=no -o ControlPath=none gc211`; LSF `. /lsf/nahpc_wrn/conf/profile.lsf`;
short hostnames do not resolve from gc211 — use `dcwipphhgc176`.

## Reproduce
    cd $REPO
    $PY -m pytest evidence_audit/tests/ harness_attr/tests/ -q            # 185 pass, 1 skipped

    PYTHONPATH=$REPO:$REPO/src $PY evidence_audit/verify_atlas.py          # atlas identity
    PYTHONPATH=$REPO:$REPO/src $PY evidence_audit/closed_loop_validator.py \
        --run-dir outputs/runs/followup24_v1_20260915T015604Z --atlas-run $ATLAS \
        --out reports/evidence_closure/<run>/CLOSED_LOOP_STRICT.json
    $PY evidence_audit/endpoints_v2.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out reports/evidence_closure/<run>/ENDPOINTS_strict.json
    ARB_OUT=... $PY evidence_audit/recompute_contrasts.py                  # floor-replicated contrasts
    $PY evidence_audit/paper_assets.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out-macros paper2/macros_paired.tex --out-tables paper2/tables --lineage <run>/ASSET_LINEAGE.json
    $PY evidence_audit/figures_paired.py --root outputs/runs/harness_attr_20260916T034836Z/balrog \
        --out paper2/figures/fig_floor_vs_models.pdf
    cd paper2 && pdflatex -interaction=nonstopmode main.tex && bibtex main \
        && pdflatex -interaction=nonstopmode main.tex && pdflatex -interaction=nonstopmode main.tex

Regenerate assets **before** running the tests: the cross-implementation test pins the two analysis
paths to each other, and a stale macro fails the LaTeX build.

## Harness flags
`HA_EPISODE_SEED_BASE` · `HA_FALLBACK_RNG_VERSION` (v2; v1 = legacy unbound stream) ·
`HA_ENV_SEED_FIX` (1; delivers the seed to `crafter.Env`) · `HA_FLOOR_REPLICATE` (tags floor
replicates into distinct directories) · `HA_EXPERT_VIS_MASK` · `HA_EXPERT_LIVE_PLANNING`.
Every one tags its own result directory so runs under different settings cannot pool.

## Next steps
1. Publication authorization (`BLOCKERS.md` #2) — branch and account.
2. A fresh run under the richer logging to attribute the live-pipeline nondeterminism.
3. Different-machine acceptance, if that claim is wanted.

## Rules still binding
No idle GPU holds; never touch `ror_*`, `arsi_*`, `sc_*`, `lc2r*`; allocation gc172/173/175/176/177/
213/214 only; `configs/execution_policy.json` stays fail-closed; no paid APIs; no credentials from
chat; restricted raw data stays in private staging and out of GitHub.
