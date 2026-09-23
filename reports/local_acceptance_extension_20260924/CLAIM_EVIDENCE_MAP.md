# Manuscript claim-to-evidence map

This is a source-reviewed acceptance checklist, NOT an accepted empirical paper.
Historical `paper2/` is unchanged. `MANUSCRIPT_INVENTORY.json` records every literal
macro definition, its reachable uses, input/figure dependencies and source hashes.
It also separates unused legacy assets from the files actually included by `main.tex`.
Successful structural indexing means no missing literal asset or duplicate active
macro was found; it does not verify numbers, citations, TeX rendering or scientific claims.

The following rows cover scientific claim families, including hard-coded prose.
Locations are paragraph/section anchors, not a promise that every sentence is accepted.
`Pending` always means real evidence has NOT been accepted locally.

| ID / manuscript location | Claim / source needed | Check available and remaining acceptance |
| --- | --- | --- |
| T1 — abstract; method `eq:mixture` | Executed policy is a mixture | State-dependent `v(s)` identity for the actual failure/repair contract. Abstract's scalar `v` must not imply a global state-independent policy. Repair needs first/repair/default sources or validity defined after repair. No empirical conclusion follows from algebra alone. |
| T2 — method `prop:identify`; introduction attribution paragraph | Logs identify authorship regret | Requires known or validated `L`, not logs plus an executable default alone. Method now says this; introduction still omits the additional requirement. Fixed validator checks arithmetic, not intrinsic ability. |
| T3 — method `prop:nonmono` | More valid outputs can worsen score | Fixed distribution, identical behavior outside the changed subset and inferior actions within it are assumptions. Do not call a changed live trajectory a fixed-output intervention. |
| T4 — method `prop:rank` | Common-scalar critical loss | `rank_inversion.csv` is verified only arithmetically. Actual model-specific failure subsets invalidate general reachability interpretation. Equal valid rates are insufficient; synthetic counterexample exists. The manuscript already withdraws the old percentage: do not restore it via regenerated legacy assets. |
| T5 — method `sec:closedloop`; appendix telescope | Per-step gaps telescope | General statement is in expectation, assuming proper optimal values/transition expectations. M1's action-dependent objective can telescope along a dose schedule; that does not prove deterministic general-environment trajectories. Independent oracle/gap tests cover the simulator case. |
| E1 — setup, controlled environment | Atlas size, 16 visits, 64 fixed states/16 patients and 32 disjoint closed patients | Pending frozen selection/atlas authentication and complete identities, not counts inferred from surviving exports. All-data fitted atlas is model-conditional, not independent-patient simulator validation. |
| E2 — setup, models | Nine models, pinned revisions/weights, 160 vs 512 tokens, 9,642 saved replies | Pending original manifests/journals/configuration and audit by experiment. Validator checks E1 reserved usage, not weight-file authenticity or absent E2 requests. Reconcile 20,736 planned calls in introduction with actual/conditional dispatch denominators. |
| E3 — setup factors; abstract/interface claim | Feasible list removes all invalid outputs | Separate `list_free` from `list_enum`; list display and constrained decoding are different interventions. Do not attribute the combined condition to list display alone. Fixed raw/summary acceptance permits this check. |
| E4 — `tab:closed_main`, `PhieNoListMeas`, valid-rate range | Main closed-loop scores and model-step means | New aggregate `--scope closed` checks all episode-derived means/components/tokens and patient-bootstrap bounds. Pending real inputs. Generator rescales conditional per-step means by fixed 16: verify every included horizon is 16 before using that table; unequal-horizon tests do not authorize that scaling generally. |
| E5 — `tab:floor`, planner beats models | Six default/reference policies | New `--scope defaults` replays all frozen episodes/seeds, checks six policy means, saves restricted step traces and independent DP totals. Planner implementation shared, not Bayes-optimality proof. Privileged oracle has hidden parameters/future schedule. Pending real inputs. |
| E6 — `tab:identity`, `IdentityErr` | Mixture exactness | Fixed reconstruction checks first/repair/default accounting. Table's `harness_floor_regret` is unconditional; identity requires failure-subset floor. Rename/explain the displayed column rather than imply it is the mixture term. Undefined endpoint diagnostics must not be zero-filled. |
| E7 — default swap table/figure, `DefaultSpread` | Same-model score variation | Closed aggregate acceptance pending. Shared model/configuration/seed does not keep later closed-loop prompts/states identical. Caption currently says identical prompts: narrow to configuration/initial panel, unless explicitly using fixed histories. Ratios require positive-denominator coverage and absolute differences. |
| E8 — invariance table, `AttrSpread`, `MeasRatioFixed` | Valid-only loss invariant across defaults | New fixed aggregate reconciliation. Construction property on frozen replies, not unbiasedness or cross-model comparability. Retain zero-valid NA and model-specific subsets. Pending real inputs. |
| E9 — parser table, qualitative fenced reply | Strict vs fence-tolerant effects | New parser reconciliation reuses exact saved first replies; no repair/new generation. Its `harness_floor_regret` is conditional on invalid replies, unlike fixed-summary floor. Preserve errors/unclosed reasoning; quote pointers/hashes still needed. |
| E10 — rank stability table; hard-coded 0.23/0.19 | Closed-loop ranking instability | New complete ranking reconciliation, with common-model coverage. Historical statistic is tau-a-like with tied products zero, NOT corrected tau-b. Hard-coded averages must state included cells and NA handling and be regenerated from accepted tables. |
| E11 — corrected rank agreement, `Agree*` | Sixteen tau-b agreement cells, intervals | `evidence_audit.selection` plus its existing hand-computed/unequal-cluster tests; rerun ONLY after fixed-record validation. New legacy aggregate validator does NOT accept these corrected outputs. Preserve model alignment, undefined bootstrap counts, overlapping cells and multiplicity caveat. Enum is another policy, not ground truth. |
| E12 — corrected coverage, `CoverageMin` | Selected-subset sizes and bias | Same accepted fixed-record source and `selection`; reconcile complete cell keys/zero-valid NA. Do not equate low conditional loss with superior whole-panel policy. Pending actual corrected-table regeneration. |
| E13 — corrected flips, `Flip*` | 284/2,592 observed and 102 qualified contrasts | `evidence_audit.rank_flips` uses no-repair, tau-independent sign reversals and paired patient draws; exact tolerance is 1e-10 with sensitivities 1e-8/1e-6. Rerun after fixed acceptance. New exploratory reversal diagnostics use different scope/tolerance and MUST NOT replace these macro counts. Bootstrap reversal frequency is not multiplicity-adjusted significance. |
| P1 — BabyAI paired tables, null/expert macros | Corrected seeded-world floor/model comparison | `PublicStudy` strict frozen manifest; `endpoints_v2`, `paper_assets`, `figures_paired`. Pending complete public panels/action tapes and regeneration. Privileged expert is not information-matched. Legacy nine-model panel and corrected two-model panel must stay distinct. |
| P2 — expert failure and unmodified comparator | Invocation/exception percentages and return | New strict instrumentation loader requires nonnegative integer counters. Pending original counters and exact panel scope; missing is not zero. Expert exceptions produce fallback-of-fallback actions. |
| P3 — Crafter paired tables and Qwen contrast | Corrected reset pairing, two model runs/five floors | Original panels, seeds and action tapes required. Historical, conditional-world and crossed-run intervals answer different questions. Two runs do not certify population-of-runs coverage. Seven stale bounds require full-precision regeneration, not manual Markdown transcription. |
| P4 — public floor figure | Plot agrees with tables | Earlier figure/table estimator scopes differ. New generator averages planned runs; BabyAI descriptive table still selects first run in its historical path. Reconcile chosen estimand and captions, not just appearance. PDF/PNG acceptance pending. |
| P5 — run-order controls and `NoiseSpread` | Live variability and cause | Existing evidence shows observed differences; absent raw public requests/batches prevent identifying serving-stack cause. Observed max spread is not a universal detection threshold. No paid/new model runs in current phase. |
| P6 — compliance sweep table/figure | Forced invalidity improves progression | Historical diagnostic panel, not a corrected independent-world replication. Live closed-loop actions change future observations even with same model/seed; revise “holding everything else fixed” and do not assert a fixed-history causal proof from this panel. Raw intervention logs needed. |
| P7 — reproducibility and Stage D counts | Replay actually passed | Distinguish two-model Stage D from nine-model main study; require receipts not prose. Receiving report says producer environment passes while locked environment differs. Preserve exact state hashes. Pending authenticated inputs and isolated producing environment. |
| P8 — null/expert repeatability and zero-substitution tapes | Environment/null/live are separately reproducible | Independent fixed action tape, null-policy repeat and live-system evidence are different. Accept only tested worlds; never extrapolate null equality to live reproducibility. Some qualitative logs edited/ellipsized: not byte-exact quotes. |
| S1 — related work/survey/published rates | Source-verified harness counts and external percentages | Existing pinned survey artifacts/citations need source-snapshot reconciliation by receiver. No fresh external literature verification occurred locally. Do not call a grep of bibliography a verified survey. |
| S2 — abstract “release the audit code”; reproducibility promises | Availability of code/data | Private GitHub sharing and old HF snapshot receipts do not mean public release or later-run delivery. This branch is not pushed. Revise availability to actual access restrictions and delivered revisions. |
| S3 — protocol “close to floor means not competent” | General competence conclusion | Replace with “has not established added value over this specified comparator on this evaluation.” Public environments without known `L` cannot report regret MAS merely from success. Existing method already states this more narrowly than protocol prose. |
| S4 — limitations “no number... but a completed run” | Blanket evidence assurance | Retained rounded/macrogenerated numbers and missing raw acceptance do not justify blanket validation. State historical numbers are provisional and distinguish algebra/synthetic diagnostics from empirical runs. |

## Priority edits in a NEW working manuscript

1. Fix cross-section contradictions T1/T2/E3/E6/E7/S2/S3/S4 without changing results.
2. Authenticate and validate E1 raw records, then accept legacy tables with the new
   aggregate tool. Re-run corrected `selection` and `rank_flips` from that same
   accepted fixed-record export; reconcile *all* generated rows and summary JSONs
   with their historic versions, preserving any differences. Do not mix tau conventions.
3. Regenerate public endpoints/assets with complete manifests and choose/label
   uncertainty scope explicitly. Do not call an unapproved estimand confirmatory.
4. Generate macros/tables/figures only into a new draft, then resolve each row here
   to artifact hash + command + receipt + interpretation. Compile and visually inspect
   that new PDF. A LaTeX success alone is insufficient.

No GPU is needed for these steps. Blocked original evidence cannot be replaced by
synthetic passes. The highest-value next work remains producer-side acceptance,
not additional model evaluation.
