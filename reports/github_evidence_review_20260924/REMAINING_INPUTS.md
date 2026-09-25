# Remaining inputs and decisions — no HF upload

## Already available: do not request again

The evidence branch contains 121 payload files and intact receipts. The pinned
code branch contains eleven legacy aggregate summary files whose digests match
those receipts. SUMMARY_CHECK.json identifies every path/hash. Existing corrected
rank-result CSVs are also present and their arithmetic was checked. Neither a
receipt nor a summary is a substitute for its original raw inputs.

## Priority 1: small original lineage files

The delivered asset_acceptance.json binds these files, but their complete contents
are not in the minimal bundle:

| Required content | Expected SHA-256 |
| --- | --- |
| Public-panel manifest supplied to the original asset check | `c1343c4333d662c6a50823c24e6eae1bb88e6ee7f81af263409029bf80c6a503` |
| Full asset-generator lineage.json, not the single-figure sidecar | `5ef0a42d92bc0f6c8024fdedf71aa76f145718d82d43aa24107462c39a1c141a` |
| Original generator receipt | `6239222fc4fb6b37d996e9f16ea584cf0905d39aac84f82ef2c0b03cb8b1e060` |

Retrieve the original bytes on the producing computer first. Verify these hashes;
do not reconstruct missing historical files and label them originals. If unavailable,
report that explicitly. This request does not authorize upload by another channel
after a safety refusal. The owner can separately approve a scoped private GitHub
delivery of reviewed small files; no HF use is needed.

## Priority 2: authentic inputs for independent replay

Use the delivered fixed/closed/aggregate acceptance receipts as the exact path/hash
inventory. In particular, full replay needs the original fixed records, provider
journals/exports and scoring records; closed-loop request/action/step trajectories,
plans/configuration, atlas bytes and their independent approved anchor; and the
full public episode panel with condition, task, world/seed, model-run replicate and
endpoint identities. The reduced evidence index is not the full public panel.

The aggregate receipt lists 36,793 input paths. That is an inventory, not a request
to dump them all into Git. First produce a minimal dependency list for each checker
and verify available bytes on the producing computer. Preserve directory structure,
failures and denominators. Do not upload the excluded approximately 2.1 GB study,
split it to evade limits, or include patient-derived inputs without approved scope.
Existing code can run many of these checks on the producing computer without new
model/GPU calls; otherwise arrange an explicitly authorized, scoped transfer.

Recompute corrected rank selection/bootstrap from genuine fixed records; matching
the currently saved corrected CSV arithmetic is not that check. For public figures,
recompute the original estimands on the full panel and retain source lineage.
Different table/figure intervals need not agree if they estimate different things.
Do not silently replace estimands to force agreement.

## Priority 3: source audit and scientific decisions

- Catalog: recover pinned historical source snapshots for 13 empty rows and full
  commits for the seven abbreviated entries; verify parser/default/reporting claims
  against those exact sources. A present-day main branch cannot authenticate a
  historical claim. Keep unknown and not-applicable categories distinct.
- Maintain corrected captions/display calculations in future generator versions;
  preserve original generators and empirical outputs as historical evidence.
- Decide the intended public-study uncertainty target before claiming calibrated
  population-of-runs intervals. Current evidence supports narrower conditional or
  descriptive interpretations. New run-level replication is a new study, not an
  automatic packaging fix; no GPU run is authorized by this review.
- Review full related-work source claims and novelty before submission. Four paper
  metadata spot-checks are not a comprehensive literature/source audit.
- Original untracked runtime code, missing requests/batch composition and historical
  billing may be unrecoverable. New runs cannot retroactively restore them. Retain
  these limitations rather than declaring completion.

## Stop conditions and current recommendation

No invented data, relaxed hash checks, paid APIs, new GPU jobs, credential handling,
HF upload, Git push or public release. Missing input stops its dependent check, not
unrelated documentation work. The next useful step is original-file recovery and
free producer-side/receiving-side replay, not additional model evaluation.

The local candidate fixes demonstrated reporting problems now. It does not close
the missing-evidence, runtime-provenance or uncertainty-calibration gaps. The owner
still decides publication/transfer and any new scientific study.
