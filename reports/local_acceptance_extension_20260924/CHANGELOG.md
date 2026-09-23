# Changes and exploratory findings

This supplements the prospective `PLAN.md`; discoveries below were NOT retrospectively
written into that plan. Original empirical evidence, paper assets, lock and policies
remain unchanged. All new documents are English.

## Implementation

- Exposed reconstructed restricted rows from the fixed/closed validators only after
  their complete existing validation succeeds. Their public receipt-only `validate`
  interfaces remain compatible. No raw row is added to the public receipts.
- Added independent historical aggregate/bootstrap/rank/parser/default reconciliation,
  explicit scope/exclusion receipts, input hashes, CLI collision guards and private
  baseline traces. Fixed-file hashing now streams 1-MiB chunks instead of loading
  a potentially large journal into memory.
- Added literal TeX dependency/macro indexing and a reviewed 30-row scientific
  claim-family map. It is a source map, not numerical/PDF/citation acceptance.
- Expanded copied-checkout checks to include the new tests. Updated current routing
  and receiving prompt without changing old report snapshots.

## Exploratory bug found by combined synthetic integration

`harness_attr.score.analyse` writes `analysis_summary.json` with strict JSON. When
fewer than three models have a defined valid-only score, ranking recovery is empty,
but the summary previously attempted to serialize NaN and crashed after writing its
CSV outputs. The fixture deliberately includes an entirely invalid model, so this
failure was observable. The same issue applied to other structurally absent optional
summary maxima/ratios. The narrow fix uses JSON null for those absent quantities;
it does not change defined values, row inclusion, CSV conventions or the scientific
estimand. A regression now checks a full historical synthetic export, null preservation,
independent reconciliation and rejection of a subsequently altered summary count.

The old `rank_inversion.csv` and JSON `pairs_invertible*` fields retain historical
names for reconciliation only. Their arithmetic pass does NOT restore the withdrawn
reachability interpretation; see the prior errata and current claim map.

## Preserved failed checks

- `integration_v1`: synthetic closed journal was missing the historical `batch`
  column (and metadata table). Corrected the fixture, not the source evidence.
- `integration_v2`: uncovered the real undefined-summary serialization bug above.
  Fixed narrowly and retained the failure log/resource record.
- `integration_v3`: corrected combined integration passed all 20 tests.

The earlier completion's failure records remain in their original directory. No
failed check was relabeled as a pass or removed. Full regression/portability results
are recorded separately in the final report.
