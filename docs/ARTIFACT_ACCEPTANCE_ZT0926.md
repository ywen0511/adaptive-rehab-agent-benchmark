# Offline artifact delivery and new-manuscript acceptance

Current local supplement: base `zt_0926` / `4cb3b315fae6db00624cbef773116052ca186499`.
Read the [evidence gap review](../reports/local_artifact_acceptance_zt0926/EVIDENCE_GAPS.md)
and [receiving task](../PROMPT_ARTIFACT_FINISH_ZT0926.md). Older prompts are historical
queues, not authority to restart studies. Current work is local/offline/free only;
no commit, push, HF upload, GPU/model run, credentials, or scientific redesign.

## Three separate gates

1. **Inventory and byte integrity:** required files, declared producer provenance,
   exact hashes, explicit minimal selection. Failed receipts remain failed receipts.
2. **Empirical assets:** independently regenerate five paired-panel assets from the
   strict frozen panel and compare with a separate new manuscript. This does not
   accept other tables, corrected selection/flip statistics, prose or the whole paper.
3. **Whole manuscript and PDF:** claim/evidence reconciliation, build and actual
   rendered-page visual review. Neither gate 1 nor 2 proves this. Three oversized
   floats remain unresolved by visual evidence in the received reports.

## Installation and safe entry

Use the isolated **CPython 3.12.14** replay installation commands in
[REPLAY_HANDOFF_ZT0925.md](REPLAY_HANDOFF_ZT0925.md). Keep the root dependency lock,
general Python support and execution policy unchanged. `uv sync --locked` remains
required; recording installed package versions alone is not lock verification.

The launcher now also supports `paper-check` (older lists of five routes predate this
supplement). Use absolute input paths and a fresh output directory. Set the shell
variables below to existing owner-authorized artifacts, not credentials. No download
or remote write is performed by these commands. If inputs are missing, report the
exact missing roles/access; do not substitute synthetic data.

```sh
.venv-replay312/bin/python scripts/replay_evidence.py --tool paper-check --panel-root "$PANEL_ROOT" --panel-manifest "$PANEL_MANIFEST" --paper "$NEW_PAPER" --out-dir outputs/artifact_acceptance/new_paper_01
```

The launcher enforces the replay profile, unchanged verify-policy gate, one numerical
thread, <=600 seconds and sampled <=2 GiB process-tree RSS per operation. Sampling
is not a kernel memory guarantee. Missing inputs/refusals are retained; do not split
work to bypass a limit. The five files must all be present and exactly regenerated:

- `macros_paired.tex`
- `tables/babyai_paired.tex`
- `tables/crafter_paired.tex`
- `tables/floor_by_task.tex`
- `tables/leaderboard_audit.tex`

Success is **`paired_assets_pass_not_full_manuscript_acceptance`**, not a paper pass.
The receipt contains limited literal-TeX structural checks, exact hashes, lineage and
generator-receipt bindings, and explicit `not_performed` fields for PDF/claim review.
`paper2/` is rejected as this gate's target; keep its historical tests unchanged.
Unlike the older `assets` route, a source/regeneration mismatch is a failing exit.

## Minimal evidence inventory (no transfer)

Create an explicit `manuscript_evidence_selection_v1` JSON in private staging with:

