# Current coding-agent handoff: expanded CPU evidence, local only

Read README, AGENTS and every docs file before implementation. Current evidence and owner
choices: `reports/night_20260911/FINAL_REPORT.md`. Protocol and information boundaries:
`NIGHT_PROTOCOL.md`. Keep every frozen reference/manifest and historical output unchanged.

## Installation and input gate

Use a full editable checkout, Python 3.11 and `uv.lock`; a standalone wheel without
configs/schemas/manifests is NOT the distribution format. No GPU backend is installed.

```bash
# If uv is unavailable, bootstrap free tooling only in this project.
python3 -m venv .bootstrap
.bootstrap/bin/python -m pip install uv==0.12.13
.bootstrap/bin/uv python install 3.11
.bootstrap/bin/uv sync --locked --managed-python --all-groups
```

If `uv` is already available, use `uv sync --locked --managed-python --all-groups`.
Replace `uv` below with `.bootstrap/bin/uv` when needed. First installation requires public
packages; offline execution requires them to have been cached. Never modify Conda/system
Python to satisfy this project. Numerical libraries must be single-threaded:

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1
uv run --offline --locked python -m pytest -q
uv run --offline --locked ruff check src tests scripts
uv run --offline --locked ruff format --check src tests scripts
uv run --offline --locked rehab-verify
```

Code-only tests intentionally skip restricted-source/evidence tests if payloads are absent;
passing those tests does not mean inputs are hydrated. `rehab-verify` must pass all three
bundles for an input-complete handoff. The original v5 payload is 624 files; supplements
contain the actual Stage-34 covariate/per-seed tables and latest manuscript copies.

The private destinations in `configs/remotes.json` are:

| Content | Future destination |
| --- | --- |
| Code, reviewed aggregate reports, configs, tests, trusted manifests | GitHub `ywen0511/adaptive-rehab-agent-benchmark` |
| All three input bundles, including inherited source checkpoints | HF dataset `ywen0511/adaptive-rehab-inputs` |
| Full trajectories, plans, language materials, diagnostics and run manifests | HF dataset `ywen0511/adaptive-rehab-runs`, `runs/<run_id>/` |
| Newly trained model checkpoints, if later authorized | HF model `ywen0511/adaptive-rehab-models` |

Input revision is still null; no project payload has been uploaded this goal. On a machine
without payloads, STOP atlas work and report missing pinned revision/private access. Do
not use `main`, substitute a dataset or regenerate manifests. `scripts/fetch_inputs.py`
rejects null/mutable revision before credential lookup. Do not call it to obtain access
under the current no-credentials authorization. After separately approved upload, a full
40-character HF commit, private access and trusted-hash verification are mandatory.

## Actual executable tiers

```bash
# Existing tiny engineering commands (new output IDs each time).
uv run --offline --locked rehab-eval --config configs/experiments/cpu_smoke.json
uv run --offline --locked rehab-eval --config configs/experiments/cpu_atlas_diagnostic.json
uv run --offline --locked rehab-replay --run-dir outputs/runs/<rollout_run_id>

# Current matrices; only rerun for a stated reproduction or new approved analysis purpose.
# The supervisor sets all numerical thread limits and enforces the shared night ledger.
uv run --offline --locked python scripts/night_cpu.py atlas
uv run --offline --locked python scripts/night_cpu.py priors
uv run --offline --locked python scripts/night_cpu.py language
uv run --offline --locked python scripts/night_cpu.py decomposition

# Replay ONE explicit saved night artifact (full semantic reconstruction).
uv run --offline --locked python scripts/night_cpu.py replay --run-dir outputs/runs/<night_run_id>

