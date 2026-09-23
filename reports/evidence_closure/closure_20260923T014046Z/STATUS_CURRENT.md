# STATUS_CURRENT — closure_20260923T014046Z

Current status. **Supersedes** the statements listed below without editing them; each was accurate
when written.

| Document | Superseded statement | Current |
| --- | --- | --- |
| `research_validation/.../FINAL_REPORT.md` | closed-loop expected utility and regret "cannot be [verified] from what is retained"; the privileged atlas "is not retained" | **Wrong.** The atlas exists outside the benchmark repo, byte-identical; the metrics are verified |
| `research_validation/.../GATE_T_REPORT.md` | Gate T verdict **PASS** | **Withdrawn as an acceptance.** That validator passed on empty input, a missing source label, and never checked the dose mapping. Re-established by `closed_loop_validator.py` |
| `research_validation/.../BLOCKERS.md` #2 | closed-loop replay blocked on missing inputs | **Resolved** |
| `research_validation/.../ENDPOINTS_v2.json` | Crafter contrast −0.0224 [−0.0369, −0.0082] | **Superseded** by −0.0230 [−0.0368, −0.0089] with floor variance identified |
| `research_completion/.../*` | prior-phase status | superseded by the validation run, then by this one |

## Gate status

| Gate | Status |
| --- | --- |
| A obligation inventory | verified |
| B inputs and coverage | verified |
| C closed-loop correctness | verified (fallback failure paths: fixtures only) |
| D public inference | verified |
| E needed experiments | verified (raw-request instrumentation: `implemented_unverified`) |
| F scientific scope | verified |
| G manuscript | verified |
| H engineering | verified same-host; different-machine not attempted |
| I delivery | **blocked** — publication pending authorization |

**Overall: `partial_with_blockers`.** Manuscript: technically ready, requires author scientific
judgement, not ready to submit.

## Headline numbers as they now stand

| Contrast | Value |
| --- | --- |
| BabyAI, Qwen3.5-9B − expert floor | −0.256 [−0.306, −0.203] |
| BabyAI, Llama-3.1-8B − expert floor | −0.244 [−0.294, −0.194] |
| Crafter, Qwen3.5-9B − random-valid floor | −0.023 [−0.037, −0.009], 5 floor realisations |
| Crafter, Llama-3.1-8B − random-valid floor | +0.072 [+0.057, +0.090] |
| Closed-loop replay | 4,096 steps, 256 metric rows, 0 mismatches |
