# CLOSED_LOOP_VALIDATION — the metrics the previous run could not check are now verified

Run `closure_20260923T014046Z`. Module `evidence_audit/closed_loop_validator.py`, output
`CLOSED_LOOP_STRICT.json`. Supersedes `gate_t_closed_loop.py`, whose defects are recorded in
`DEFECTS_CONFIRMED.md`.

## Result: PASS, on both models, with the oracle metrics recomputed

| Check | Qwen3-8B | Llama-3.1-8B |
| --- | --- | --- |
| Step identities expected vs observed (from the manifest, horizon from the episode) | 2,048 / 2,048 | 2,048 / 2,048 |
| Duplicates · missing · unexpected · uncertain dispatches | 0 · 0 · 0 · 0 | 0 · 0 · 0 · 0 |
| Rows missing a required field or a source label | 0 | 0 |
| **States verified** (reconstructed state hash equals the record the model was shown) | **2,048** | **2,048** |
| **Actions re-derived** from the raw reply through the interface contract | **2,048** | **2,048** |
| **Source labels re-derived** (`model` vs `fallback_uniform_budget`) | **2,048** | **2,048** |
| **Dose mappings verified** (requested → executed) | **2,048** | **2,048** |
| Replay mismatches | **0** | **0** |
| Per-episode metrics recomputed and joined exactly | **128 / 0 mismatches** | **128 / 0 mismatches** |

**4,096 steps, 256 episode-system rows.** `expected_utility`, `regret` and `realized_utility` — the
quantities the closed-loop tables report and which the previous run left explicitly unverified —
are recomputed from a reconstructed environment and an independently implemented oracle, and agree
with the exported values to 1e-9.

## What makes this independent

- **The oracle is re-implemented**, not imported. The dynamic program is rebuilt from the episode's
  own parameters and checked against **exhaustive enumeration** of every feasible action sequence on
  a truncated horizon with the real action grid: agreement to 1e-12 on three real episodes. Calling
  `audit_evidence.Oracle` twice would have shown only that it is deterministic.
- **The executed action is re-derived**, not read. The interface contract decides validity, a valid
  reply's own dose is executed, an invalid one falls back to the uniform-budget dose; the
  environment is then stepped with the action *we* derived. The superseded validator never
  reconciled the requested dose with the executed one at all.
- **Identities come from the manifest.** Required models, episodes, systems and the horizon are
  derived from the request plan and the episode (`len(e.gaps)`), never from filenames or a literal 16.

## Coverage, stated honestly

This covers the **two-model `followup24/stage_d` closed loop only**: 32 episodes × 2 agents × 2
views × 16 steps, per model. It says nothing about the nine-model `harness_attr` closed loops, the
fixed-history arm, or the public-environment panels, which are separate studies with separate
evidence.

One coverage hole was found and closed. The run's `release.json` names **one** model and omits
Llama-3.1-8B for a licence-verification reason — yet Llama's steps, journal and per-episode metrics
all exist and feed the closed-loop tables. Defaulting to the release list silently validated half
the data while reporting success. Coverage now follows the **artifacts**, and the discrepancy is
reported in the output.

**A limit worth stating:** every executed action in this panel is labelled `model`. Enum-constrained
decoding with the feasible list drove the valid rate to one, so the fallback never fired. This panel
therefore **cannot** validate the fallback failure paths; those are exercised by fixtures, and a
fixture demonstrates implementation behaviour, not a historical result.

## Fail-closed behaviour

`evidence_audit/tests/test_closed_loop_validator.py`, 12 tests, each mutating real artifacts and
running the **actual CLI**, asserting a non-zero exit:

empty run directory · missing source label · wrong executed units · **coordinated** units-and-budget
edit · tampered outcome · tampered state hash · duplicate identity · missing step · unexpected
identity · corrupt JSON line · partial-but-nonempty panel · and the untampered run still passing.

The first three are cases the superseded validator accepted.
