# Ordered implementation plan

Current expanded evidence/commands: `NIGHT_PROTOCOL.md` and `NIGHT_HANDOFF.md`. The
remaining phases below are future gates, not instructions to purchase computation,
change clinical mechanisms/rewards, process new data or publish without fresh approval.
Controlled language variations, multi-candidate synthetic priors and local copied-directory
reproduction now exist; validated clinical language and remote/Linux handoff still do not.
## CPU foundation status

The user authorized scientific audit and CPU foundation implementation only. This is not
authorization for every later phase below. Read `SCIENTIFIC_AUDIT.md` and `CPU_FOUNDATION.md`.

- Implemented: scalar M1 generation and separate filter; deterministic/stationary init;
  budgeted environment; exact Track-A parity; simple schedules/heuristic/exact oracle;
  bounded CPU diagnostics; local structured artifacts and replay; frozen source adapters.
- New feasibility tier: finite-prior inference/planning, information ablations, bounded
  CPU matrices, independent metric reconstruction and posterior/action replay.
- Not implemented: learned population inference, Bayes-optimal exploration, RL/LLM agents,
  realistic Track B, approved confirmatory policy test design,
  all predictive-model reproductions, full scientific evaluation, remote publication.
- Audit finding: known-parameter fixed-schedule mean-outcome M1 is open-loop solvable.
  Do not bypass the exact baseline or alter physiology/reward to force desired difficulty.

The original phase numbering is retained as the longer future work queue. Completion of
the CPU foundation does not imply all gates in Phases 0–9 are complete.

The coding agent must complete phases in order. Each phase ends with a gate; do not hide a
failed gate or proceed as though it passed.

## Phase 0 — Integrity and portability

- verify the copied bundle;
- inventory licenses/data permissions;
- remove absolute paths from active code and configs;
- create a locked `uv` environment for Python 3.10/3.11;
- implement `rehab-verify`;
- add Linux CI for synthetic-fixture tests.

Gate: bundle hash checks pass; active-path and import-firewall tests pass.

## Phase 1 — Clean M1 core

- port only the required equations from the copied adaptive source;
- implement NumPy reference transition/filter;
- implement the production backend separately;
- load frozen model/checkpoint metadata through repository-relative paths;
- add deterministic and stationary initialization modes;
- create golden scalar and short-episode tests.

Gate: production and independent NumPy traces agree within documented tolerances.

## Phase 2 — Representation-neutral environment

- implement canonical observable/history and hidden simulator state;
- implement fixed-task, fixed-schedule dose-control environment;
- implement training-only action-grid construction and frozen grid export;
- implement budget/action-mask/fallback behavior;
- pre-generate or counter-key stochastic draws;
- implement oracle access separately.

Gate: environment invariants, deterministic replay, action timing, and firewall tests pass.

## Phase 3 — Paired renderers

- implement vector renderer with masks and normalization metadata;
- implement deterministic Track-A language templates;
- implement inverse parsing tests to establish field-level information parity;
- implement seeded Track-B corruptions without future/latent leakage;
- cache every generated note with generator version.

Gate: Track-A parity suite is exact; Track-B corruption provenance is reproducible.

## Phase 4 — Sanity and predictive baselines

- implement schedule baselines and oracle;
- reproduce copied M1 scalar predictions on fixtures;
- implement/reproduce last-outcome, mixed-AR, HGB, GRU, LSTM, Transformer prediction
  baselines as appropriate;
- keep prediction reports separate from agent-control reports.

Gate: smoke baselines complete and copied reference metrics are matched within declared
tolerance or discrepancies are explained.

## Phase 5 — Decision agents

- implement M1 belief-state MPC;
- implement vector RL baseline;
- implement direct LLM, LLM+M1 tool, pure-ICL, and retrieval agents;
- implement strict JSON parsing, one repair, fallback, caching, and cost logging;
- prevent live LLM calls during replay.

Gate: every agent completes the synthetic smoke suite and produces schema-valid outputs.

## Phase 6 — Freeze selection

- tune only on training/validation;
- freeze prompts, checkpoints, retrieval corpus, action grid, budget, reward, metrics, and
  seed list;
- save a signed/hashable pre-test selection manifest.

Gate: independent leakage audit passes before final test outcomes are evaluated.

## Phase 7 — Primary evaluation

- run all paired representations on the same episode plan;
- run required seeds;
- compute patient-cluster paired uncertainty;
- retain failures as results;
- generate machine-readable and human-readable reports.

Gate: all planned cells complete or are explicitly marked failed with denominators.

## Phase 8 — Sensitivities and extensions

- stationary initialization;
- language Track B;
- reward/action-grid/budget/horizon variations;
- no-direct-effect and population-only ablations;
- only then consider interval choice and multi-task allocation.

Gate: claims remain valid across named sensitivities or are narrowed.

## Phase 9 — Durable publication

- validate output schemas/hashes;
- upload large artifacts/checkpoints to Hugging Face;
- verify remote revisions by redownload/hash;
- commit small summaries and manifests to a GitHub branch;
- create final data/model cards and limitations statement.

Gate: another clean machine can reproduce smoke evaluation and retrieve every cited
artifact using only the repository instructions.
