# REPLAY_PORTABILITY — the closed-loop replay is environment-bound

Run `receiving_acceptance_20260923T104330Z`. This is the principal finding of the receiving acceptance.

## What happened

Running the documented receiving command in the repository's **own locked environment**
(`uv sync --locked --all-groups --extra audit --extra hub`), the Stage-D closed-loop validator
**fails**:

| | states verified | replay mismatches | metric join | verdict |
| --- | ---: | ---: | ---: | --- |
| locked `uv` env (Python 3.11.16, numpy 2.4.6) | 1600 / 2048 | 44 | 84/128 | **fail** |
| production conda env (Python 3.12.14, numpy 2.3.5) | 2048 / 2048 | 0 | 128/128 | **pass** |

Both models fail at identical steps with identical counts. The `metric_join` failure is a
**downstream consequence**, not an independent one: the replay loop breaks on the first state
mismatch, so 44 of 128 trajectories never finish and only 84 metric rows are recomputed.

## It is not the validator, and not the data

Cross-testing separates code from environment. The result follows the **interpreter**, not the
validator:

| Validator | conda env | locked `uv` env |
| --- | --- | --- |
| this branch (`fix/local_closure_20260923`) | **pass** (2048, 0) | **fail** (1600, 44) |
| `zt_0923` predecessor | **pass** (2048, 0) | **fail** (1600, 44) |

Both validators agree within an environment and disagree across environments. The state
reconstruction code (`DoseEnvironment`, `canonical_hash`) is byte-identical between the two
branches; `src/rehab_benchmark/environment.py` and `representations.py` are untouched by the
audit branch.

## Root cause: one unit in the last place

A diagnostic replayed every trajectory in both environments stepping with the **recorded**
executed units, so the action sequence is identical and any difference is purely numerical:

| Quantity | Value |
| --- | --- |
| Scalars compared | 157,696 |
| Scalars differing | 276 (0.175%) |
| **Max relative difference** | **2.189e-16** |
| Max absolute difference | 2.842e-14 |
| Median absolute difference among differing | 7.105e-15 |
| First difference | `54.9972196473` vs `54.997219647299993` |

float64 machine epsilon is 2.22e-16. **The maximum relative difference is one ULP.**

`canonical_hash` is `sha256(json.dumps(asdict(record), allow_nan=False))` — an exact hash over
decimal float representations. A single last-bit change flips it. Under the locked environment,
276 of 2048 recorded state hashes fail to reproduce; under the producing environment, none do.

## What this does and does not mean

**Does not mean:** the study's numbers are wrong; the atlas is corrupt; actions, doses, source
labels or outcomes disagree. Identity completeness is 2048/2048 with no duplicates, no missing
and no unexpected identities in both environments, and the independent oracle agrees with brute
force in both.

**Does mean:** the manuscript's reproducibility claim — that the closed loop is *independently
replayed rather than reported on trust* — holds **only within the numerical environment that
produced it**. A receiving party following the repository's own documented install cannot
reproduce the state hashes. For an acceptance procedure whose purpose is third-party
verification, that is a material limitation, not a footnote.

## Why I did not "fix" it

The obvious change — comparing state with a tolerance instead of an exact hash — is exactly what
the prompt forbids: *"Do not ... bypass an information/identity check, loosen a tolerance just to
pass."* Exact state identity is a deliberate design choice, and whether it should be relaxed is a
scientific decision for the owner, not a convenience for making a check green.

## Owner decision required

1. **Keep exact hashing** and declare the replay reproducible only under a pinned numerical
   environment, which must then be recorded as part of the evidence and stated in the paper; or
2. **Define state identity with an explicit numerical tolerance** (and justify the tolerance
   prospectively), keeping the exact hash as an additional strict-mode check; or
3. **Pin the producing environment in `uv.lock`** so the documented install reproduces it — this
   changes the locked dependency set and needs its own verification.

I recommend recording the producing environment (Python 3.12.14 / numpy 2.3.5) in the run
provenance regardless of which option is chosen, because at present it is not captured anywhere
and was recoverable here only by experiment.
