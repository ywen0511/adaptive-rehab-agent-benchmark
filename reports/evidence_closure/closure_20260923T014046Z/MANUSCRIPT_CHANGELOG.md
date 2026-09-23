# MANUSCRIPT_CHANGELOG

Changes to `paper2/` in run `closure_20260923T014046Z`. Earlier reviewed versions remain in git
history on `zt_0921` and `zt_0922`.

## Added

- **Reproducibility section**: the closed-loop replay result — 4,096 steps, 2,048 state hashes and
  2,048 dose mappings per model, 256 metric rows recomputed to 1e-9, with the oracle checked against
  exhaustive enumeration rather than by calling the scorer twice. Includes the limit that
  enum-constrained decoding meant the fallback never fired, so this panel cannot exercise fallback
  failure paths.
- **Limitations**: the Crafter floor replication (5 realisations), what it showed (per-world floor
  noise is real at sd 0.0135; the floor mean over 128 worlds is stable), and the corrected estimand
  with its two-stage bootstrap. States plainly that the previous procedure centred on a two-run mean
  while resampling a single run.

## Changed

- Crafter contrast macros now come from the corrected estimator with floor replicates:
  `CraftQwenMinusRandomFloor` −0.022 → **−0.023 [−0.037, −0.009]**, `CraftLlamaMinusRandomFloor`
  +0.073 → **+0.072 [+0.057, +0.090]**. `CraftFloorReplicates` = 5 is new.
- BabyAI contrasts regenerated through the same shared estimator; values unchanged
  (−0.256, −0.244), interval bounds move in the third decimal.
- Both production asset paths (`paper_assets.py`, `endpoints_v2.py`) now call one estimator
  (`paired_inference.two_stage`). They had diverged, and the cross-implementation test caught it.

## Unchanged, deliberately

The nine-model historical panels, the compliance sweep and the noise controls were **not** re-run
and are **not** restated under the corrected protocol. They keep their own settings and captions.

## Verification

39 pages, 0 errors, 0 undefined citations, 0 undefined references, 8 overfull boxes. 185 tests pass.
Assets regenerate from validated inputs with machine-readable lineage; a stale macro fails the build.
