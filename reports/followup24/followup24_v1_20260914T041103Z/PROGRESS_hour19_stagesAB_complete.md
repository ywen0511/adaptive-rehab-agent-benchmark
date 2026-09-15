# Progress record: Stages A and B complete (hour 19.0, 2026-09-14T23:10Z)

## Gates
- Stage A: passed (full recomputation, 0 discrepancies in primary evidence; explicit scope).
- Stage B: tests 23/23 passed; CPU diagnostic complete; replay passed.
- Stage C/D: not attempted (see CHANGELOG 22:30Z entry). No dispatch will be made before the hour-20 cutoff
  (00:11Z): a tested narrow live-release path cannot be built and validated in the remaining ~1 h.

## Resource totals at this checkpoint
GPU 0 h; model attempts 0; tokens 0; CPU about 0.5 h supervised (CPU_LEDGER.jsonl); peak RSS 874 MiB.

## Discoveries
- v1 KPT own-fit injection and real self-retrieval (2.56% of KPT retrieval queries).
- Feedback gain exactly zero across 240 patients.
- Uploaded study_code is the v2 code; main run has three code segments.
- CPython 3.12 vs 3.11 float-sum difference in `elapsed_days`.

## Next bounded action
Final validation (patient-detail/credential scan of reports, manifest), resource report, process cleanup,
return FINAL_REPORT.md to the operator. No further compute.
