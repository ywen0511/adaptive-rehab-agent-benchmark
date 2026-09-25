# Candidate PDF review

Candidate PDF SHA-256:
`a738bcc37f968f66836be5c473e32888629e56d873008eb11e979fbe88321838`.
41 pages; built with installed TinyTeX/pdflatex, shell escape and automatic package
installation disabled. Original PDF SHA-256 remains
`180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038`.

Poppler rasterized all 41 pages at 110 dpi in
`outputs/github_evidence_review_20260924/render_v5_02/`. The reviewer inspected all
seven contact sheets (pages 1–41) and individual page images 4, 13, 14, 18 and 21
at larger display size, focusing on the survey, fixed-history table, default-swap
figure, long rank table and enlarged rotated public figure. Text extraction and
the last build log were checked separately. There are no missing reachable assets
or duplicate reachable macros in CANDIDATE_INVENTORY.json.

No clipping, missing figures, overlapping cells or unresolved reference markers
were seen in that review. The public figure was enlarged by rotating its page,
without changing its source bytes. Dense historical tables and float-only pages
remain in this internal working draft; journal-specific layout is not certified.
Contact-sheet inspection is not full-size proofreading of every character.

The first automated bounding-box extraction failed: Poppler 26.04.0
`pdftotext -bbox` terminated with a C++ out_of_range error. The failed check log is
retained. Standard `pdftotext -layout` and `pdftoppm` succeeded in a separate run.
Automated bounding-box/point-size certification was NOT performed. The render
receipt records that limitation rather than treating the failed route as a pass.

The PDF skill's separate-candidate, render-and-inspect workflow informed the build.
This is visual and structural review only, not independent raw-data acceptance,
full citation verification, a clinical validation or a submission-ready judgment.
