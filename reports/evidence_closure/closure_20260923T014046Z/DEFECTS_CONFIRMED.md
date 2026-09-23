# DEFECTS CONFIRMED — the reviewed validators did not validate

Run `closure_20260923T014046Z`, against commit `0792558` (the reviewed results commit).
Reproduced by execution, not by reading: `evidence_audit/tests/test_validator_defects.py`.

The previous run reported Gate T as **PASS** and published public-environment endpoints. Both
rested on validators with the holes below. Each was alleged in §5 and §6.1 of the closure prompt
and each is confirmed.

| # | Component | Defect | Observed |
| --- | --- | --- | --- |
| V1 | `gate_t_closed_loop.py` | the whole check passes when there are **no input files** | empty `stage_d/`: verdict `pass`, exit code `0`, `models_checked=0` |
| V2 | `gate_t_closed_loop.py` | a **missing** `executed_source` label passes | `executed_source=None` on all 16 steps: `source_label_disagreements=0`, `problems=[]` |
| V3 | `gate_t_closed_loop.py` | the requested-dose → executed-dose **mapping is never checked** | `executed_units=999` against a request of `normalized_dose=0.4` is not flagged as a dose error; only the incidental budget identity caught it, and a coordinated edit to the budget would have passed entirely |
| V4 | `endpoints_v2.py` | the loader **silently drops** malformed and missing-progression records and **overwrites** duplicate identities | 5 files written → 2 records returned; the duplicate kept `1.0` and discarded `0.0` with no report |

## Why this matters more than the individual bugs

V1 and V4 are the same failure in two places: **absence is read as success.** A validator that finds
nothing to check, or a loader that discards what it cannot parse, produces a clean result that is
indistinguishable from a genuine pass. Every headline the previous run reported passed through V4.

V2 and V3 are narrower but go to the heart of what Gate T claimed: that the executed action and its
source were independently re-derived. They were not. The source label was accepted when absent, and
the executed dose was never reconciled with the requested dose — so the check could not have
detected an executed action that did not follow from the reply.

The previous run's Gate T verdict is therefore **withdrawn** as an acceptance. The underlying
re-parse of 6,912 first actions and 2,730 repairs (`gate_t_replay.py`) is a different component and
is re-examined separately for coverage rather than assumed.
