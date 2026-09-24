# CHECKS — refusal, tamper, wrong-interpreter and portability

Run `finalize_zt0925_20260924T010256Z`. Synthetic and real-data checks are recorded separately, as required. Every
mutation was applied to a **copy**; the authentic run directory and atlas were never written to,
and the mutated copies were deleted afterwards.

| Check | Kind | Expected | Exit | Verdict |
| --- | --- | --- | ---: | --- |
| missing input (nonexistent run directory) | synthetic | refuse | 1 | OK |
| malformed input (one step row truncated mid-object) | synthetic | refuse | 1 | OK |
| semantic tamper (`d/00/direct/json/00`, executed units 8 → 7) | synthetic | refuse | 1 | OK |
| wrong interpreter (CPython 3.11.16, authentic data) | **real-data** | refuse | 1 | OK |
| authentic control (CPython 3.12.14, authentic data) | **real-data** | accept | 0 | OK |
| outside working directory (`cwd=/tmp/…`) | **real-data** | accept | 0 | OK |

6 checks, 0 unexpected. Receipt: `NEGATIVE_CHECKS.json` (restricted — it names input paths).

## A failed first attempt, kept on the record

The first run of this suite reported the wrong-interpreter check as **UNEXPECTED**: it returned
0 where refusal was required. The cause was mine — the path I passed as "3.11" was
`arb_real_evidence_finish/.venv/bin/python`, which earlier `--python 3.12` runs had replaced, so
it was actually CPython 3.12.14. I verified the interpreter, built a genuine 3.11.16 environment
from the same lock, and re-ran. The corrected result is the table above.

That first result was an artefact of my test harness, not a property of the validator, and it is
recorded here rather than quietly overwritten.
