# CLAIM_DISPOSITION — every claim, and what happened to it

Run `closure_20260923T014046Z`. Original claims stay visible here even where they no longer appear
in the manuscript. Status vocabulary follows §11 of the closure prompt.

| # | Claim | Origin | Disposition | Basis |
| --- | --- | --- | --- | --- |
| 1 | Models score below the BabyAI expert floor | original | **verified** | 160 paired worlds, 2 same-world replicates, task-stratified two-stage bootstrap: −0.256 [−0.306, −0.203] and −0.244 [−0.294, −0.194] |
| 2 | The expert fallback solves 3 of 5 BabyAI task families outright | original | **verified** | per-task table from data; aggregate 0.6125 is exactly the mean of 1.000/1.000/0.062/1.000/0.000 |
| 3 | Under its shipped default the floor is near zero | original | **verified, corrected** | BabyAI 0.013 [0.000, 0.031], not 0; the inference "zero floor ⇒ published numbers uninflated" is **removed** |
| 4 | Qwen3.5-9B scores below the Crafter random-valid floor | original | **withdrawn, then reinstated, then survived correction** | withdrawn when the conditions proved unpaired; re-measured prospectively at 128 worlds; survives floor replication at −0.023 [−0.037, −0.009] over 5 floor realisations |
| 5 | Llama-3.1-8B scores above the Crafter floor | original | **verified** | +0.072 [+0.057, +0.090] |
| 6 | Closed-loop expected utility, realized utility and exact-oracle regret | original | **verified** (was `not_identifiable_from_preserved_evidence`) | atlas recovered byte-identical and identity-established; 4,096 steps replayed, 256 metric rows recomputed to 1e-9; oracle checked against exhaustive enumeration |
| 7 | Getting worse at formatting can raise the measured score | original | **verified, historical panel** | E1 compliance sweep; **not** re-run on the corrected harness, and labelled as the historical panel |
| 8 | The live pipeline is not reproducible | this study | **verified** | prospective same-world replicates: outcome differs on 2/160 and 12/160 BabyAI worlds; action sequences on 39/160 and 126/160; Crafter 14/128 and 1/128 |
| 9 | "32 paired Crafter worlds" | previous run | **withdrawn_claim** | `crafter.Env` was built without a seed; conditions never shared worlds. Not restated |
| 10 | Per-episode seeding makes public runs exactly reproducible | previous run | **withdrawn_claim, narrowed** | true of the null policy only |
| 11 | Logs plus an executable default identify oracle regret | original | **withdrawn_claim** | `L = V*−Q*` needs the oracle; stated as a remark in the method |
| 12 | The privileged expert is an upper bound; the memoryless expert a lower bound | original | **withdrawn_claim** | neither is established; observed scores and permissions reported instead |
| 13 | Live-environment planning corrupted the success verifier | previous run | **withdrawn_claim** | not reproducible across 40 worlds |
| 14 | Expert floor "solves 3 of 5 and fails the other two" | previous run | **corrected** | one of the other two is solved occasionally (2/32) |
| 15 | Gate T "PASS" as an acceptance | previous run | **withdrawn_claim** | the validator passed on empty input, a missing source label, and never checked the dose mapping (`DEFECTS_CONFIRMED.md`). Re-established by the strict validator |
| 16 | Closed-loop atlas is unavailable | previous run | **withdrawn_claim** | it was present outside the benchmark repository; I had searched one directory |
| 17 | The cause of live-pipeline nondeterminism | this study | **not_identifiable_from_preserved_evidence** | raw requests, responses and batch composition were never saved for those runs; now instrumented |
| 18 | Nine-model historical panels under the corrected protocol | — | **not claimed** | only two models were re-measured; the nine-model panels keep their own settings and captions |
| 19 | Any clinical or causal dose validation | — | **not claimed** | simulation on an all-data-fitted atlas; no independent patient or treatment validation |

## Not interchangeable

The inventory distinguishes, and the manuscript does not merge: fixed-history first replies (6,912);
repair replies (2,730); the two-model `followup24/stage_d` closed loop (4,096 steps); the nine-model
`harness_attr` closed loops; the old fixed-seed public panels; and the corrected two-model public
re-measurement. A successful check of one is not evidence for another.
