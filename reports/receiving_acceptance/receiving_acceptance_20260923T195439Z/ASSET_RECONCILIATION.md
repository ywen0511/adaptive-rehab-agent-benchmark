# ASSET_RECONCILIATION — committed vs regenerated, full precision

Run `receiving_acceptance_20260923T195439Z`. Regenerated into the acceptance draft only; committed assets untouched.

committed macros: 102   regenerated: 102   differing: 7

| macro | committed | regenerated | change | direction |
| --- | ---: | ---: | ---: | --- |
| `\BabyLlamaBenchLo` | 0.331 | 0.338 | +0.007000 | committed lower bound LOWER (committed wider) |
| `\BabyLlamaExpertHi` | 0.425 | 0.419 | -0.006000 | committed upper bound HIGHER (committed wider) |
| `\BabyLlamaRandomHi` | 0.394 | 0.388 | -0.006000 | committed upper bound HIGHER (committed wider) |
| `\BabyNullExpertUnmodHi` | 0.487 | 0.481 | -0.006000 | committed upper bound HIGHER (committed wider) |
| `\BabyQwenRandomLo` | 0.275 | 0.281 | +0.006000 | committed lower bound LOWER (committed wider) |
| `\CraftLlamaBenchHi` | 0.175 | 0.174 | -0.001000 | committed upper bound HIGHER (committed wider) |
| `\CraftQwenRandomHi` | 0.092 | 0.093 | +0.001000 | committed upper bound LOWER (committed narrower) |

committed-wider: 6   committed-narrower: 1

A universal 'committed intervals are more conservative' statement is therefore FALSE whenever committed-narrower > 0.

Unrounded source values for the differing quantities:
  \BabyLlamaBenchLo: regenerated macro shows 0.338; no unrounded counterpart in lineage/endpoints JSON (macro is a rounded descriptive bound emitted directly by the generator)
  \BabyLlamaExpertHi: regenerated macro shows 0.419; no unrounded counterpart in lineage/endpoints JSON (macro is a rounded descriptive bound emitted directly by the generator)
  \BabyLlamaRandomHi: regenerated macro shows 0.388; no unrounded counterpart in lineage/endpoints JSON (macro is a rounded descriptive bound emitted directly by the generator)
  \BabyNullExpertUnmodHi: regenerated macro shows 0.481; no unrounded counterpart in lineage/endpoints JSON (macro is a rounded descriptive bound emitted directly by the generator)
  \BabyQwenRandomLo: regenerated macro shows 0.281; no unrounded counterpart in lineage/endpoints JSON (macro is a rounded descriptive bound emitted directly by the generator)
  \CraftLlamaBenchHi: regenerated macro shows 0.174; no unrounded counterpart in lineage/endpoints JSON (macro is a rounded descriptive bound emitted directly by the generator)
  \CraftQwenRandomHi: regenerated macro shows 0.093; no unrounded counterpart in lineage/endpoints JSON (macro is a rounded descriptive bound emitted directly by the generator)
