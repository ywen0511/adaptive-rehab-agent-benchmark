# Data and artifact contract

## Included frozen bundle

The original v5 bundle is unchanged. `reference/supplemental_stage33_34/MANIFEST.json`
separately authenticates the missing actual Stage-34 patient-wide observation table and
Stage-33 seed-specific parameter table. Both are copied, not moved, from the adaptive
project. They are required by the CPU atlas adapter. See `SCIENTIFIC_AUDIT.md`.
The latest EN/ZH manuscripts are independently frozen in
`reference/supplemental_manuscript_20260911/MANIFEST.json`; manuscript wording cannot
override the frozen model specification or historical test-access provenance.

`reference/adaptive_visit_ssm/` contains copied, read-only materials:

- canonical patient-visit-task table;
- episode, cohort, split, and normalization manifests;
- Stage 8 analysis tables;
- complete copied adaptive source and tests for provenance;
- Stage 33 model specification, parameter atlases, registries, and selected checkpoints;
- Stage 34 neural checkpoint/summary evidence;
- Stage 35–38 reports, manifests, and results;
- current focused English and Chinese manuscripts;
- preprocessing dictionary and builder.

The 1.29 GB pre-aggregation source file is not required to implement or evaluate the new
benchmark. Its hash and provenance are retained in `manifests/RUN_MANIFEST.json`.

## Sensitivity and publication status

The tables contain persistent pseudonymous patient IDs and detailed timestamps. A UUID or
hash-like identifier is not automatically anonymous. Treat all patient-level copied data
as restricted until the data owner explicitly approves redistribution.

Before public release, choose one:

1. private GitHub repository with Git LFS;
2. public code plus private Hugging Face dataset;
3. public code plus a newly created deidentified/aggregated benchmark dataset;
4. public synthetic-only release.

Do not infer publication permission from the fact that files are present in this folder.

## Git versus Hugging Face

Use GitHub for source, configs, schemas, tests, summaries, and manifests. Use Hugging Face
for versioned large data, trajectories, predictions, and checkpoints. Git LFS patterns are
provided so the current local bundle can also be placed in a private repository.

Every remote reference must include:

- repository ID;
- artifact type (`dataset` or `model`);
- immutable commit revision, never only `main`;
- relative filename;
- byte size;
- SHA-256;
- access classification;
- license/usage note.

## Source verification

`reference/adaptive_visit_ssm/BUNDLE_MANIFEST.json` is generated from the copied files.
Run:

```bash
python scripts/verify_bundle.py
```

Do not rewrite the manifest merely because verification fails. First identify whether the
copy is incomplete, corrupted, or intentionally replaced. Intentional replacement requires
a new bundle version and provenance record.

## Hugging Face layout

The input dataset must preserve exact copied paths, not reorganize the frozen bundle:

```text
reference/adaptive_visit_ssm/BUNDLE_MANIFEST.json
reference/adaptive_visit_ssm/data/**
reference/adaptive_visit_ssm/results/**
reference/adaptive_visit_ssm/manifests/**
reference/adaptive_visit_ssm/reports/**
reference/adaptive_visit_ssm/<all other manifest-listed paths>
reference/supplemental_stage33_34/MANIFEST.json
reference/supplemental_stage33_34/stage34_observations.parquet
reference/supplemental_stage33_34/patient_task_parameter_by_seed.csv
reference/supplemental_manuscript_20260911/MANIFEST.json
reference/supplemental_manuscript_20260911/Journal_Focused_Equilibrium_Hierarchical_Learning_Manuscript_EN.docx
reference/supplemental_manuscript_20260911/Journal_Focused_Equilibrium_Hierarchical_Learning_Manuscript_ZH.docx
README.md
```

Recommended per-run output dataset path:

```text
runs/<run_id>/manifest.json
runs/<run_id>/episode_metrics.parquet
runs/<run_id>/trajectories.parquet
runs/<run_id>/language_records.jsonl.gz
runs/<run_id>/llm_calls.jsonl.gz
runs/<run_id>/errors.jsonl
```

Recommended model repository path:

```text
runs/<run_id>/checkpoints/<policy>/<seed>/**
runs/<run_id>/model_card.md
runs/<run_id>/training_config.yaml
```

## Credentials

Read tokens only from environment variables. Never print tokens, place them in configs,
commit `.env`, or embed them in URLs. Upload code must require private repositories.
Public visibility is unsupported by the current helper and needs separate authorization.
