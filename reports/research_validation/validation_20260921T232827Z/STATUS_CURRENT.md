# STATUS_CURRENT — superseding status for validation_20260921T232827Z

This is the current status. It **supersedes** the blocked statements in the documents listed below
without editing them: each was accurate when written, and the record of what was true before Gate Z
was granted is worth keeping.

Last updated after both re-measurements completed. Where this file and an earlier report disagree, this file is current.

## What changed

Gate Z was **granted on 2026-09-22** by an allocation-specific confirmation from the account holder
(`NO_CHARGE_AUTHORITY.md`), recorded with its scope and with the forms of evidence that were
refused as insufficient. That lifted the GPU block and started the re-measurement frozen in
`PREREGISTRATION_v2.md`.

## Superseded statements

| Document | What it says | Current status |
| --- | --- | --- |
| `GATE_Z_COST_EVIDENCE.md` | "Blocked. The corrected release gate refused all four GPU requests." | **Superseded.** The gate now grants 4/4. The *standard* it describes is unchanged and still in force; only the evidence situation changed |
| `GATE_R_REPORT.md` | affected model conditions "re-run **blocked by Gate Z**" | **Superseded.** All affected model conditions re-run on RNG v2 |
| `GATE_D_REPORT.md` | the prospective same-condition replicate "requires GPU dispatch and is therefore **blocked by Gate Z**" | **Superseded.** Two runs per condition on identical worlds, both environments; dispatch index, worker pid, start time and duration recorded per episode. Its withdrawal of the Crafter contrast is superseded: the contrast is reinstated on the re-measurement |
| `GATE_E_REPORT.md` | "The model side cannot be re-run: **Gate Z blocks GPU dispatch**" | **Superseded.** Both environments re-measured; its statement that every Crafter model-versus-floor claim is withdrawn is superseded by the re-measurement |
| `BLOCKERS.md` #1 | Gate Z blocking | **Resolved** |
| `BLOCKERS.md` #2 | Gate T not started | **Resolved** — see below |
| `FINAL_REPORT.md` | "Gate T was not started"; "no GPU job was dispatched" | **Superseded** by this file and the final report revision |
| Prior run's `BLOCKERS.md` (`completion_20260921T035501Z`) | publication recorded as both resolved and open | **Superseded.** That run was published to `zt_0921`; publication of *this* run is separate and still pending |

## Current state by gate

| Gate | Status |
| --- | --- |
| **Z** — zero-charge authority | **granted**, with the standard strengthened and 66 rejection tests |
| **R** — fallback RNG bound to the episode | **fixed and verified**; affected CPU floors re-measured; BabyAI model conditions re-run |
| **D** — zero-substitution discrepancy | **diagnosed and re-measured prospectively**; cause of the serving nondeterminism remains unidentified from preserved evidence |
| **E** — replay and pairing | **complete**; Crafter pairing failure found, fixed and re-measured; Crafter within-world irreproducibility reported as an environment property |
| **T** — raw replay | **complete** for the fixed-history arm (6,912 first actions, 2,730 repairs) and the closed-loop action/accounting layer (4,096 steps); closed-loop expected-utility/regret **blocked on the missing privileged atlas** |
| **M** — theory and manuscript | **corrected**; 39 pages, 0 errors |

## Still open

1. ~~Crafter re-measurement~~ — **complete.** Both models at 128 episodes × 2 same-world runs.
   Qwen3.5-9B −0.022 [−0.037, −0.008] against the random-valid floor; Llama-3.1-8B +0.073
   [+0.056, +0.092]. The claim withdrawn earlier in this run is reinstated on this evidence only.
2. **Closed-loop expected utility and regret** — not independently verifiable: the privileged
   atlas (`episodes.privileged.json`, `episode_meta.parquet`) is not retained under `outputs/`. No
   synthetic substitute is used.
3. **Cause of live-pipeline nondeterminism** — not identifiable from preserved evidence; raw
   requests, responses and batch composition were never saved for the affected runs. Newly
   instrumented for future runs.
4. ~~Publication of this run~~ — **done.** Authorized separately by the owner and pushed to
   `zt_0922` on `github.com:ywen0511/adaptive-rehab-agent-benchmark` as
   `zhengtaoyao <chhwss698@gmail.com>`, commit `446d3dc`. The branch carries the code, the reports
   in this directory, the manuscript sources and the compiled `paper2/main.pdf`. Raw episode
   records under `outputs/` remain gitignored and on the cluster; `outputs/research_validation/`
   was added to `.gitignore` before the push. No restricted material was uploaded: the one report
   flagged by the pre-push scan (`GATE_T_REPLAY.json`) was inspected and contains only counts,
   agreement rates and taxonomy category names.
5. **Nine-model historical panels** — not re-run; presented with their own settings and captions.
