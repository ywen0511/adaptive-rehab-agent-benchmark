# GATE T — raw replay of the repair path

## Summary

The fixed-history arm is now **completely replayed** from the durable journals: 6,912 first actions
and **2,730 repair requests** re-parsed, with repair eligibility reconstructed rather than trusted.
Verdict **PASS**, zero disagreements. Closed-loop environment state-transition replay is **not**
included and is recorded as outstanding.

`evidence_audit/gate_t_replay.py`, output `GATE_T_REPLAY.json`.

## What was actually replayed

For each of the nine models, the journal's `metadata.plan_ids` (what was planned) is reconciled
against the `calls` table (what was dispatched and saved), and every saved reply is re-parsed
through the study's own interface layer — `ix.record_from_json`, `committed`, `ix.taxonomy` — with
no use of the scoring module under audit.

| Check | Result |
| --- | --- |
| First actions re-parsed | **6,912** (complete, not a sample) |
| Repairs re-parsed | **2,730** (complete) |
| Planned first-action requests never dispatched | **0** across all nine models |
| Dispatched requests absent from the plan | **0** |
| Dispatched requests with no saved response | **0** |
| First-action validity / taxonomy disagreements with the summary CSV | **0** |
| Repairs dispatched for a record whose first action re-parses as **valid** | **0** |
| Records eligible for repair but never dispatched one | **0** |

## The planned-vs-dispatched gap is explained, not excused

Each journal plans 2,304 requests but dispatches between 898 and 1,792. That gap looked like
missing data and is not: the plan enumerates a first action plus two repair variants for every
record, while a repair is dispatched **only where the first action was invalid**.

The replay checks that rule rather than assuming it. Reconstructing eligibility independently — by
re-parsing each first reply and asking whether it was invalid — reproduces the dispatched repair set
exactly for every model, in both directions. For example Qwen3.5-9B: 75 repairs dispatched per
variant, 75 eligible by replay, none dispatched without eligibility and none missed. Phi-4, which
parses nothing under this interface, dispatched 512 of each — every record.

This is what converts a count into replay. "2,730 repair requests were logged" was consistent with
any number of them being spurious or missing; it is now established that each corresponds to a
first action that independently re-parses as invalid.

## Tamper rejection

`evidence_audit/tests/test_gate_t.py`, 8 tests, run against the **real** journals. The validator
returns a failure and the caller must not generate assets; a nonzero count alone is not treated as
rejection.

- A single flipped `first_valid` in the summary is detected by re-parsing the raw reply.
- A **coordinated** edit — flag and taxonomy column changed together to stay internally consistent —
  is also detected, because the comparison is against the journal, not against other summary
  columns.
- Dispatch reconciliation flags an unplanned request, a missing first action, and a dispatched
  request with no saved response.
- A planned repair that was never needed is **not** counted as a gap, so the check does not fire on
  correct behaviour.

## Coverage, stated precisely

**Complete** for the fixed-history arm: every saved reply in every fixed-history journal was
re-parsed. No sampling, no selection.

**Not done — closed-loop replay.** The closed-loop journals reconcile cleanly (2,048 planned,
2,048 dispatched, 2,048 saved for the condition inspected), so their dispatch is verified. But
replaying the episodes themselves — reconstructing state transitions from verified initial inputs
and the environment/noise RNG, and independently recomputing budgets, rewards, regret and the
aggregate metrics with exact-oracle checks on tiny hand-computable cases — is **not** implemented
here. Counting 2,048 saved closed-loop steps is exactly the kind of statement this gate exists to
reject, so it is not offered as replay. See `BLOCKERS.md`.

---

# GATE T, part 2 — closed-loop replay

`evidence_audit/gate_t_closed_loop.py`, output `GATE_T_CLOSED_LOOP.json`. Verdict **PASS** on the
action and accounting layer; the oracle-dependent metrics are **not replayed**, for a reason that is
itself a finding.

## What was replayed

Each closed-loop step record carries the model's **raw** reply, so the requested dose, the executed
action, its source label and the budget ledger can all be re-derived from the raw text and checked
against what was recorded — without trusting a single summary column.

| Check | Qwen3-8B | Llama-3.1-8B |
| --- | --- | --- |
| Steps replayed | **2,048** | **2,048** |
| Trajectories (32 episodes × 2 agents × 2 views) | 128 | 128 |
| Duplicate step ids | 0 | 0 |
| Trajectories not exactly 16 contiguous steps | 0 | 0 |
| Raw-reply re-parse disagreeing with the recorded taxonomy | **0** | **0** |
| `executed_source` not following validity | **0** | **0** |
| Steps where `budget_after != budget_before − executed_units` | **0** | **0** |
| Steps where the budget fails to carry forward | **0** | **0** |
| Per-episode aggregates recomputed / compared / mismatched | 128 / 128 / **0** | 128 / 128 / **0** |

4,096 steps in total. Every executed action is labelled `model`: under enum-constrained decoding
with the feasible list on every turn, the fallback never fired in the closed loop. That is worth
stating because it means the closed-loop numbers carry no fallback mixture at all — unlike the
fixed-history arm, where 2,730 repairs were dispatched.

A note on the method, because it nearly went wrong: the first run of this check compared **zero**
rows — the join keys did not line up (`episode_metrics` names systems `llm/<agent>/<view>`) — and
reported zero mismatches, which reads exactly like a pass. The check now **fails** when it compares
nothing, so a silent no-op cannot be mistaken for verification again.

## What is NOT replayed, and why

`expected_utility` and `regret` are **not** recomputed. Doing so requires reconstructing
`DoseEnvironment` and the exact oracle from the privileged atlas — `episodes.privileged.json` and
`episode_meta.parquet` — and **neither is retained under `outputs/`**. The atlas run directory
(`followup24_v1_20260914T041103Z`) holds only `audit/`, `cpu_feedback/`, `logs/`,
`manifest.json` and `source_snapshot/`.

So the headline closed-loop quantities — mean regret and expected utility, the numbers the
closed-loop tables actually report — are **not independently verified by this run**, and cannot be
from preserved evidence. A synthetic episode set would run, and would establish nothing whatever
about the real run, so none is used.

This is a missing-raw-evidence blocker, not an unstarted task. Recovering it needs the privileged
atlas from wherever it is retained, or regeneration from the frozen selection with the original
seeds — which is a restricted-data operation outside this run's permissions.
