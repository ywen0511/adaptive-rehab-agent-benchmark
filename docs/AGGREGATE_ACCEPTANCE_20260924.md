# Aggregate acceptance extension (local, offline, English handoff)

Read this before the older `OFFLINE_COMPLETION_20260924.md` and follow the current
root `PROMPT_REAL_EVIDENCE_FINISH_20260924.md`. This supplements the prior local
completion; old reports/receipts are immutable historical snapshots, not current-source
hash assertions. Nothing in this extension authorizes model/GPU calls or publication.

## What now exists

`evidence_audit.aggregate_acceptance` first calls raw fixed-history/closed-loop
reconstruction, then independently checks the historical aggregate estimators.
It never calls `harness_attr.score.analyse` or regenerates source run exports.
Shared simulator, parser, default and finite-prior planner contracts are disclosed;
independent DP scoring does not imply independent physics or clinical validation.

`--scope all` requires and checks:

- original atlas, complete main-run plans/priors/records/journals/step files and
  both restricted row exports;
- fixed-history summary and historical ranking-recovery tables via the fixed validator;
- closed-loop summary, patient-cluster bootstrap bounds, rank stability and flips;
- parser sensitivity/shift, attributable invariance and six default/reference floors;
- historical critical-loss arithmetic and `analysis_summary.json` (NOT its old
  interpretation as observed reachable inversions).

The historical rank statistic is tau-a-like (ties contribute zero); the corrected
paper uses a different tau-b analysis. The new tool explicitly does NOT validate
`selection_and_rank_agreement.csv`, corrected observed-flip bootstrap outputs, paper
assets, atlas authenticity, original selection or population CI coverage. See the
[claim map](../reports/local_acceptance_extension_20260924/CLAIM_EVIDENCE_MAP.md).

Undefined quantities stay NA/null. A small-panel historical scoring bug is fixed:
when too few valid models permit ranking recovery, the summary writes JSON null
rather than throwing on NaN. Defined numerical estimates are unchanged. CSV NA
conventions are retained; nonfinite defined metrics still fail acceptance.

## Commands on the producer/receiving machine

Activate the isolated environment as described in the earlier handoff. Set `REPO`,
`MAIN_RUN`, `ATLAS`, `MAIN_REPORT`, `OUT` to actual verified local paths; `OUT` must
be a NEW private local staging directory outside ALL source inputs. Nothing below
downloads data or supplies authorization to do so. Missing private inputs stop the
affected step; never replace a pinned revision with `main`.

```bash
export PYTHONPATH="$REPO:$REPO/src"
python -m evidence_audit.local_check \
  --out "$OUT/checks" --label aggregate_all --timeout 600 -- \
  python -m evidence_audit.aggregate_acceptance \
  --run-dir "$MAIN_RUN" --atlas-run "$ATLAS" --report-dir "$MAIN_REPORT" \
  --scope all --out-dir "$OUT/aggregate_all"
```

Use existing resource rules (one process/numerical thread, <=600 s/check, <=2 GiB).
Estimate full-panel planning cost first; if it exceeds the bound, report the branch
as blocked rather than split it to hide load. Independent `--scope fixed`, `closed`
or `defaults` can localize an actual failure, but do not claim an omitted scope passed.
`defaults` still requires full closed raw acceptance to bind its panel. No repeated
unchanged attempts; use a new output directory/label for every diagnostic attempt.

Outputs:

- `acceptance.json`: scope, raw acceptance, hashes, compared-table counts, rank
  coverage, explicit exclusions and limitations (or failure status);
- `baseline_trace.restricted.jsonl`: six policy replays, state hashes, actions,
  budgets, outcomes and DP gaps. **Private staging/HF only**, never GitHub/chat;
- supervisor logs/resources: review for paths/data before sharing.

Atlas authenticity still requires the trusted external manifest anchor and original
producer receipts. New self-hashes alone do not establish authenticity. Exact replay
may fail under the root lock; use a separate verified producer-compatible environment,
never weaken state hashes or numerical thresholds.

After fixed acceptance, run the *corrected* analyses into NEW private outputs:

```bash
python -m evidence_audit.local_check --out "$OUT/checks" --label corrected_selection --timeout 600 -- \
  python -m evidence_audit.selection --records "$MAIN_RUN/fixed_records.restricted.csv" \
  --out "$OUT/corrected_selection" --replicates 2000 --seed 20260920
python -m evidence_audit.local_check --out "$OUT/checks" --label corrected_flips --timeout 600 -- \
  python -m evidence_audit.rank_flips --records "$MAIN_RUN/fixed_records.restricted.csv" \
  --out "$OUT/corrected_flips" --replicates 2000 --seed 20260920
```

These are same-generator reproduction, not independent statistical acceptance.
Compare complete keyed CSVs, summary/configuration and undefined counts against
`reports/research_completion/completion_20260921T035501Z/`, preserve differences,
then reconcile corrected macros. Do not substitute the older pre-correction audit
or the new exploratory reversal counts (different scope/tolerance). Neither action
approves new scientific endpoints or significance claims.

## Source-only manuscript index

```bash
python -m evidence_audit.manuscript_inventory --paper "$REPO/paper2" \
  --out "$OUT/manuscript_inventory.json"
```

This indexes literal TeX macros, references, reachable/unused assets and hashes;
it is not a general TeX parser, numerical acceptance, literature verification or
PDF layout check. Use the human-reviewed claim map and the earlier manuscript
revision package for the new working draft. Preserve original `paper2/`.

## Current delivery status

New local evidence is in `reports/local_acceptance_extension_20260924/`; synthetic
and copied-checkout staging is under ignored
`outputs/local_completion_20260924/aggregate_extension/`. Older 482-test receipt
remains a historical source snapshot. Consult the extension report for current tests.
No empirical paper/PDF was regenerated, and no new GPU evidence is warranted yet.

Future authorized destinations remain private GitHub
`ywen0511/adaptive-rehab-agent-benchmark` (code, reviewed summaries) and private HF
`adaptive-rehab-research/adaptive-rehab-runs` (restricted raw evidence/traces), with
frozen inputs at `adaptive-rehab-research/adaptive-rehab-inputs`. No upload, revision
change, commit, push or credential operation is performed or authorized here.
