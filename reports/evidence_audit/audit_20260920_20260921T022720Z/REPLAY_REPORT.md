# REPLAY_REPORT — independent recomputation and raw replay

Run `audit_20260920_20260921T022720Z`. Commands are listed with their ledger job IDs; all ran under
the phase guards (single thread, 20-minute cap, 2 GiB, no GPU, no live calls).

## 1. Source accounting recomputed without the production scorer

`evidence_audit/source_accounting.py` rebuilds every executed-action contribution from the raw
per-record components (`first_valid`, `model_conditional_regret`, `repair_valid`,
`repair_conditional_regret`, `default_conditional_regret`) and never imports `harness_attr.score`.

| Check | Cells | Result |
| --- | --- | --- |
| Two-source identity, no-repair protocol | 432 | max absolute error **8.67e-19** |
| **Three-source identity, all protocols** | 1,296 | max absolute error **8.67e-19** |
| Stored `executed_source` label vs recomputed masks | 1,296 | agreement **1.000** (minimum over cells) |
| Independent `measured_regret` vs production summary | 1,296 | max absolute difference **0.0** |

The three-source decomposition (`model_first`, `repair`, `terminal_fallback`) is verified here for
the first time; the reviewed manuscript stated only a two-source identity and did not distinguish a
repaired action from a terminal fallback. Per-cell source shares with their own denominators are in
`source_accounting.csv`.

## 2. Raw replay of stored replies

`evidence_audit/replay.py` opens each fixed-history journal read-only, re-parses every stored raw
reply through the harness's own interface, and re-derives first-action validity and failure
taxonomy for comparison against `fixed_records.restricted.csv`. It does not import
`harness_attr.score`. Restricted prompts and replies stay in private staging; only counts and
histograms appear here.

| Quantity | Value |
| --- | --- |
| Journals present / targeted | 9 / 9 |
| First actions replayed | **6,912** |
| Validity agreement (minimum over models) | **1.000** |
| Taxonomy agreement (minimum over models) | **1.000** |
| Mismatches | **0** |

### Replayed first-action taxonomy

| Taxonomy | Count | Share of all first actions |
| --- | --- | --- |
| valid | 5,547 | 80.3% |
| `format:code_fence_wrapped_valid_action` | **660** | 9.5% |
| `conversion:units_instead_of_normalized_dose` | 416 | 6.0% |
| `off_grid:other_value` | 165 | 2.4% |
| `budget:grid_dose_infeasible_now` | 74 | 1.1% |
| `format:invalid_json` | 50 | 0.7% |

**660 of the 1,365 invalid first actions (48.4%) are the harness's own category for a valid action
wrapped in a code fence.** In those cases the model selected a feasible dose and the parser
discarded it; the executed action was the default policy's. This is a property of the parser
component of the harness, not of the model's decision quality, and it is the mechanism behind the
Phi-4 result discussed in the manuscript.

## 3. Coverage and limitations of this replay

- Covers stored **first actions** in the fixed-history journals: 3 conditions x 2 agents x 2 views
  x 64 records x 9 models.
- **Not** covered: repair-turn replies, closed-loop trajectories, and public-environment episodes.
  Repair turns are checked only through the three-source identity above, not re-parsed.
- The parsing layer is reused deliberately: it is the component under audit, so re-deriving
  validity with it establishes that the stored columns faithfully reflect the stored replies. It
  does **not** independently validate the parser's own rules; that is a separate question treated
  in the claim audit as a harness design choice.
- Aggregate CSVs alone could not have established any of the above; the journals were required.
