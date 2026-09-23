# ERRATA_RESPONSE — answering the nine points against my previous report

Run `receiving_acceptance_20260923T195439Z`. `reports/local_completion_20260924/ERRATA.md` reviewed the bundle
`receiving_acceptance_20260923T104330Z`. Each point is answered from source below. That bundle is
preserved byte-for-byte and is not edited; this document supersedes the statements it names.

Two points partly **exonerate** my earlier text and I say so plainly rather than only conceding;
the rest were errors and are corrected.

| # | Errata point | Verdict | Resolution |
| --- | --- | --- | --- |
| 1 | F4 loader claim overstated | **partly upheld, partly mine** | see below |
| 2 | coverage table still stale | **upheld — my error** | rebuilt by explicit join |
| 3 | "all more conservative" false | **upheld — my error** | corrected, direction per bound |
| 4 | width comparison lacks a denominator | **upheld — my error** | every comparison now names its denominator |
| 5 | point estimates not identical at 4 dp | **upheld — my error** | unrounded values reported |
| 6 | environment isolated, not NumPy | **upheld — my error** | controlled 2×2; NumPy **excluded**, real cause found |
| 7 | counts are per model | **upheld** | denominators stated per model |
| 8 | successful raw acceptance not in git | **upheld** | now produced here as machine-readable receipts |
| 9 | publication status is phase-specific | **upheld** | recorded |

## 1. The loader claim — exact executed source hashes

The errata asked me to identify the exact executed source before asserting anything about a past
run. Doing so shows we were each describing a different commit:

| Commit | `evidence_audit/paper_assets.py` sha256 | Main path |
| --- | --- | --- |
| `a61309a` (`zt_0923`) | `bf07edf3e7064ce830454df80022592c996977a04e0c2842519abc88cf1e3f67` | private `def load(d: Path)` at line 42; **no `PublicStudy`** |
| `a58aa55` (`zt_0924`) | `45ad0fee920862f0e6413130d08fe7bc45bc1f06f0d27aa14a55325a4da819e3` | imports `PublicStudy`, `load = study.load` — **strict** |
| `cbfa8ab` (current) | `465a37a04854ef5ca4cdd9fc28e1d6d4ea77a1a35d5e186c2fa8fd01d5744b2d` | strict; `expert_stats` reads validated metadata |

So: the permissive loader **was** the executed code for the closure-run asset generation at
`a61309a`, and the errata is **right** that at `a58aa55` the committed main path is already strict.
My finding stated a true fact about the earlier run in a way that read as a claim about the
reviewed commit. Corrected: the defect is historical to `a61309a`; the residual permissive path at
`a58aa55` was `expert_stats`, which the current tip has already removed.

## 2. Coverage table

Upheld, and it was my error twice over: I noticed the pairing bug, said in the report that it was
corrected, and shipped the uncorrected table. `COVERAGE.md` in this run rebuilds it by an explicit
join of `closed_<condition>_<model>.sqlite` to `<condition>_<model>.jsonl`, preserving both
filenames, over all nine planned models: **63/63 journals present, 45/45 step files present, 18
`not_applicable`** (the `fixed` and `dev` stages emit no closed-loop step trajectories), **0 rows
jointly incomplete**. Statuses are four-valued; nothing is filtered to what happens to exist.

## 3–5. Bounds, widths, point estimates

Recomputed from full-precision regenerated outputs, never transcribed from Markdown. See
`ASSET_RECONCILIATION.md` and `UNCERTAINTY_WIDTHS.md`. The claim "the committed intervals are
uniformly wider" is **withdrawn**: `CraftQwenRandomHi` moves 0.092 → 0.093, an old upper bound that
is *lower*, so at least one committed bound is less conservative. Each bound is now listed with its
own direction. "At most 7%" is **withdrawn** as stated: it silently used the historical width as
denominator, and relative to the smallest width of the same contrast the spread is larger. Both
denominators are now reported side by side. Point-estimate equality is asserted only from unrounded
values.

## 6. Environment attribution — my error, and the real cause

This was the substantive one. My report named "numpy 2.3.5 → 2.4.6". A controlled comparison now
**excludes NumPy**: holding the dependency set fixed and varying only the interpreter flips the
result, while holding the interpreter fixed and varying NumPy across three versions (2.3.5, 2.4.6,
2.5.3), two bundled OpenBLAS builds and two SIMD baselines changes nothing. The determinant is the
**CPython minor version**, and the mechanism is CPython 3.12's compensated `sum()` acting on
`float(sum(e.gaps[: self._visit + 1]))` at `src/rehab_benchmark/environment.py:170`. The exact ULP
diagnostic the errata asked for gives **{1: 276}** — every difference exactly one ULP, max and
median 1. Full detail in `REPLAY_ROOT_CAUSE.md`.

The two environments also differ in **190 of 218 distributions**, which is why naming any single
one without a controlled comparison was unjustified.

## 7. Per-model denominators

Upheld. The locked-environment Stage-D figures are **per model**: 2048 expected states and 44
stopped trajectories for *each* of the two models, not pooled. All tables in this run state the
denominator with the count.

## 8. Raw acceptance receipts

Upheld at the time. This run produces machine-readable receipts for successes *and* failures under
both environments — `atlas_312.json`, `stage_d_312.json`, `main_closed_312.json`,
`fixed_history_acceptance.json`, plus supervisor logs and `resources.jsonl`. Restricted inputs stay
hash-referenced in private staging.

## 9. Publication status

Upheld. The sentence "no commit or push" described that execution phase truthfully; the bundle was
subsequently published to `zt_0924` under separate owner authorization. Neither statement denies
the other, and no HF transfer has occurred at any point.
