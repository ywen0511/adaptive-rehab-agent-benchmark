# Historical replay and candidate assets (zt_0925 supplement)

The later [clean-copy acceptance report](../reports/local_final_checks_zt0925/FINAL_REPORT.md)
records verification of this current setup. `.venv-replay312/` and
`outputs/replay312_*/` are ignored local staging, not upload payloads.

This local extension is based on `f056431ca620731e2c4dd40e1849594c3dacfed7`.
It adds tooling, not new empirical results. Read the original receiving report at
`reports/receiving_acceptance/receiving_acceptance_20260923T195439Z/FINAL_REPORT.md`
alongside the qualifications below. Older prompts are not automatic work queues.

## What the received evidence does and does not establish

The receiver reports successful strict replay of the atlas, two-model Stage D,
nine-model closed loop, fixed history and aggregates under CPython 3.12.14. This
checkout has sanitized reports, not the restricted machine-readable receipts,
raw inputs or new 40-page manuscript. We have not independently reproduced those
empirical passes here. General package support remains Python >=3.10,<3.13;
the historical replay profile is separate and exact. Root `.python-version`
(3.11), `uv.lock`, simulator equations and policy gates remain unchanged.

The original manifest matches 24/26 sanitized report files. The privacy and
resource reports mismatch. Do not rewrite the old manifest. The new supplemental
snapshot inventories current bytes only; it does not repair provenance. Also,
537 passing, 19 skipped and 2 failing real-data tests are not a clean test suite:
of 34 previously skipped tests, 32 passed and 2 failed. The failing historical
asset tests remain unresolved against real data on this computer.

Seven printed CI boundaries differ between regenerated assets and historical
`paper2/`. The new lineage now saves their unrounded numerical values. This
does not change the bootstrap, repair population-level uncertainty, or warrant
hand-copying the three-decimal values in a report. The historical cost record
says `unknown`; no paid service being used is not proof of zero cluster cost.
This local extension used only free dependencies and local CPU, no model calls.

## Separate replay environment

From the repository root, with an existing free `uv` installation:

```sh
uv python install 3.12.14 --install-dir .bootstrap_local/python --no-bin --cache-dir .cache_local/uv
UV_PYTHON_INSTALL_DIR="$PWD/.bootstrap_local/python" UV_PROJECT_ENVIRONMENT="$PWD/.venv-replay312" uv sync --locked --all-groups --extra audit --extra hub --python 3.12.14 --cache-dir .cache_local/uv
.venv-replay312/bin/python scripts/replay_evidence.py --out-dir outputs/replay312_preflight_01
```

If an exact interpreter or locked dependency is unavailable, report this; do not
quietly select another version or edit the lock. Commands install into this
checkout only. The preflight checks interpreter, virtual environment, bound lock
bytes and verify policy; it records installed package versions but does NOT
prove that every installed package equals a platform-specific lock resolution.
Always perform the `uv sync --locked` step. A successful preflight is not replay.
Paths to the Python executable and script may be absolute to run outside the repo.

The launcher has only `preflight`, `fixed`, `closed`, `aggregate`, and `assets`
routes; none starts inference, training, uploads or GPU work. Child routes retain
the existing sampled 2 GiB process-tree RSS and 600-second safety limits and set
numerical libraries to one thread. These are local tool safety limits, not a new
scientific-study time budget. A limit hit is a failure to report, not permission
to split a job or weaken checking. Sampling is not a kernel memory guarantee.

Set the following variables to your **existing authorized local paths**, never
to credentials. Missing private evidence blocks only the affected route:

```sh
.venv-replay312/bin/python scripts/replay_evidence.py --tool fixed --run-dir "$FIXED_RUN" --atlas-run "$ATLAS_RUN" --report-dir "$FIXED_REPORT" --out-dir outputs/replay312_fixed_01
.venv-replay312/bin/python scripts/replay_evidence.py --tool closed --run-dir "$CLOSED_RUN" --atlas-run "$ATLAS_RUN" --out-dir outputs/replay312_closed_01
.venv-replay312/bin/python scripts/replay_evidence.py --tool aggregate --run-dir "$CLOSED_RUN" --atlas-run "$ATLAS_RUN" --report-dir "$AGGREGATE_REPORT" --out-dir outputs/replay312_aggregate_01
.venv-replay312/bin/python scripts/replay_evidence.py --tool assets --panel-root "$PANEL_ROOT" --panel-manifest "$PANEL_MANIFEST" --paper "$PAPER_SOURCE" --out-dir outputs/replay312_assets_01
```

Use a fresh output name for every attempt. The report directory for fixed history
must contain `fixed_history_summary.csv` and `ranking_recovery.csv`; aggregate
inputs follow `docs/AGGREGATE_ACCEPTANCE_20260924.md`. The launcher does not replace
the separate Stage D, corrected-selection, flip or general replay commands in the
previous handoff. Do not treat coverage of one route as acceptance of another.

Outputs include an entry receipt, environment/package inventory, lock/profile/
launcher hashes and supervised logs/resource receipts. Restricted inputs and
trace-level outputs stay private. A failed/missing input remains a failure.

## Candidate assets, not an overwritten paper

`assets` first requires an existing source manuscript and trusted public-panel
manifest. It regenerates TeX into `candidate_assets/`, preserving `paper2/` and
the input manuscript. `lineage.json` includes `unrounded_macro_values`, and the
candidate receipt records the seven boundaries, generated/source hashes and
byte comparisons. Generation uses the existing strict identity/completeness
checks; model calls are unnecessary. Source asset differences are reported, not
silently called resolved. A generated candidate is NOT a compiled/revised paper.

On the producer side, make a new version of the actual current manuscript;
integrate freshly generated assets there, check every changed claim and numerical
entry, regenerate again and compare, then compile and visually inspect every
page. Resolve the reported two overfull boxes. Preserve historical `paper2/`
and its two known failures as historical evidence; do not mark its tests passed
by editing old artifacts or excluding tests. Keep separate historical and new-
candidate validation receipts. Full-precision values from synthetic fixtures
must never enter empirical manuscript assets.

## Checks and delivery

```sh
.venv-replay312/bin/python -m pytest tests followup24/tests harness_attr/tests evidence_audit/tests -q -rs
.venv-replay312/bin/python -m evidence_audit.report_manifest --manifest reports/receiving_acceptance/receiving_acceptance_20260923T195439Z/MANIFEST.sha256 --out-dir reports/report_byte_snapshot_new
```

The second command intentionally returns nonzero for the two original mismatches
while writing `ORIGINAL_AUDIT.json` and a separately labeled `CURRENT_BYTES.sha256`.
Do not hide that exit code. No-input test skips do not certify private results.

Code, English instructions and sanitized local receipts are intended for the
existing private GitHub repository after explicit publication authorization.
Raw inputs, traces, empirical machine-readable receipts and the restricted new
manuscript require the project's existing private HF/privacy policy and owner-
approved transfer; no new HF location or revision is invented here. Until such
transfer and pinned hashes exist, another computer cannot independently accept
the complete study. No remote delivery, Linux test or PDF inspection was performed
by this local extension. See the new receiving prompt for the remaining work.
