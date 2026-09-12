# GitHub and Hugging Face handoff

Current override: read `ZERO_COST_HANDOFF.md`. Use the prepared separate code/input/run
directories, not the optional historical Git-LFS route below. Zero additional cost;
no automatic CI, uploads, credentials or remote execution. The legacy upload helper's
`--execute` option now always stops. Frozen inputs remain local and unchanged.

**Selected route:** private GitHub code plus private Hugging Face inputs (Option B).
Read `REMOTE_STORAGE.md` and `configs/remotes.json` for the actual destinations and
current upload gate. These take precedence over the optional historical routes below.

## Important starting condition

This folder includes the required scientific bundle and two supplements (about 1.01 GB
in decimal bytes before outputs/caches), including
a CSV larger than GitHub's ordinary 100 MB per-file limit. The patient-level files also
require redistribution review. Start with private repositories.

Git LFS was not installed on the preparation computer. The `.gitattributes` rules are
present, but they do nothing until Git LFS is installed and initialized.

## Option A — private GitHub with Git LFS

Use this when the coding agent should receive every input directly from the Git clone.

```bash
git lfs install
git init
git check-attr filter -- reference/adaptive_visit_ssm/data/visit_task_analysis.csv
git add .gitattributes
git add .
git lfs ls-files
git status --short
git commit -m "Prepare adaptive rehab agent benchmark handoff"
git branch -M main
git remote add origin <PRIVATE_GITHUB_REMOTE>
git push -u origin main
```

The `git check-attr` output for the large CSV must say `filter: lfs`. `git lfs ls-files`
must list the large CSV, Parquet, checkpoint, joblib, and DOCX files. If not, stop before
committing. Confirm that the account has enough Git LFS storage/bandwidth.

The remote coding agent must clone with Git LFS enabled and run:

```bash
git lfs pull
python scripts/verify_bundle.py
```

## Option B — private GitHub code plus private Hugging Face inputs

Use this when Git LFS quota is unsuitable. Before removing large files from Git tracking:

1. create a private Hugging Face dataset repository;
2. upload all three manifest-listed bundles under `reference/` without changing paths;
3. save the immutable Hugging Face commit revision;
4. verify every downloaded file against `BUNDLE_MANIFEST.json` on a clean machine;
5. implement and test an authenticated fetch command;
6. only then exclude large local files from Git.

The GitHub repository must retain:

- `BUNDLE_MANIFEST.json`;
- the fetch/verification code;
- repository ID and immutable revision, supplied in a non-secret config;
- all documentation, active code, schemas, and tests;
- no access token.

Do not point only to Hugging Face `main`; it can change.

## Remote experiment outputs

The remote agent may stage files locally while a run is active. After validation it must:

1. upload full run tables/logs to `HF_OUTPUT_DATASET_REPO_ID`;
2. upload learned checkpoints to `HF_OUTPUT_MODEL_REPO_ID`;
3. record immutable commit revisions and hashes;
4. commit only small summaries, metrics, and publication manifests to a GitHub branch;
5. verify remote retrieval before reporting the run complete.

Use `scripts/publish_run.py <run_dir>` first as a dry run. `--execute` performs the upload
to registry-matched, pre-created private repositories; no public-upload option is enabled.
This remains a partial helper, not a complete remote-verification workflow.

## Secrets

Provide `HF_TOKEN` and, if needed, `GITHUB_TOKEN` through the execution platform's secret
manager. Never place them in `.env.example`, YAML files, shell history snippets, logs, or
Git URLs.
