# Offline completion handoff — based on zt_0924

**Extension:** read [AGGREGATE_ACCEPTANCE_20260924.md](AGGREGATE_ACCEPTANCE_20260924.md)
for newly implemented closed aggregate/rank, parser and default-policy acceptance.
The exclusions below describe this fixed-history tool's scope, not missing tools
across the entire current checkout. Previous reports remain historical snapshots.

Current local implementation phase: no GPU, inference, paid API, external upload,
commit or push. Earlier study queues are historical. Owner approval to receive this
handoff permits offline acceptance only, not running the older model-study queues.

Start with `../reports/local_completion_20260924/FINAL_REPORT.md` and
`../reports/local_completion_20260924/ERRATA.md`. The latter corrects report/code
disagreements without overwriting the prior report bundle.

## Installation and environment evidence

Use an isolated environment. The root lock remains the existing CPU/audit lock;
**it is not claimed to reproduce historical producer floats exactly**.

```bash
uv sync --locked --managed-python --all-groups --extra audit --extra hub
uv run --offline --locked --extra audit --extra hub python -m pytest tests followup24/tests harness_attr/tests evidence_audit/tests -q -rs
```

Before a substantive check, create a NEW output directory, set all numerical libraries
to one thread, and use `evidence_audit.local_check` as in the older local audit handoff.
That monitor needs `ps`, samples process-tree RSS <=2 GiB and limits each check to
600 seconds. Missing `git` no longer crashes ordinary numerical artifact creation:
commit is explicitly unknown and dirty status is conservative. Git is still required
for clone/fetch/diff/commit operations, not replaced by fabricated provenance.

Record both the current and actual historical producer environments with their OWN
interpreters. Do not mutate the existing Conda environment:

```bash
python -m evidence_audit.environment_snapshot --out "$OUT/current_environment.json"
"$PRODUCER_PYTHON" -m evidence_audit.environment_snapshot --out "$OUT/producer_environment.json"
```

The snapshot does not inspect environment variables, credentials, GPU devices or
network services. It records installed distribution versions, platform and source/lock
hashes. It is **not** a complete resolver lock, original-run receipt or BLAS fingerprint.
`--compare <inventory.json>` checks environment differences and exits nonzero when
they differ; it does not certify bitwise replay. `--require-git` is only for workflows
actually needing Git. Output collisions fail rather than overwrite prior snapshots.

Keep `canonical_hash` exact. Do not round states or change tolerances to pass. First
recover the producing environment's original manifest/container if available. Otherwise
document the reconstruction and limitations, create a SEPARATE environment definition,
and prove replay there before calling it accepted. Python/NumPy version guesses alone
are insufficient. No new global lock or approved scientific tolerance is invented here.

## Fixed-history acceptance (new)

Required explicit inputs:

- main run `harness_attr_20260916T034836Z`: release, fixed-history plan, records,
  permitted priors, EVERY planned model's `fixed_*.sqlite`, full fixed-record CSV;
- original atlas `20260912T221315Z_atlas_build_1f070f`, independently authenticated
  against the previously trusted manifest digest before semantic validation;
- original `fixed_history_summary.csv` and `ranking_recovery.csv` for aggregate checks.

```bash
python -m evidence_audit.fixed_history_validator \
  --run-dir "$MAIN_RUN" --atlas-run "$ATLAS" \
  --summary "$MAIN_REPORT/fixed_history_summary.csv" \
  --ranking-recovery "$MAIN_REPORT/ranking_recovery.csv" \
  --out "$OUT/fixed_history_acceptance.json"
```

`OUT` must be outside the source run/atlas directories. Inputs are read-only and
the output must not exist. For execution outside the checkout set
`PYTHONPATH="$REPO:$REPO/src"` explicitly; the top-level audit package is not a
standalone wheel entry point. Activate the chosen isolated interpreter first.

The validator checks:

- complete frozen planned-model/condition/first-attempt scope; no silent available-only subset;
- uniform-history reconstruction with the versioned Stage-C seed and exact state hash;
- metadata, prior exclusion, recomputed tool recommendation, permitted first requests;
- frozen plan hash and journal model/revision/plan binding;
- every response's validity, reasoning handling and known reserved token counts;
- both conditional repair requests when required, no repairs on valid first answers
  or enum failures, and explicit rejection of missing/extra/uncertain dispatches;
- all defaults/protocols on each preserved history, independent DP losses, complete
  fixed-record CSV reconciliation, including failures and structurally undefined means;
- optional complete summary and historical ranking-recovery CSV joins.

If `--summary` or `--ranking-recovery` is omitted, its status is `not_requested`, not
passed. Conditional repairs are reserved in the plan but only dispatched on the
historically implemented conditions. Undispatched inapplicable repairs are not failures;
missing applicable repairs ARE failures. Enum repair-protocol rows retain historical
fallback behavior; the validator never invents a new repair call.

Scope exclusions: original atlas authenticity, fixed selection's original provenance,
closed-loop rankings, parser sensitivity, theoretical inversion claims, and whole-paper
acceptance. Shared simulator/interface/default code is disclosed. Synthetic tests prove
code behavior, not real-study agreement. Cross-environment float differences can still
stop fixed-history acceptance, just as closed-loop replay does.

## Public panel and manuscript generation

The main loader was already strict at the reviewed commit. This revision also routes
expert instrumentation through validated metadata, requires nonnegative integer counts
(missing is not zero), and rejects identity intersections in secondary contrasts.
Missing historical instrumentation stops that asset path; do not fabricate zeros.

Use the exact commands in `LOCAL_AUDIT_HANDOFF_20260923.md` with a frozen-design-derived
`--panel-manifest`, explicit input root and NEW output locations. Do not execute the
old `harness_attr.score` command on immutable runs: it writes CSVs into its input run.
Stage a copy only when a documented additional historical comparison is necessary.

The generator adds explicit uncertainty-method lineage but retains the historical
numeric estimators for reproduction. It does not silently replace historical bootstrap
with conditional intervals. Generated BabyAI descriptive rows use the first run;
Crafter model descriptive means pool observed run rows. The separate figure and
headline contrast interval scopes differ and must be reconciled before submission.
See `../reports/local_completion_20260924/MANUSCRIPT_REVISION.md` for concrete changes.

## Storage and authority

Current new local checks: `reports/local_completion_20260924/` (reviewed summaries)
and ignored `outputs/local_completion_20260924/` (fixtures/copies/test staging).
No new empirical result or checkpoint is claimed. Original reference files, execution
policy, root dependency lock and historical results remain unchanged.

Future authorized destinations remain private GitHub
`ywen0511/adaptive-rehab-agent-benchmark` for code/reviewed reports and private HF
`adaptive-rehab-research/adaptive-rehab-runs` for restricted raw evidence. Inputs use
`adaptive-rehab-research/adaptive-rehab-inputs`. The September-12 pinned snapshots do
not establish delivery of later model runs. Do not change revisions without an approved,
hash-verified transfer; do not publish restricted prompts/rows in GitHub or chat.
No credentials, remote uploads or public fallback are needed for the local work.
