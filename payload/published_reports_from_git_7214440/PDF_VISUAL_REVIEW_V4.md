# PDF_VISUAL_REVIEW_V4 — every page examined

Run `receipt_zt0927_20260924T105830Z`. Manuscript `paper_v4`; `paper_v3` and `paper2/` both preserved unchanged.

| Item | Value |
| --- | --- |
| Build | pdfTeX 3.141592653-2.6-1.40.28, TeX Live 2025 |
| Renderer | PyMuPDF 1.28.2 at 110 dpi; Pillow 12.3.0 for contact sheets |
| Pages | **40** (39 in `paper_v3`; the wider figure reflowed one page) |
| Build result | **0 errors, 0 overfull boxes, 0 undefined references, 0 `Float too large`** |
| `main.tex` sha256 | `708bb47356e2537f7ccc05f0141265114a8b3c5419e6b263917d82fee1e0103c` |
| **`main.pdf` sha256** | **`180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038`** |
| Receipts | `PDF_RENDER_REVIEW_V4.json`, `paper_v4_build.log`, `render_v4/` (40 PNGs + 7 contact sheets) |

## The figure finding from the previous run is resolved

`zt_0927` left Figure 1 unresolved: nine converging series with direct labels drawn on top of one
another at the right edge, an illegible block of roughly 4.7 pt text.

The authentic replacement was produced by the pinned `figure-layout` route, **not** by rerunning
the old all-figures generator, and **not** from the synthetic preview.

| Check | Result |
| --- | --- |
| `closed_loop_summary.csv` hash vs accepted aggregate receipt | **match** — `6a55227d3a5a96294452f11b650ae4a021a80fa68e7e6bd022aed76caa0eedb0`, 180 rows |
| Generator receipt `synthetic` flag | **false** |
| Receipt `input_sha256` | same digest as above |
| **Plotted coordinates compared with the historical CSV** | **36 of 36 match** at 1e-9, 0 mismatches, 9 models × 4 defaults |
| Figure digest in `paper_v4` | `7995d6d787cf574fa91bb85d49d6adf1c26bd4d9a47881bea65d14280e9d8d2c`, equal to the candidate receipt's recorded output |

Only the inclusion width changed, 0.70 → 0.92 `\linewidth`, to give the external nine-entry legend
room. **The caption is unchanged and no numerical content was altered.** The route is outside the
five paired assets and that distinction stays explicit.

## Every page examined, not a subset

All 40 pages were rasterised and measured, then examined visually as seven six-page contact sheets.

| Check across all 40 pages | Result |
| --- | --- |
| Margin overflow beyond 36 pt | **none** |
| Empty pages | **none** |
| Unrendered macros or placeholders | **none** |
| Unresolved `??` references | **none** |
| Inconsistent page size | **none** |
| Sub-6 pt text | page 21 only |

Per-page notes:

- **1–6** title, abstract, introduction, related work, mixture setup. Title page carries the
  internal-audit banner. Clean.
- **7–12** attribution, identification, propositions, experimental setup, first result tables.
  Dense but within margins.
- **13–18** fixed-history tables and **Figure 1, now with an external legend and fully legible**.
  Table 10 on page 18 is dense and readable.
- **19–24** fallback-order tables, public-benchmark section, Figure 2 and Figure 3, both clean.
- **25–30** BALROG tables, protocol, limitations. Page 25's table is the resized
  `balrog_models`; legible at the reduced size.
- **31–36** reproducibility section including the atlas, pinned-interpreter and Crafter-replay
  paragraphs; references begin.
- **37–40** references and appendices A and B. Clean.

Page 21 carries the smallest text, 5.7–6.4 pt, in Figure 2's axis labelling — small but legible in
context, and unchanged from previous versions.

## Remaining findings

**None outstanding from the previous review.** The Figure 1 collision is fixed; the three oversized
floats stay resolved; no new layout defect appeared.

This establishes that the compiled document builds cleanly, that every page renders without
clipping, overlap or loss, and that the one figure changed carries the authentic historical
coordinates. It does **not** establish that every sentence or number in the paper is correct, and
the document remains an internal draft rather than a submission-ready paper.