# Local tests, new artifact replay and original feasibility regression replay.
uv run --offline --locked python scripts/night_cpu.py acceptance
```

`atlas` and `priors` read hash-gated JSON configs, with saved resolved copies. `language`
uses the most recent complete local night-prior source; `decomposition` uses the most
recent night-atlas source, refuses failed/corrupt inputs and records its exact source.
Do not assume "latest" means scientifically interchangeable: final evidence IDs are in
the report. Replay always selects an explicit ID. `summary` creates a NEW derived-evidence
directory and the two explicitly exploratory contrasts; it never changes prior runs.

Ordinary runner now offers `balanced_front` in addition to the original seven policies.
Old configs still specify their original seven and preserve historical results. This
nonadaptive rule computes the uniform dose multiset from initial budget/grid/horizon,
then sorts early-high. It sees no true parameters or future schedule. Not a new reward.

## Local portability check

```bash
# Supply the actual isolated uv executable path, not an account token.
REHAB_UV_EXECUTABLE="$(command -v uv)" uv run --offline --locked python scripts/night_cpu.py portability
```

For project bootstrap use `REHAB_UV_EXECUTABLE="$PWD/.bootstrap/bin/uv"` and the corresponding
bootstrap command. This check copies named active source/config/test/docs/manifests to
`.handoff_checks/portable_<id>/checkout`, makes a fresh venv, and copies the public package
cache to a new local cache before offline installation. It never reuses the original
editable installation, source tree or virtualenv. A `python -I` probe verifies imports
come from the copied checkout. Source payloads are copied only after missing-input tests.

It executes from an unrelated working directory, checks missing inputs/null revision,
runs source verification, reproduces baseline diagnostics and all four night artifacts,
compares scientific output bytes and replays them. Passive RSS guards run in the parent
(256 MiB) and substantive Python children (1,792 MiB), plus the parent process-group
timeout; packaging/import-only probes are small checks, not hard OS-isolated workloads.
One compute child runs at a time. The 600-second/cumulative ledger covers the entire check.

This proves same-machine macOS copied-directory/cached-dependency portability only.
It does NOT prove Linux, independent hardware, fresh internet dependency download or
authenticated GitHub/HF retrieval. A Python interpreter already installed on this machine
is still reused to create the isolated venv. Explicitly preserve this limitation.

## Artifact layouts and validation

Existing rollout schema remains in `OUTPUT_CONTRACT.md`. The new tiers declare distinct
artifact types; do not run the old generic rollout validator on them:

- Atlas: eligible/selected metadata Parquet (restricted source IDs), coverage, grids,
  config, input provenance, privileged plan, raw action schedules and term decomposition,
  cell/task/length/gap/parameter summaries, manifest and hashes.
- Priors: resolved config, privileged episode plan, shared-prior contexts, optional
  separately exported affine family spec in the final packaging version, full JSONL
  observations/raw requests/execution/failure/diagnostics, episode metrics, paired
  contrasts, fixed-history prediction comparisons and manifest. Empty errors file means
  zero failures, not discarded requests. Policy IDs identify their information privileges
  as defined in the protocol. Only the rendered observation is ordinary-agent input.
- Language: materials JSONL containing runner-only originals, transformed fields, matched
  vector/language views and changes; selection provenance and source trajectory hash.
  Never give a policy the outer provenance object or the original values in a loss arm.
- Decomposition: source-manifest hash, exploratory amendment hash, per-case nonadaptive
  and privileged reordered schedules, regrets and summary.

All are local `outputs/runs/<new_id>/`, `complete_local_unpublished`. Reports, resource
ledger, verification/failure logs and evidence summaries are under
`reports/night_20260911/`. Full portability copies and their diagnostic runs remain under
`.handoff_checks/`; they are ignored for Git and must not be treated as a remote release.
No new learned checkpoints or LLM-call logs exist because neither training nor LLM calls
were performed. JSON/JSONL/Parquet and hashes are authoritative; txt/log files are additional
diagnostic evidence, not the sole metric storage format.

After separately authorized publication, upload complete restricted bundles to the named
private HF repositories, lock revisions, verify redownloads and publish reviewed small
GitHub summaries pointing to them. Preserve logs and source manifests. Current helpers
do not finish that remote-verification workflow; do not mark it done. `rehab-publish`
remains disabled. Do not upload `.handoff_checks`, caches or account material.

## What the next agent may and may not infer

The task has measurable but usually small headroom in the examined atlas designs.
Synthetic feedback can help under supported assumptions and fail under noise/misspecification.
Neither observation proves existing RL/LLM agents cannot solve rehabilitation decisions.
Passing template tests demonstrates software parity, not LLM comprehension or clinical
language validity. Keep prediction, simulated optimization and clinical treatment claims
separate. Stop before GPU/paid APIs, new mechanisms/rewards/data uses or publication until
the owner chooses the next study and authorizes those operations.
