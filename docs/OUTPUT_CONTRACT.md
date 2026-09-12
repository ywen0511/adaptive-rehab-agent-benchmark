# Output contract

New night analytic/prior/language/decomposition artifact types and their separate semantic
replay command are defined in `NIGHT_HANDOFF.md`. They are not fictitious old-schema
rollout bundles. All remain local/unpublished, with exact run IDs in the night report.

Read `configs/remotes.json` and `REMOTE_STORAGE.md` for fixed destinations. GitHub
summaries belong in `ywen0511/adaptive-rehab-agent-benchmark` under
`reports/runs/<run_id>/` on `results/<run_id>`. Large artifacts go to the configured HF
output dataset; learned checkpoints go to its separate model repository. All are private.

## Run identity

Use a collision-resistant run ID:

```text
YYYYMMDDTHHMMSSZ_<experiment>_<git-short-sha>_<config-sha8>
```

Every run directory must be immutable after publication. A rerun receives a new ID.
The implemented CPU runner uses `YYYYMMDDTHHMMSSZ_<experiment>_<uuid8>` instead;
Git/config hashes are recorded in the manifest, including when Git is not initialized.

## Local staging layout

```text
outputs/runs/<run_id>/
├── config.resolved.yaml
├── manifest.json
├── input_provenance.json
├── episode_plan.json
├── metrics.json
├── paired_metrics.json
├── episode_metrics.parquet
├── trajectories.parquet
├── language_records.jsonl.gz
├── llm_calls.jsonl.gz
├── summary.csv
├── summary.md
├── stdout.log
├── errors.jsonl
└── checkpoints/
```

`episode_plan.json` contains privileged simulator parameters/schedules for replay and
must never be passed to an ordinary policy. The CPU tier leaves checkpoints and LLM
call records empty. See `CPU_FOUNDATION.md` for implemented versus deferred behavior.

## Manifest requirements

The feasibility rollout tier adds `policy_contexts.json` when inference is used,
`feasibility_analysis.json`, `feasibility_contrasts.csv` and per-step `policy_diagnostics`.
Independent verification reconstructs episode metrics from trajectories, all reported
aggregates/CSV mirrors, deterministic paired summaries, and inference actions during replay.
The analytic-only horizon extension has a distinct declared manifest/layout and validator;
see `FEASIBILITY_HANDOFF.md`. It does not claim nonexistent trajectories/checkpoints.

`manifest.json` must validate against `schemas/run_manifest.schema.json` and include:

- run ID/status/timestamps;
- Git commit and dirty status;
- resolved-config hash;
- input-bundle version/hash;
- data and model artifact revisions;
- Python/dependency/platform/hardware information;
- policy/provider/model versions;
- seeds and episode-plan hash;
- every produced file's size and SHA-256;
- test/validation results;
- upload destinations and immutable remote revisions;
- failure or post-hoc status.

## Metrics requirements

`metrics.json` must validate against `schemas/metrics.schema.json`. Never overwrite
per-seed values with pooled values. Include sample counts and uncertainty method.

## Trajectory requirements

Each row must contain at least:

```text
run_id, episode_id, patient_cluster_id, task_id, seed, policy_id,
representation, information_condition, step, gap_days,
observation_before_action, requested_action, executed_action,
valid_action, fallback_used, outcome, reward,
budget_before, budget_after, terminated, truncated
```

Privileged latent states may be stored in a separate restricted diagnostic table. They
must not be mixed into agent-visible records.

## LLM call requirements

Save prompt-template version, rendered prompt hash, provider/model, request parameters,
raw response, parsed action, repair attempt, token counts, latency, estimated cost, and
error category. Redact secrets. Do not store unrestricted source patient identifiers or
unreviewed clinical text.

## Durable publication gate

A run is `complete` only when:

1. output schemas pass;
2. required local hashes are recorded;
3. large artifacts are uploaded;
4. uploaded files are verified by immutable revision and SHA-256;
5. GitHub summary/manifest files identify those revisions;
6. no required artifact remains local-only.

If upload is unavailable, use status `complete_local_unpublished`, not `complete`.