- `generation_source`: `commit` (actual producer's full 40-character commit), `branch`,
  `dirty` (boolean), `basis` (how contemporaneous evidence establishes these).
  A dirty source additionally needs `code_snapshot_sha256` for an independently
  retained complete producing-code snapshot. Include that snapshot separately in
  delivery planning; merely declaring its digest is not authentication.
- `artifacts`: objects each containing `path` relative to `--root`, and `role`.
  Select the actual new manuscript directory as `paper_source` (must contain
  `main.tex`), and its actual PDF explicitly as `paper_pdf`. Required single-file
  JSON roles: `environment`, `input_provenance`, `fixed_acceptance`,
  `closed_acceptance`, `aggregate_acceptance`, `asset_acceptance`.
- Optional roles: `build_log`, `visual_review`, `raw_evidence`, `other_evidence`.

Do not invent missing producer fields. If historical receipts cannot establish them,
preserve the blocked inventory attempt and report the gap. The tool separately records
the current **packaging** Git checkout; that cannot fill historical provenance gaps.
Each single-file JSON role requires a nonempty object, not a particular pass verdict:
this inventory deliberately **does not semantically approve receipt contents**.

Use a fresh file for each command. `EVIDENCE_ROOT` is the existing authorized local
input tree; `SELECTION_JSON` contains the explicit selection; `BUNDLE_MANIFEST` is
the just-created inventory; `TRUSTED_MANIFEST_SHA256` must come from a separately
trusted owner-approved transfer record, not a claim embedded inside the manifest.

```sh
.venv-replay312/bin/python -m evidence_audit.local_check --out outputs/artifact_acceptance/package_checks_01 --label inventory --timeout 600 -- .venv-replay312/bin/python -m evidence_audit.evidence_bundle build --root "$EVIDENCE_ROOT" --selection "$SELECTION_JSON" --out outputs/artifact_acceptance/evidence_manifest_01.json
.venv-replay312/bin/python -m evidence_audit.local_check --out outputs/artifact_acceptance/package_checks_01 --label validate --timeout 600 -- .venv-replay312/bin/python -m evidence_audit.evidence_bundle validate --root "$EVIDENCE_ROOT" --manifest "$BUNDLE_MANIFEST" --expected-manifest-sha256 "$TRUSTED_MANIFEST_SHA256" --out outputs/artifact_acceptance/evidence_validation_01.json
```

Inventory/validation output must be **outside `EVIDENCE_ROOT`**. For a broad checkout
root, choose another authorized private staging location instead of the example
output path. The build command inventories only; it never copies or uploads data.
Ceilings are 20,000 files and 2 GiB listed bytes; do not split to evade them. An
oversized raw study needs a separately scoped delivery design, not implicit approval.

Archives/executables/symlinks/path traversal, explicit virtualenv/cache selections,
credential-shaped content, missing roles, unknown producer version and duplicate
selections fail. Nested environments/caches are excluded with recorded reasons.
Only explicit manifest-listed files are eligible for any later approved transfer;
never recursively upload their parent folder. Token-pattern scans cannot prove a
payload is free of private patient data or all secrets. Manual privacy review remains
required. This minimal bundle is **not necessarily the full raw-study delivery**:
original traces, trusted manifests, Stage D/corrected receipts and reproducibility
inputs must be reconciled separately in the evidence gap map.

## PDF and claim review still needed

On the machine holding the actual paper, preserve the current source/PDF and make a
new version for fixes. Check every numerical/prose claim against its evidence, compile,
render **every page**, and review the rendered pages for clipping, overlap, tiny text
and missing material. Fix the three oversized floats by layout only unless a separate
scientific correction is justified. Text extraction alone is not visual review.
Save source/PDF hashes, compiler log, page count, rendering tool/version, per-page
review notes, unresolved findings, and the exact final PDF SHA-256. An attestation
bound to a PDF identifies what was reviewed; it is not an automated guarantee of truth.
No PDF visual review was performed in this local phase because the actual PDF is absent.

## Storage and handoff

Local reports: `reports/local_artifact_acceptance_zt0926/`. Private staging:
`outputs/artifact_acceptance/` (ignored). No output has been uploaded this phase.
After **separate owner authorization**, code and sanitized reports belong in private
GitHub `ywen0511/adaptive-rehab-agent-benchmark`; restricted paper/receipts/raw traces
belong in private HF `adaptive-rehab-research/adaptive-rehab-runs`. Frozen inputs remain
in private HF `adaptive-rehab-research/adaptive-rehab-inputs`, without overwriting old
versions. Record the actual immutable remote commit, file hashes and independently
downloaded verification; do not invent revisions or call local staging remote delivery.

No new model/GPU experiment is required to close these delivery/layout gaps. Historical
cost unknown, model-conditional atlas claims, retained-record Crafter replay and limited
uncertainty remain. Missing evidence blocks only the affected work, not independent
offline checks. Never rewrite an original manifest to make its mismatches disappear.
