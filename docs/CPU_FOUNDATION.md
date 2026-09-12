# CPU foundation: implemented scope and reproducible usage

## Current status

The newer inference/planning tier and substantive CPU matrices are specified in
`FEASIBILITY_PROTOCOL.md` and reported in `FEASIBILITY_REPORT.md`. The foundation
commands below retain their original caps; they are not the entire implemented scope.

This is an implementation foundation, not the completed research benchmark. No RL policy
was trained, no LLM was called, no GPU was used, and no project payload was uploaded.
The scientific audit is in `SCIENTIFIC_AUDIT.md`. In particular, known-parameter additive
M1 with fixed visits has an exact open-loop optimum; failure of current agents has not
been established. The simple language policies decode the deterministic note grammar;
they are NOT LLM baselines or evidence of human-like language understanding.

## Environment

Use Python 3.11 (pinned in `.python-version`) and the committed `uv.lock`. The default
dependencies are CPU NumPy, pandas, PyArrow, PyYAML, and JSON Schema validation. Dev tools
are pytest, coverage and Ruff. There is no torch, transformers, GPU runtime or API client
in the default environment. `hub` is an optional extra for later authorized downloads.

```bash
uv python install 3.11
uv sync --locked --managed-python --all-groups
uv run --offline --locked python -m pytest -q
uv run --offline --locked ruff check src tests scripts
uv run --offline --locked rehab-verify
```

The first setup downloads public packages. `--offline` thereafter prevents dependency
downloads; the CPU implementation itself has no network/LLM clients. Use uv-managed
Python if an old Conda interpreter crashes importing `readline` during pytest startup;
do not modify the user's Conda installation. This was encountered with local Conda
Python 3.11.8 and avoided using isolated managed Python 3.11.16.

These commands assume an editable repository checkout; a stand-alone wheel without
the configs/schemas/reference directories is not the handoff distribution format.

## Executable commands

```bash
# Four synthetic episodes, eight visits, two noise seeds, seven policies, two views.
uv run --offline --locked rehab-eval --config configs/experiments/cpu_smoke.json

# Two real-parameter/schedule diagnostic episodes; NO observed outcome column is loaded.
uv run --offline --locked rehab-eval --config configs/experiments/cpu_atlas_diagnostic.json

# Use the exact run directory printed by either command.
uv run --offline --locked rehab-replay --run-dir outputs/runs/<run_id>
```

The JSON CPU configs are the implemented format. The older primary YAML is a future
study sketch, not an executable experiment definition. The runner rejects full mode,
GPU devices, network/publication requests, unimplemented policies and excessive workloads
before creating outputs. Caps: 12 episodes, 3 seeds, 16 visits, 256 bootstrap draws,
300 seconds and 2 million oracle DP candidate evaluations per episode. Current configs
use only 100 bootstrap draws; their intervals are engineering diagnostics, not inferential
evidence. The runner raises on timeout and records a failed manifest if a run has begun.

## API and implementation map

| Module | Contract |
| --- | --- |
| `model.py` | Frozen powers .3/.5, stable exact OU propagation, true latent generation, separate scalar Gaussian filter; deterministic or stationary initialization via environment. |
| `environment.py` | Immutable episode/observable record, cold-start timing, integer-unit budget, future-minimum reservation, strict/fallback actions, per-episode keyed independent RNG streams. |
| `representations.py` | Float64 vector layout and deterministic language notes, inverse parsing, runner-only canonical hash. |
| `policies.py` | Random feasible, minimum dose, uniform budget, front-loaded, back-loaded, last-outcome heuristic, exact privileged oracle. |
| `data.py` | Immutable bundle integrity checks, positive training-dose grid construction, coherent all-data seed-specific atlas adapter. |
| `evaluation.py` | Bounded paired runner, regret/normalization, patient-cluster paired summaries, zero-network deterministic replay. |
| `artifacts.py` | Required artifact creation, schema and complete file inventory verification, provenance. |

`DoseEnvironment` is a lightweight Gym-like API, not a registered Gymnasium environment.
`reset()` returns an immutable `Record`; `step(action)` returns `(record, y/T, done, info)`.
The runner alone owns the environment and privileged episode. Ordinary policies receive
only `render(record, representation)`, not the environment or `Episode` object. This is
an API information boundary, not process isolation against hostile Python code.

## Actions, timing, views

At visit t, the policy knows the just-elapsed gap, horizon, prior completed history,
grid/quantum and budget. Future gaps and current/future outcomes are hidden. Visit 0 is
an explicit cold start with gap 0 and no fabricated outcome. After the action, generate
the observation, then add the learning impulse to the true pre-observation state.

