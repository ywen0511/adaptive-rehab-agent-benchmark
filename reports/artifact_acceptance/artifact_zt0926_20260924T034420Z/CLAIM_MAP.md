# CLAIM_MAP — manuscript claims against accepted evidence

Run `artifact_zt0926_20260924T034420Z`. Scope discipline: regenerating the five paired assets validates **those five assets
only**. It does not validate other tables, the corrected selection/flip statistics, or prose.

## What the five-asset gate covers

`paper-check` (`evidence_audit.manuscript_acceptance`) independently regenerates from the strict
frozen 33-condition panel and requires exact equality of `macros_paired.tex`,
`tables/babyai_paired.tex`, `tables/crafter_paired.tex`, `tables/floor_by_task.tex` and
`tables/leaderboard_audit.tex`.

| Target | Result |
| --- | --- |
| `paper_v2` | **tool_pass** |
| `paper_v3` (this run's new version) | **tool_pass** |
| `paper2/` (negative control) | **rejected, exit 1** — correctly refused as a gate target |

Success is `paired_assets_pass_not_full_manuscript_acceptance`. It is not a paper pass.

## Carried-forward receipts, with their exact status

The prompt requires not claiming a rerun where there was only a hash check.

| Surface | Status in this run |
| --- | --- |
| Fixed history, nine planned models | **re-run** under the pinned profile — `tool_pass`, 10.8 s |
| Nine-model closed loop | **re-run** — `tool_pass`, 206.4 s |
| Aggregate, `--scope all` | **re-run** — `tool_pass`, 259 s |
| Atlas verification | **re-run** — pass |
| Stage D (two-model) | **not re-run here.** Carried forward from `zt_0925` with its input and environment bindings; its receipt was verified **by hash only** (25/25 restricted artifacts match) |
| Corrected selection / corrected flips | **not re-run here.** Same carry-forward and hash-only status |

## Claims requiring explicit conditionality, and where they now stand

| Claim | Manuscript status in `paper_v3` |
| --- | --- |
| Atlas is fitted on all available data | **stated**: every simulated quantity is conditional on that fitted model; byte authentication says nothing about how the parameters were obtained |
| Crafter replay is retained-record only | **stated**: set-iteration-order dependence means Crafter trajectories are not regenerable by re-running the environment |
| Exact replay requires a pinned interpreter | **stated**: reproduces under CPython 3.12, not 3.11; a property of the verification procedure, not of the results |
| Two-run conditional intervals | **stated**: conditional on observed runs; no method here certifies coverage over a population of runs |
| Historical cluster cost unknown | **stated**: the earlier gate refused to infer free GPU access, and offline no-cost work cannot retroactively prove it |
| Seven printed boundaries | full-precision values retained in lineage; `CraftQwenRandomHi = 0.09250710227272727` renders correctly as 0.093 |

## Explicitly not validated by anything in this run

Other tables and prose beyond the five paired assets; the corrected selection and flip statistics
as statistics; clinical validity; causal dose effects; any claim that agents cannot solve
rehabilitation; live-pipeline reproducibility, whose raw requests and batch composition were never
retained.
