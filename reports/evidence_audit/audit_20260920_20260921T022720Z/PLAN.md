# PLAN — zero-cost evidence audit and scientific correction

Run ID: `audit_20260920_20260921T022720Z`
Plan: `NEXT_STEP_PLAN_20260920.md` (`completion_v2_20260920`)
Baseline reviewed commit: `936e627225a040ea99b5d1d655642d848149a535`
Branch point: `origin/zt_0917` = `bfb3b3b992c24883616ac24438a965d34b500a23`
Work branch: `audit_20260920_20260921T022720Z`

## Divergence from the reviewed baseline

`origin/zt_0917` advanced by two documentation commits (`0f8ed5e`, `bfb3b3b`) that add
`NEXT_STEP_PLAN_20260920.md`, a routing note in `AGENTS.md`, and a historical banner on
`NEXT_STEP_PLAN.md`. **No code, results or manuscript files changed**, so the scientific
baseline under audit is unchanged. Intervening changes are preserved by branching from
`origin/zt_0917` rather than from `936e627`.

## Frozen analysis choices (recorded before the corresponding analysis)

| Choice | Value | Why |
| --- | --- | --- |
| Bootstrap seed | 20260920 | Fixed by the plan |
| Bootstrap replicates | 2,000 primary | Plan default; reduced only if a timed pilot projects over budget |
| Resampling unit | patient cluster, paired | A patient's visits, models, interfaces and defaults move together |
| Rank statistic | Kendall tau-b | Tie-aware; the previous analysis used a tau that does not handle ties explicitly |
| Tie tolerance | 1e-10 raw loss | Sensitivity reported at 1e-8 and 1e-6 |
| Undefined conditional means | NA with counts | Never 0*NaN; unconditional terms computed by sums |
| Loss | `L(s,a) = V*(s) - Q*(s,a)`, state includes remaining horizon | E1 oracle only |
| Denominators | stated per table | Overlapping pair/condition rows are not independent replications |

## Estimand names used from here on

The previous write-up used "MAS" for a quantity that is a **conditional mean on a
model-selected subset**. This phase renames and separates:

- `v` — probability the first model action is valid.
- `valid_only_regret` — `E[L(model action) | valid]`. Formerly "MAS". Conditional, selection-prone.
- `fallback_on_invalid_regret` — `E[L(default action) | invalid]`.
- `default_all_states_regret` — `E[L(default action)]` over the whole fixed panel.
- `null_agent_episode_return` — return of a complete default-only rollout (different state distribution).
- Unconditional contributions `E[1_valid L_model]`, `E[1_invalid L_default]`, summing to measured per-decision regret.

These are **not interchangeable**. A zero null-agent return does not show that a fallback never
helps a model on that model's own failure states.

## Phase order

A. Claim-to-evidence and mathematical audit (`CLAIM_AUDIT.md`, `METRIC_SPEC.md`).
B. E1 recomputation from saved requests/replies: actual-default rank contrasts, coverage-aware
   uncertainty, source accounting and independent replay.
C. Public-environment integrity: zero-substitution divergence trace, expert/null privilege audit,
   scripted-tape invariants. Section 5 C3 GPU diagnostic only if a specific question survives.
D. Focused regressions, manuscript correction, CPU-only reproduce entry point.

## Standing constraints

Zero monetary cost. No GPU and no live model calls outside a separately released, tested C3 route;
the global `configs/execution_policy.json` lock stays closed. One CPU job at a time, single-threaded,
20 minutes and 2 GiB by default. The old `harness_attr/ops/submit_*.sh` queues are never launched.
Restricted patient-derived material stays in `outputs/evidence_audit/<run_id>/`.