Actions are JSON objects with `normalized_dose` and optional confidence/rationale, as in
`schemas/action.schema.json`. Off-grid, nonfinite, negative, malformed, excessive or
budget-infeasible actions are not rounded/clipped. In fallback mode the minimum feasible
action is executed and both request and execution saved. No retry/API repair is performed.
Duplicate JSON keys are rejected. Numeric grid matching allows at most two float64 ULPs
for binary representation differences (e.g. `0.15` versus `3 * 0.05`), not dose rounding;
the exact canonical grid value is executed and recorded.
Positive grids reserve minimum dose for all remaining visits. Synthetic fixtures explicitly
allow zero; the atlas grid does not. “Feasible” does not mean clinically safe.

Vector `values` are float64-compatible Python numbers: eight scalars in the order in
`representations.SCALARS`, then dose-grid units, then each fixed history row's visit/gap/
dose/outcome. Feature names, action mask and history-present mask accompany the vector.
True mask means a real history row; absent rows are zero padded on the left. No float32
conversion or normalization loss is introduced. A future trained policy can use
training-only normalization but must document resulting information precision.

Track-A language is a versioned note containing those same fields and round-trip-safe
numbers. Template/hash/split/seed/episode keys are not extra numeric inputs: the runner
logs provenance separately. Realistic text variation, missingness and clinician-note
claims require a separate Track-B implementation.

## Source data adapter and its limits

The immutable v5 input bundle is unchanged. A separate 12.7 MB supplement contains:

- `stage34_observations.parquet`: actual 840,274 rows, 9,703 episodes, 1,207 patients,
  20 tasks; its SHA-256 matches the frozen Stage-34 manifest.
- `patient_task_parameter_by_seed.csv`: coherent per-seed descriptive parameter tuples;
  noise parameters come from the matching `descriptive_all` registry row and fit ID.

The adapter uses source `normalized_dose` and `frozen_split` directly. It NEVER loads
`observed_rate_reps_sec`. Grid candidates are quantiles of TRAINING dose covariates for
the task, snapped to the explicit dose quantum and constrained to positive training
support. Their construction rule and dose-vector hash are saved before rollout. Budget
is rounded median training dose times diagnostic horizon and multiplier, clipped to the
minimum/maximum feasible total; this is an explicit diagnostic design, not a fitted
clinical prescription. No frozen source assignment is regenerated or rewritten.

Episode selection is outcome-blind deterministic ordering and truncated to the configured
small diagnostic count. Raw source IDs and actual timestamps are not emitted to policies
or result summaries. The all-data atlas is NOT a held-out model. Simulated episodes are
cold-start, truncated diagnostic paths, not source predictive-test trajectories.
Do not describe these runs as new-patient generalization or new confirmatory tests.

## Outputs

Every run creates a new collision-resistant `outputs/runs/<run_id>/` directory; never
overwrites earlier runs. Required files:

```text
config.resolved.yaml         exact config + input/grid preparation
manifest.json                status, dependency/code/config/input hashes and file inventory
input_provenance.json         source mode, hashes, grid construction, limitations
episode_plan.json             PRIVILEGED parameters/schedules for replay; not policy input
metrics.json                  per-policy/view/seed metrics; no replacement by pooled mean
paired_metrics.json           within-policy language-minus-vector engineering contrasts
episode_metrics.parquet       per-episode metrics, regret and normalization denominator
trajectories.parquet           raw response, request/execution, view, outcome, budget, flags
language_records.jsonl.gz      generated controlled notes + runner-only provenance
llm_calls.jsonl.gz             empty, because no LLM API was called
summary.csv / summary.md       compact metrics and limitations
stdout.log / errors.jsonl      execution summary and structured policy failures
checkpoints/                  empty, because no training occurred
```

Oracle regret uses the same scenario/noise as the policy. The oracle sees true parameters
and the full schedule, but no future noise. Normalized score is undefined/null when the
oracle-versus-uniform denominator is too small; defined counts are reported. Never
manufacture stable-looking scores by replacing a zero denominator with epsilon.

Successful local runs are `complete_local_unpublished`, NEVER remotely complete.
Replay first validates inventory hashes, then regenerates each view and transition from
the saved plan and raw actions without API access. Errors are not silently dropped.

## Deferred work

No GPU/paid APIs/full training/large evaluation/publication is authorized by this phase.
The original longer work queue remains in `IMPLEMENTATION_PLAN.md`. Finite-prior inference
and planning have now been added in the feasibility tier. Unfinished parts include learned
empirical-prior calibration, RL/LLM policies, real-language stress tests,
approved new selection/test splits, scientific-scale uncertainty and independent clean
machine/remote download validation. `rehab-publish` stays disabled.

The full frozen input download must eventually include ALL THREE source bundles (v5,
Stage-33/34 data supplement, latest manuscript supplement). See
`REMOTE_STORAGE.md`; the HF input revision remains unset until an authorized upload and
independent remote verification. Local diagnostic artifacts are intentionally unpublished.
