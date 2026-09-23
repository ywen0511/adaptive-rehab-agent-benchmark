# Revised audit PDF quality check

Output: `paper/main.pdf`, 38 pages. This is a new internal audit draft; the historical
`paper2/main.pdf` and all empirical numeric tables remain unmodified.

- Built with installed free pdfLaTeX/BibTeX, using standard appendix support.
- The initial build lacked the optional appendix package; resolved without installing
  global software by using standard LaTeX. The failed build log is preserved.
- Inspection revealed pre-existing oversized table floats and width overflow. The
  build helper makes a scratch copy and lays out five tables using longtable and
  wrapped columns. It asserts retention of original body rows; no values are changed.
- Hyperref now loads after float support, fixing duplicated float destinations.
- Final log contains no overfull boxes, oversized floats, undefined references,
  duplicate destinations or unresolved label-rerun warning.
- Every page was rasterized at 90 dpi and inspected via five contact sheets covering
  pages 1–38. Text, tables, figures, captions and page numbering fit without observed
  clipping or overlap. Historical figures are explicitly labeled historical.
- Rendering does not validate statistics, citations, raw data or submission readiness.
  The first page prominently marks the manuscript as an internal audit draft.

Scratch source, page images and contact sheets are under
`outputs/local_review_20260923/`; build/render logs and resource receipts are retained
under this report. The build helper is the supported audited PDF build route; a
direct build of the original generated tables does not apply the layout fixes.
