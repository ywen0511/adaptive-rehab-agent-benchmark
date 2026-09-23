# PLAN — receiving_acceptance_20260923T104330Z (offline_acceptance, PROMPT_OFFLINE_ACCEPTANCE_20260923.md)

Frozen before any scientific outcome of this run was inspected. Amendments are appended below
with timestamps; nothing above an amendment line is edited afterwards.

## Position of this run

This is the **receiving/acceptance** role executed on the **producing cluster**. That is unusual
and it matters: the local auditor who wrote `reports/local_review_20260923/` did **not** have the
raw panels and therefore recomputed no empirical contrast. I do have them. So the checks that the
local audit could only specify — real-artifact replay, main-study closed-loop scope, real public
panel acceptance, real uncertainty sensitivity — are executable here, and are the point of this run.

Workspace is an isolated git worktree at `arb_receiving_acceptance` on local branch
`receiving_acceptance_wt`, based on `fix/local_closure_20260923` tip `5bdfa03`.
Required ancestor `cd49b60` verified present. `main`, `zt_0923` and the handoff branch are untouched.

## Authority and boundaries carried into this run

- No commits, pushes, merges, PRs, HF uploads, permission changes. Local staging only.
  The `zt_0923` push authorization does **not** extend here; this prompt withholds publication.
- No GPU, no model generation, no training, no new model evaluation. **Zero monetary cost.**
- Restricted episodes, privileged parameters, raw prompts/replies and identifiers never enter chat
  or a sanitized report. Sanitized summaries and counts only.
- Original runs, atlas, frozen plans and manifests are **read-only**. Copy, never repair in place.
- Bounded checks: 600 s and 2 GiB per check, single process, single numerical thread, via
  `evidence_audit.local_check`. Caps are not bypassed and a failing job is not split to hide load.
- No change to reward, mechanisms, splits, data uses, estimand or scientific claims to make a
  check pass. Estimand changes are the owner's decision and are recorded, not taken.

## Planned checks (frozen)

| # | Check | Accept / record rule, fixed in advance |
| --- | --- | --- |
| P1 | Workspace + provenance: HEAD, ancestor, platform, Python, deps, policy hash | recorded, not pass/fail |
| P2 | Restricted inventory of all required inputs (§2 list) + sanitized completeness summary | every required artifact is present-or-missing by name; missing is reported, never substituted |
| P3 | Atlas authentication against an **independently trusted original** manifest digest | if no previously frozen receipt exists, the atlas is recorded as **integrity-verified but not provenance-authenticated**; I will not label it authenticated on a self-made hash |
| P4 | `uv sync --locked --all-groups --extra audit --extra hub` + the four test suites | pass/fail/skip counts preserved with every skip reason; private-data and BALROG skips are **never** counted as passes |
| P5 | Non-project-directory import/replay via the documented `PYTHONPATH` | must work from outside the clone |
| P6 | `verify_atlas` — self-integrity + original anchor + selection lineage | verdict recorded as returned |
| P7 | `closed_loop_validator` — full two-model Stage-D default scope | `--models` is **not** used to narrow scope; coverage reported by model/episode/step |
| P8 | `harness_closed_validator` — full main-study scope, all planned models, five conditions, agent/view, episodes | coverage reported by every dimension with denominators; absent or failing conditions are reported, not dropped |
| P9 | Expected-world panel manifest derived from the **frozen design + versioned seed function** | derivation and source hashes recorded; a manifest is not trusted because `design_source` is nonempty; deriving expectations from the set of successful files is forbidden |
| P10 | `endpoints_v2`, `recompute_contrasts`, `paper_assets`, `figures_paired` under that manifest | missing scores are never zeros; identity sets are never silently intersected |
| P11 | Uncertainty comparison: historical two-stage vs conditional world-cluster vs crossed-run | all three reported as **absolute contrasts** side by side; point-estimate changes reported separately from interval-construction changes |
| P12 | Claim-by-claim reconciliation of aggregate tables against accepted episode-level results | each manuscript claim marked survives / weakened / undecidable under each justified analysis |

## Prespecified interpretation rules

- A Stage-D pass does **not** validate the nine-model main study; a main-study closed-loop pass does
  **not** validate fixed-history rankings, input authenticity or aggregate tables. These are
  reported as four separate acceptance results, never one blanket PASS.
- Synthetic-fixture success is **software evidence only** and is labelled as such.
- The known-null diagnostic in `STATISTICAL_AUDIT.md` is synthetic; real-study coverage will not
  be inferred from it.
- If a validator has a reproducible software defect: preserve the failing input reference, add a
  minimal synthetic regression, make a scoped local fix, and report the original failure. I will
  not loosen a tolerance or bypass an identity check to obtain a pass.
- Exploratory analyses performed after outcomes are seen will be labelled exploratory and listed
  separately from P1–P12.

## Out of scope, declared now

Any new generation or GPU work; any publication; any estimand change; fixed-history ranking
re-derivation beyond inventory and reconciliation marking; re-running the nine-model panels.
