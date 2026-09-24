# ASSETS_AND_BOUNDARIES — candidate regeneration and the seven boundaries

Run `finalize_zt0925_20260924T010256Z`. Generated with `--tool assets` against the authentic **33-condition** public panel
manifest and the latest manuscript. `paper2/` and the input manuscript are preserved; candidates
were written to a new location and only then integrated into a **new** manuscript version.

## Seven boundaries, unrounded, from the generator's own lineage

No value below was copied from prose or from a Markdown table.

| Macro | Unrounded | Rounds to | Historical `paper2/` |
| --- | ---: | ---: | ---: |
| `\BabyLlamaBenchLo` | 0.3375 | 0.338 | 0.331 |
| `\BabyLlamaExpertHi` | 0.41875 | 0.419 | 0.425 |
| `\BabyLlamaRandomHi` | 0.3875 | 0.388 | 0.394 |
| `\BabyNullExpertUnmodHi` | 0.48125 | 0.481 | 0.487 |
| `\BabyQwenRandomLo` | 0.28125 | 0.281 | 0.275 |
| `\CraftLlamaBenchHi` | 0.17436079545454541 | 0.174 | 0.175 |
| `\CraftQwenRandomHi` | 0.09250710227272727 | 0.093 | 0.092 |

`CraftQwenRandomHi` is the one the previous run flagged as moving *upward*. At full precision it
is 0.0925071…, which is above the 0.0925 rounding boundary, so 0.093 is the correct three-decimal
rendering and the historical 0.092 is not. The estimator was not changed to obtain this; the value
is what the unchanged generator emits.

These are printed-boundary differences. They do **not** alter the bootstrap, do not repair
population-level uncertainty, and do not change any point estimate.

## Generation is stable in both directions

| Comparison | Result |
| --- | --- |
| candidate assets vs the inherited draft's assets, before integration | **identical** (5/5 files) |
| independent regeneration against the integrated `paper_v2` | **identical** (5/5 files) |

So integrating the candidates changed no byte, and a second independent generation reproduces the
integrated state exactly.

Receipt: `candidate_receipt.json`, status `generated_not_manuscript_acceptance`, with the
generator, tool and panel-manifest hashes. Its own stated limitation is carried forward: a
generated candidate is **not** a compiled, revised or accepted manuscript.

## Historical failures kept visible

The two failing historical asset tests against `paper2/` remain failing and are **not** resolved
by editing old artifacts or excluding tests. They are a property of the historical paper, and are
reported separately from the tests on the new manuscript version. See `FINAL_REPORT.md` §5.
