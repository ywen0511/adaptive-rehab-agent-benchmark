# CLAIM_TO_EVIDENCE — closure_20260923T014046Z

Every quantitative claim **that appears in the current manuscript**, mapped to the artifact that
establishes it and the command that regenerates it. Claims that were withdrawn are not listed here;
they are in `CLAIM_DISPOSITION.md`, which retains them.

Paths are relative to the repository root unless marked *(restricted)*. Restricted artifacts stay
in private staging and are referenced by SHA-256 in `MANIFEST.sha256`; they are not published.

## Public-benchmark claims

| Claim in paper | Number | Evidence artifact | Regenerate with |
| --- | --- | --- | --- |
| Qwen3.5-9B below the BabyAI expert floor | −0.256 [−0.306, −0.203] | `ENDPOINTS_strict.json` → `babyai.paired.Qwen…`; panel *(restricted)* `outputs/runs/harness_attr_20260916T034836Z/balrog` | `endpoints_v2.py --root <panel> --out ENDPOINTS_strict.json` |
| Llama-3.1-8B below the BabyAI expert floor | −0.244 [−0.294, −0.194] | same | same |
| Qwen3.5-9B below the Crafter random-valid floor | −0.023 [−0.037, −0.009] | `CORRECTED_CONTRASTS.json` (5 floor realisations) | `recompute_contrasts.py` |
| Llama-3.1-8B above the Crafter random-valid floor | +0.072 [+0.057, +0.090] | same | same |
| BabyAI expert floor under its shipped default | 0.013 [0.000, 0.031] | `ENDPOINTS_strict.json` → leaderboard rows | `endpoints_v2.py` |
| BabyAI random-valid floor | 0.100 [0.056, 0.144] | same | same |
| BabyAI expert floor with permissions | 0.613 [0.600, 0.631] | same | same |
| Expert floor solves 3 of 5 task families outright | 1.000/1.000/0.062/1.000/0.000 | per-task table, `paper2/tables/` | `paper_assets.py` |
| Crafter floor replicates | 5 realisations; means 0.1065/0.1069/0.1062/0.1112/0.1051; within-world sd 0.0135 | `CORRECTED_CONTRASTS.json`; runs `__fr1`–`__fr4` *(restricted)* | `recompute_contrasts.py` |
| Live pipeline is not reproducible (outcomes) | BabyAI 2/160 and 12/160; Crafter 14/128 and 1/128 | `ENDPOINTS_strict.json` → replication rows | `endpoints_v2.py` |
| Live pipeline is not reproducible (actions) | BabyAI 39/160 and 126/160; Crafter 127/128 and 14/128 | same | same |

Panel identity is enforced, not assumed: `require_identity_match` rejects equal-sized panels whose
episode identity sets differ, and the loader raises `PanelInvalid` rather than dropping a record.
See `PUBLIC_PANEL_INTEGRITY.md`.

## Closed-loop claims

| Claim in paper | Evidence artifact | Regenerate with |
| --- | --- | --- |
| Expected utility, realized utility, exact-oracle regret are correct as reported | `CLOSED_LOOP_STRICT.json`: both models PASS, 4,096 steps, 2,048 state hashes + 2,048 dose mappings each, 256 metric rows to 1e-9 | `closed_loop_validator.py --run-dir outputs/runs/followup24_v1_20260915T015604Z --atlas-run $ATLAS` |
| The oracle is exact | independent DP **and** exhaustive enumeration agree to 1e-12 | same, `oracle_cross_check` block |
| The replay used the authorized privileged atlas | `ATLAS_VERIFY.json`: `verdict: identity_established`, 32/32 worlds, byte-identical *(restricted input)* | `verify_atlas.py` |
| Actions were re-derived, not trusted | validator derives units via the interface contract independently of `apply_reply` | `CLOSED_LOOP_VALIDATION.md` §3 |

## Statistical claims

| Claim in paper | Evidence artifact |
| --- | --- |
| The estimand and its dependence structure | `STATISTICAL_SPECIFICATION.md` |
| Cluster = world, unit = replicate; task-stratified | `paired_inference.two_stage`; `test_paired_inference.py` |
| Floor variance is identified where replicates exist and conditional otherwise | `floor_variance_identified` / `conditional_on_single_floor_realisation` flags in every interval |
| Both analysis paths compute the same estimator | `test_cross_check.py` (10 tests), agreeing at Crafter Qwen −0.0230 [−0.0368, −0.0089] |

## Figures and tables

`ASSET_LINEAGE.json` maps every generated figure and table in `paper2/` to the input panel, the
generating script, and the macro values used. `macros_paired.tex` is generated, never hand-edited;
a stale macro fails the LaTeX build.

## What no artifact here supports

The mechanism behind live-pipeline nondeterminism (`BLOCKERS.md` #1), any clinical or causal dose
claim, and any nine-model result under the corrected protocol. The manuscript asserts none of them.
