# CHANGELOG — closure_20260923T014046Z

Base `ec9a26b` (`zt_0922`). Nothing pushed.

## New

| Path | Purpose |
| --- | --- |
| `evidence_audit/closed_loop_validator.py` | strict closed-loop validator; supersedes `gate_t_closed_loop.py` as the acceptance instrument |
| `evidence_audit/verify_atlas.py` | atlas identity verification, incl. split reconstruction from `test_patient`/`test_task` |
| `evidence_audit/paired_inference.py` | shared two-stage estimator; `single_replicate_legacy()` kept only to quantify the difference |
| `evidence_audit/recompute_contrasts.py` | floor-replicated contrasts |
| `evidence_audit/tests/test_closed_loop_validator.py` | 12 CLI tamper tests |
| `evidence_audit/tests/test_panel_integrity.py` | 10 fail-closed loader tests |
| `evidence_audit/tests/test_paired_inference.py` | 9 estimator tests |
| `reports/evidence_closure/<run>/` | this delivery |

## Changed

| Path | Change |
| --- | --- |
| `evidence_audit/endpoints_v2.py` | loader raises `PanelInvalid` instead of dropping records; `require_identity_match`; `paired()` delegates to the shared estimator; `floor_replicates()` |
| `evidence_audit/paper_assets.py` | same estimator; lineage JSON; `sys.path` bootstrap for script execution |
| `evidence_audit/tests/test_cross_check.py` | **pre-existing** (written in the validation run); it caught the estimator divergence this run and was extended, not created here |
| `harness_attr/balrog_patch.py` | env-seed injection, `MissingEpisodeIdentity`, fallback RNG versioning, dispatch instrumentation |
| `harness_attr/ops/balrog_floor_job.sh` | every flag tags its own result directory |
| `paper2/main.tex` | closed-loop replay paragraph; rewritten two-panel caption; non-causal qualification; inflation inference removed |
| `paper2/sec_limitations.tex` | Crafter floor replication paragraph |
| `paper2/sec_method.tex` | remark stating the V*/Q* requirement |
| `paper2/macros_paired.tex` | regenerated; `CraftFloorReplicates = 5` |

## Superseded, not deleted

`gate_t_closed_loop.py` remains in the tree; its PASS is withdrawn as an acceptance in
`STATUS_CURRENT.md`. Prior-run reports are left untouched and superseded by pointer.

## Not changed on purpose

Nine-model historical panels (not re-run, not claimed under the corrected protocol);
`crafter` upstream (`World.nearby()` set-ordering is documented, not patched).

## Numbers that moved

| Quantity | Before | After |
| --- | --- | --- |
| Crafter Qwen3.5-9B contrast | −0.0224 [−0.0369, −0.0082] | −0.0230 [−0.0368, −0.0089] |
| Crafter floor realisations | 1 | 5 |
| Closed-loop metrics | unverified | 256 rows to 1e-9 |
| Tests | 154 | 185 pass, 1 skipped |
| PDF | 38 pages | 39 pages |

## Incidental

Running the test suite appends a row to the committed fixture
`reports/evidence_audit/fixture_demo/RESOURCE_LEDGER.jsonl` — four rows from four runs this phase.
The rows are correct, but a test that mutates a committed file is itself a small defect; logged as
issue 23. Left in place rather than reverted, so the file matches what the suite actually produced.
