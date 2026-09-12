# Coding agent handoff for the CPU feasibility tier

This describes the earlier tier. `NIGHT_HANDOFF.md` adds broader atlas coverage,
non-degenerate multi-candidate misspecification, controlled language perturbation materials
and local copied-directory verification. Items listed as future work below are historical
unless still deferred in that newer handoff. No remote publication has been performed.

Read `README.md`, `AGENTS.md`, `FEASIBILITY_PROTOCOL.md`, `FEASIBILITY_REPORT.md` and the
remaining docs before editing. Preserve original frozen data and all earlier runs.
The present owner authorization is local CPU research preparation only: no GPU, paid
model calls, publication, tokens/credentials or broad model training.

## Environment and first checks

Use an editable checkout containing configs/schemas/docs/manifests, Python 3.11 and
`uv.lock`. Tested locally: macOS arm64, uv 0.12.13, managed Python 3.11.16. Linux is the
intended remote platform but independent Linux execution is not yet verified. Windows
is not supported by the process-RSS guard. Do not modify the user's Conda environment.

If uv is absent but Python 3 is available, install the free bootstrap tool in isolation:

```bash
python3 -m venv .bootstrap
.bootstrap/bin/python -m pip install uv==0.12.13
.bootstrap/bin/uv python install 3.11
.bootstrap/bin/uv sync --locked --managed-python --all-groups
```

Use `.bootstrap/bin/uv` in place of `uv` below. The preparing machine used an isolated
temporary bootstrap; a global `uv` command is not assumed. Installation needs public
package access once; experiments themselves do not need networking.

```bash
uv run --offline --locked python -m pytest -q
uv run --offline --locked ruff check src tests scripts
uv run --offline --locked ruff format --check src tests scripts
uv run --offline --locked rehab-verify
```

Synthetic tests can run without restricted payloads; payload-specific tests skip absent
files. `rehab-verify` and atlas commands require all named inputs. A missing file is NOT
permission to regenerate it. Code-only tests passing does not mean inputs are hydrated.

## Remote inputs are not ready yet

GitHub destination: private `ywen0511/adaptive-rehab-agent-benchmark`. HF destinations:
private dataset `ywen0511/adaptive-rehab-inputs`, private dataset
`ywen0511/adaptive-rehab-runs`, private model `ywen0511/adaptive-rehab-models`.
These names are in `configs/remotes.json`. Earlier setup recorded their creation/private
visibility; this goal made no remote changes or fresh account verification.

The input revision is currently null. On a remote machine with no payloads, STOP atlas
work and report missing revision/access; do not use main, substitute data or public repos.
After separately authorized upload/access setup, install `--extra hub`, supply credentials
through the platform secret manager and use `scripts/fetch_inputs.py`. It requires a full
40-character HF commit, verifies private access and all three trusted manifests/payloads,
then hydrates only absent local files. All three bundles must share the pinned revision:

- `reference/adaptive_visit_ssm/`: original 624-file scientific source;
- `reference/supplemental_stage33_34/`: actual Stage-34 covariates and coherent seed atlas;
- `reference/supplemental_manuscript_20260911/`: latest EN/ZH manuscript provenance.

## Executable tiers and resource boundaries

```bash
# Validate the complete planned matrix and estimate memory before any run writes.
uv run --offline --locked rehab-eval --config configs/experiments/cpu_information_feasibility.json --preflight-only

# Small pilot, then the two substantive exploratory matrices.
uv run --offline --locked rehab-eval --config configs/experiments/cpu_information_pilot.json
uv run --offline --locked rehab-eval --config configs/experiments/cpu_information_feasibility.json
uv run --offline --locked rehab-eval --config configs/experiments/cpu_atlas_headroom.json

# Independent numeric audit and full saved-action/posterior reconstruction.
uv run --offline --locked python scripts/validate_run.py outputs/runs/<rollout_run_id>
uv run --offline --locked rehab-replay --run-dir outputs/runs/<rollout_run_id>

# Separate post-hoc analytic horizon sensitivity; no stochastic rollouts.
uv run --offline --locked python -m rehab_benchmark.analytic_headroom --config configs/experiments/cpu_analytic_horizon.json
uv run --offline --locked python -m rehab_benchmark.analytic_headroom --validate outputs/runs/<analytic_run_id>
```

Original smoke commands retain 12 episodes/3 seeds/16 visits/300 seconds. Feasibility
has separate caps: at most 128 scenarios, 8 seeds, 16 visits, 12 policies, two views,
200,000 combined transitions, 600 seconds, 1.5 GiB estimated/observed process RSS.
The standard matrix actually has 46,080 transitions. These are soft in-process guards,
not OS-level sandbox resource guarantees. There is no API sandbox against hostile code.
The analytic extension is at most 144 cases/64 requested visits/120 seconds with a
100-million-total DP-candidate bound. Prior work budget is recorded; do not reset it
or split a large study into batches to evade the owner's 30-minute experiment allowance.

## Files and interpretation

The foundation layout in `OUTPUT_CONTRACT.md` still applies to rollout runs. New files:

- `policy_contexts.json`: shared finite priors and sensitivity provenance; trusted runner
  file, not a hidden-truth index. Full true params/schedules remain in `episode_plan.json`.
- `feasibility_analysis.json`: condition-specific contrasts, uncertainty unit and prediction
  diagnostics; all predictions update beliefs even when the ACTION policy holds its prior fixed.
- `feasibility_contrasts.csv`: independently verified tabular mirror.
- `policy_diagnostics` trajectory column: posterior probabilities, entropy, prediction and
  method label, reconstructible without an API.

Analytic bundles deliberately have a distinct layout: `config.resolved.json`, manifest,
input provenance, privileged `episode_plan.json`, `analytic_results.json/.csv`, and
`summary.csv/.md`. They have saved action schedules and independent convolution checks,
not fabricated trajectory/LLM/checkpoint files. Use their own `--validate` command.

Every run is a new `outputs/runs/<run_id>/` directory. Do not overwrite artifacts or edit
their manifests after reporting. Current status is `complete_local_unpublished` only.
Generated patient-level tables, prompts and replay plans are restricted and should go to
the configured private HF output dataset after separate authorization; learned models,
if later trained, go to the model repository. Small reviewed reports/manifests go to
GitHub. Plain txt logs are supplemental; JSON/Parquet and hashes are authoritative.

## What remains deliberately unfinished

Final study/cohort approval, learned empirical prior calibration, out-of-support
multi-candidate inference, Bayes-optimal exploration, RL/LLM policies, realistic language,
clinical/causal validity, durable publication and independent-machine validation. The
finite-prior method is a real implementation, not a placeholder for those missing pieces.
Do not reinterpret a deferred item as completed because unit tests pass.
