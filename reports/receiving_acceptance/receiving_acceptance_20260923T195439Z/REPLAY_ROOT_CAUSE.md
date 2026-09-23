# REPLAY_ROOT_CAUSE — the drift is CPython's `sum()`, not NumPy

Run `receiving_acceptance_20260923T195439Z`. This **supersedes and corrects** the attribution in
`reports/receiving_acceptance/receiving_acceptance_20260923T104330Z/REPLAY_PORTABILITY.md`,
which named "numpy 2.3.5 → 2.4.6" as the cause. `ERRATA.md` point 6 was right to reject that
claim, and the controlled comparison it asked for now **excludes NumPy entirely**.

## What the earlier report got wrong

It cross-tested two *validators* against two *environments* and correctly concluded the result
follows the environment. It then named NumPy as the changed dependency without holding anything
else fixed. In fact the two environments differ in **190 of 218 distributions**: the producing
environment is the full GPU/serving stack (torch, cuda-*, flashinfer, vllm dependencies), the
locked one is a 43-package CPU audit set. NumPy was one difference among many.

## Controlled comparison

Dependency set held fixed at the repository lock; only the interpreter or only NumPy varied.

| Interpreter | Build | NumPy | bundled OpenBLAS | Recorded state hashes reproduced |
| --- | --- | --- | --- | ---: |
| CPython 3.12.14 (conda, producer) | GCC 15.3.0 | 2.3.5 | 0.3.30 | **2048 / 2048** |
| CPython 3.12.14 (conda, producer) | GCC 15.3.0 | 2.4.6 | 0.3.31.188.0 | **2048 / 2048** |
| CPython 3.12.14 (uv-managed) | Clang 22.1.3 | 2.5.3 | — | **2048 / 2048** |
| CPython 3.11.16 (uv-managed, locked) | Clang 22.1.3 | 2.3.5 | 0.3.30 | 1772 / 2048 |
| CPython 3.11.16 (uv-managed, locked) | Clang 22.1.3 | 2.4.6 | 0.3.31.188.0 | 1772 / 2048 |

Across **three NumPy versions, two OpenBLAS builds, two SIMD baselines and two compiler
toolchains**, the only determinant is the **CPython minor version**. Pinning NumPy to the
producer's version on the locked interpreter changes nothing; moving to 3.12 fixes it completely,
even with a *newer* NumPy than the locked one.

## Exact ULP diagnostic

Requested by `ERRATA.md` point 6. Bit-distance, not a relative-error proxy:

| Quantity | Value |
| --- | --- |
| Scalars compared (one model, 128 trajectories, 2048 steps) | 157,696 |
| Scalars differing | 276 (0.1750%) |
| **ULP distance distribution** | **{1: 276}** — every difference is exactly one ULP |
| Max ULP distance | 1 |
| Median ULP distance | 1 |

## Mechanism, identified

`math.exp` and `**` are **bit-identical** between the two interpreters, so libm is not involved.
The difference is in CPython's builtin `sum()`:

| Case | Python 3.12.14 | Python 3.11.16 |
| --- | --- | --- |
| `sum([0.1]*10)` | `0x3ff0000000000000` (exactly 1.0) | `0x3fefffffffffffff` (1 ULP below) |
| `sum([1e16, 1.0, -1e16])` | `1.0` | `0.0` |
| `sum([7.0] + [0.1]*10)` | `0x4020000000000000` | `0x401ffffffffffffc` |

CPython 3.12 evaluates `sum()` over floats with Neumaier compensated summation; 3.11 accumulates
naively. An explicit left-to-right loop agrees with 3.11 in every case, confirming the builtin is
the difference.

That builtin is on the state path, once per observation:

    src/rehab_benchmark/environment.py:170
        float(sum(e.gaps[: self._visit + 1])),     # elapsed_days

`elapsed_days` enters every `Record`, and `canonical_hash` is an exact SHA-256 over the serialised
record, so a one-ULP change in that field changes the state identity. `src/rehab_benchmark/
policies.py:41` uses builtin `sum()` over a float generator as well.

## Why the repository reproduces this by default

`pyproject.toml` declares `requires-python = ">=3.10,<3.13"`, so the lock legitimately resolves
**3.11.16** — an interpreter on which the recorded evidence cannot reproduce. The documented
receiving command therefore fails on a correct, unmodified checkout.

## Resolution, and what it is not

Pinning the replay interpreter to **CPython 3.12** restores exact reproduction: 2048/2048 recorded
state hashes, with the identical locked dependency set. This is **not** a relaxed tolerance, a
rounded hash or a bypassed identity check — exact `canonical_hash` equality is retained and is what
now passes.

Recommended, for the owner: tighten `requires-python` to `>=3.12,<3.13` (or pin the replay
environment explicitly) and record the producing interpreter in run provenance, where it is still
absent. Narrowing the supported range is a packaging decision with its own consequences, so it is
proposed rather than applied to the root project here.

## Residual limits

The controlled comparison identifies the CPython minor version and a sufficient mechanism. It does
not prove `elapsed_days` is the *only* affected quantity, and it does not establish that no other
dependency could independently perturb some other field. Both interpreters were exercised on one
machine and one CPU model.
