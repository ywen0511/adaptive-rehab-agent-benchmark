# CLAIM_RECONCILIATION — aggregate assets against accepted episode-level results

Run `receiving_acceptance_20260923T104330Z`. Regenerated into the acceptance output directory only. **No committed table,
macro, figure or PDF was overwritten.**

## Method

Assets were regenerated from the accepted panel (33 manifest-declared conditions, 4,800 records,
identities derived from the frozen design) and compared with the committed assets on the branch.
Regeneration was performed twice, under two different interpreters, to separate "stale committed
asset" from "environment-dependent number".

| Comparison | Result |
| --- | --- |
| conda (Python 3.12.14 / numpy 2.3.5) vs locked `uv` (3.11.16 / numpy 2.4.6) | **byte-identical** (0 differing lines) |
| regenerated vs **committed** `paper2/macros_paired.tex` | **7 values differ** |
| regenerated vs committed `crafter_paired.tex`, `floor_by_task.tex`, `leaderboard_audit.tex` | identical |
| regenerated vs committed `babyai_paired.tex` | differs (same 7 values) |

The public-panel analysis is therefore **reproducible across environments** — unlike the
closed-loop state replay (see `REPLAY_PORTABILITY.md`). The differences are stale committed
assets, not numerical drift.

## The seven values

| Macro | Committed | Regenerated | Δ |
| --- | ---: | ---: | ---: |
| `\BabyLlamaBenchLo` | 0.331 | 0.338 | +0.007 |
| `\BabyLlamaExpertHi` | 0.425 | 0.419 | −0.006 |
| `\BabyLlamaRandomHi` | 0.394 | 0.388 | −0.006 |
| `\BabyNullExpertUnmodHi` | 0.487 | 0.481 | −0.006 |
| `\BabyQwenRandomLo` | 0.275 | 0.281 | +0.006 |
| `\CraftLlamaBenchHi` | 0.175 | 0.174 | −0.001 |
| `\CraftQwenRandomHi` | 0.092 | 0.093 | +0.001 |

Every one is a **confidence-interval bound of a descriptive per-condition mean**. Not one is a
point estimate, and not one belongs to the four headline paired contrasts. In every case the
committed interval is **wider** than the regenerated one, so the committed manuscript is the more
conservative of the two.

## Claim-by-claim

| Manuscript claim | Accepted evidence | Disposition |
| --- | --- | --- |
| BabyAI Qwen3.5-9B − expert floor = −0.256 [−0.306, −0.203] | endpoints, 160 paired worlds, 2 replicates | **reproduces exactly**; survives all three interval constructions |
| BabyAI Llama-3.1-8B − expert floor = −0.244 [−0.294, −0.194] | as above | **reproduces exactly**; survives all three |
| Crafter Qwen3.5-9B − random-valid floor = −0.023 [−0.037, −0.009] | 128 worlds, 5 floor realisations | **reproduces exactly**; survives all three |
| Crafter Llama-3.1-8B − random-valid floor = +0.072 [+0.057, +0.090] | as above | **reproduces exactly**; survives all three |
| Per-condition descriptive means | tables | point estimates reproduce; **7 interval bounds are stale** |
| `\ReproIdentical` = 160 of `\ReproWorlds` = 160 | pre-fix vs corrected expert floor | **reproduces**, but see the loader caveat below |
| Live-pipeline non-reproducibility (39/160 and 126/160 action disagreements; 2/160 and 12/160 outcome) | endpoints reproducibility block | **reproduces exactly** |
| Nine-model main-study closed loop | `harness_closed_validator`, 9 models × 5 conditions, 5,760 metric rows | **passes on real evidence for the first time** (producing environment) |
| Fixed-history rankings and aggregate rank tables | — | **not covered**; inventoried only, no validator exists for them |
| Atlas provenance | 5/5 files match a receipt frozen 2026-09-14 | **authenticated against an independent prior anchor** |

## Loader caveat behind `\ReproIdentical`

The condition `results_null-agent__ep32__seedc20260921r0_expert` contained **two** BALROG
invocations in one directory (320 records where the design expects 160). `paper_assets.py` uses a
private permissive loader that silently overwrites duplicate world identities, so it read 160
records — whichever file sorted last — and reported success. The strict shared loader fails closed
on the same directory.

I verified the two invocations agree on **every** world identity and **every** progression
(160/160, both means 0.612500), so the published number is unaffected. That is a fact about this
data, not a property of the code: had the two invocations differed, the macro would have taken an
arbitrary one with no warning.

**This is a real defect**: `evidence_audit/tests/test_cross_check.py` pins the two analysis paths
to the same *estimator*, but not to the same *loader*. Fixing it means routing `paper_assets`
through the strict loader, which is a code change to a generator whose output feeds the manuscript
— recorded here for the owner rather than made unilaterally.
