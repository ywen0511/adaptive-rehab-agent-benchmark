# CHANGELOG — evidence audit run audit_20260920_20260921T022720Z

All times UTC. Entries are appended; earlier entries are never rewritten.

- `2026-09-21T02:27:20Z` Branched `audit_20260920_20260921T022720Z` from `origin/zt_0917`
  (`bfb3b3b`). Recorded divergence from the reviewed baseline `936e627`: documentation only,
  no code/results/manuscript change.
- `2026-09-21T02:2x:xxZ` Created report and restricted staging directories; added
  `outputs/evidence_audit/` to `.gitignore`.
- `2026-09-21T02:3x:xxZ` Built `INPUT_INVENTORY.json`: 63 restricted journals (903.8 MiB),
  9 restricted record files (21.7 MiB), 9,220 public-environment episode files (68.8 MiB,
  400 hashed as a recorded sample), plus aggregate reports, code, manuscript and policy files.
- `2026-09-21T02:3x:xxZ` Added `evidence_audit.guards` (single-thread env, per-job wall and RSS
  caps, fail-closed policy check, append-only ledger) and `evidence_audit.inventory`.
- `2026-09-21T03:xx:xxZ` Phase A complete: `CLAIM_AUDIT.md`, `METRIC_SPEC.md`. Confirmed I1 by
  reading `score.py:196`; the affine threshold was compared against all-state default means.
- `2026-09-21T03:xx:xxZ` Phase B1: `rank_flips.py`; 284/2,592 contrasts change order, 115 with
  bootstrap support, `list_enum` 0/864 as a negative control.
- `2026-09-21T03:xx:xxZ` Phase B2: `selection.py`; coverage computed (Phi-4 0/64, Llama 3/64);
  cross-interface agreement recomputed with tau-b and paired bootstrap — the claimed improvement is
  not established. I4 withdrawn.
- `2026-09-21T03:xx:xxZ` Phase B3: `source_accounting.py` and `replay.py`; two- and three-source
  identities at 8.67e-19, source labels 1.000, production match 0.0, 6,912 first actions replayed
  with 0 mismatches.
- `2026-09-21T04:xx:xxZ` Phase C: `divergence.py`; first divergence at step 0 in all ten paired
  Crafter episodes. Discovered I10 — public-environment episode files are repeats of 5 (BabyAI) or
  8 (Crafter) distinct configurations under one seed. Confirmed I8, the expert fallback's
  visibility-map privilege. C3 recorded not needed.
- `2026-09-21T04:xx:xxZ` Phase D: 15 audit regressions added (three failed first as test defects and
  were fixed, not weakened); full suite 75 passed, 1 skipped. Manuscript corrected: withdrawn
  claims removed, corrected tables and macros installed, telescoping appendix restated in
  expectation, expert fallback relabelled privileged throughout.
- `2026-09-21T04:xx:xxZ` `FINAL_REPORT.md`, `MANIFEST.sha256`; delivery status `complete`,
  remote publication pending separate authorisation.
