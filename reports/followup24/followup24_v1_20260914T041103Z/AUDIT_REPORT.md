# Stage A evidence audit (followup24_v1)

CPU only; 0 model calls. All numbers below were recomputed from the saved raw step rows and call logs on the
GM filer with new code (`followup24/audit_evidence.py`, `audit_summary.py`, `report_tables.py`). Only the owner's
frozen M1 components were imported. Regret is in simulated reps/s (×10⁻³ where marked). Machine-readable
outputs: `stageA/*.csv`, `stageA/stageA_audit.json`, `EVIDENCE_INVENTORY.json`. Restricted per-rollout tables:
`outputs/runs/followup24_v1_20260914T041103Z/audit/`.

## Scope (explicit)

| Evidence | What was done | Classification |
| --- | --- | --- |
| `eval_v1_primary_nonllm` (9 policies incl. M1-MPC and oracle), `eval_v1_primary_rl`, `eval_v1_primary_llm` (4 LLM agents × 2 views × 3 seeds) | Full stream recomputation of **every** step row (3,760,128 + 417,792 + 1,671,168 rows) | **Independently verified** |
| `eval_v2_abl_repair_none` (seed 101) | Full stream recomputation (557,056 rows) | **Independently verified** |
| `eval_v2_abl_constrained` (seed 101) | Full recomputation of all saved rows (320,320) | **Verified partial**: 8,200 complete rollouts (shard 0 only), 17,936 incomplete, 8,680 not attempted. Not a completed condition; never pooled. |
| Sensitivity runs (budget ×0.6/×1.4, coarse/fine grid, 32 visits, D=0, population-only), stationary non-LLM, superseded stationary LLM | SHA-256, gzip CRC, line counts, JSON parse | **Reported-only** (bytes intact; semantics not recomputed) |
| Atlas build, context build (priors, corpus), RL histories/selection, predictive track, analysis dirs, synthetic pilots | SHA-256 and JSON parse; `.pt` hashed only, never deserialized; priors/corpus membership audited (section A6) | **Reported-only**, except the prior/corpus audit |
| Paper tables/figures in `gm_fullstudy_zt_0913/paper` | Not re-derived | **Reported-only** |

746 files in 28 run entries were inventoried; none was corrupt or missing relative to its own manifests.

## A1–A2: Inventory and code reconciliation

- Every LSF job snapshot under the GM `jobs/` directory was hashed, and its `job.log` parsed for the steps it wrote.
  The table is in `stageA/code_segments.csv`.
- **Main LLM run: each of the 4 shards was produced by three code segments.**

  | Steps | `runner.py` | Notes |
  | --- | --- | --- |
  | 0 | `bbeca5ad…` | 7,000-token input cap |
  | 1 | `a87a18d8…` | cap 12,000 |
  | 2–15 | `6e8ccb5c…` | cap 12,000; prefix-sorted dispatch |

  `agents.py` `d1d9c077…` and `llm_vllm.py` `4b68a547…` are identical across all three segments. The saved
  `provenance_shardXX.json` records only the last segment, overwritten on resume. All three snapshots are
  recoverable and preserved. None of the 1,671,168 saved calls has an `input_over_limit_not_sent` error; every
  first reply was sent and saved.
- **The uploaded `gm_fullstudy_zt_0913/study_code` files** (`agents.py f84c9202…`, `runner.py cd7c5d97…`,
  `llm_vllm.py 56a681ce…`) equal the v2 ablation jobs (`abl_repair_none`, `abl_constrained`), not the main run.
  Differences from the main-run code, from the full diff:
  - `repair_messages` gained a `generic` mode; the `feasible_list` text is unchanged.
  - The Retriever's cumulative-feature arrays were widened from 16 to 32 visits; identical indexing for ≤16 visits.
  - `llm_vllm.py` added model-ID/TP/thinking arguments and a native-context clamp.
  - The runner added `--repair`, `--constrained`, `--model-id` and `--max-new-tokens`, and executes the thinking-split
    `answer` instead of `raw`. This is the same text for non-thinking outputs: 0 row/call mismatches.

  The mismatch is explained. Old provenance was not replaced.
- Non-LLM and RL runs have one segment each (`runner.py bbeca5ad…`), matched by LSF job ID.
- Constrained ablation: shard 0 is complete. Shard 1 has two jobs (steps 0 and 1–5); shard 2 wrote steps 0–14.
  Shard 3 wrote nothing. `gc174` failed on 2026-09-13 around 21:00Z; the operator stopped all jobs at 02:08Z.

## A3: Stream recomputation (per row, in item order, per shard)

For every row, the audit reconstructs the observable record from the saved executed history and compares its
canonical SHA-256 with the saved hash. It then checks the executed action against the grid and mask
(future-minimum reservation) and the budget before and after. It regenerates the outcome with the owner's
`generate_step` from the paired noise tapes, checks the reward, and computes the per-step conditional loss
against the privileged remaining-horizon DP. For LLM rows it also checks:

- raw first and repair replies and token counts, row against call;
- that the saved request contains the rendered observation;
- that the system-prompt hash is known;
- the executed source against the raw reply;
- that the first-attempt validity reason recomputes identically.

| Run | Rows | Discrepancies | Max \|outcome diff\| |
| --- | ---: | --- | ---: |
| primary non-LLM | 3,760,128 | none | 0.0 |
| primary RL | 417,792 | none | 0.0 |
| primary LLM | 1,671,168 | none | 0.0 |
| no-repair ablation | 557,056 | none | 0.0 |
| constrained (partial) | 320,320 | incomplete items only | 0.0 |

Independent DP oracle values agree with the owner's `exact_oracle` on 200 hash-selected episodes per run (max
|diff| 0.0).

**Discrepancy log (informational, not an error in the saved evidence).** The GM study ran the owner's
environment under CPython 3.12.14, whose builtin float `sum()` is compensated (Neumaier). The owner's locked
environment is CPython 3.11.16, which sums naively. For 1 ULP-different `elapsed_days` (e.g. 3.68148162075
versus 3.6814816207499996), the canonical record hash and the digits shown to the LLM differ between
interpreters. Dynamics, rewards and actions are unaffected. Affected rows: 135,360 (LLM main), 304,560
(non-LLM), 33,840 (RL), 45,120 (no-repair), 22,304 (constrained). The audit reconstructs with 3.12 semantics;
all hashes then match. Portability implication: pin the interpreter for any hash or prompt-level replay.

## A4: Expected-matrix coverage (`stageA/coverage.csv`)

Expected cells are derived from the atlas split assignment: episodes per split × seeds × policies × views.
An inner join is not used.

| Run | Expected rollouts | Complete | Incomplete | Not attempted |
| --- | ---: | ---: | ---: | ---: |
| primary non-LLM | 235,008 | 235,008 | 0 | 0 |
| primary RL | 26,112 | 26,112 | 0 | 0 |
| primary LLM | 104,448 | 104,448 | 0 | 0 |
| no-repair (seed 101) | 34,816 | 34,816 | 0 | 0 |
| constrained (seed 101) | 34,816 | 8,200 | 17,936 | 8,680 |

Caveat: the non-LLM policy list is taken from the run itself (9 policies). The expected-policy set matches the
study plan. Paired estimates below assert complete language/vector pairs for every seed per episode.

## A5: Reconstructed summaries and patient-cluster intervals

- All 336 published primary cells (split × policy × view × seed) reproduce: max |Δ| is 2.2e-16 (expected
  utility), 3.3e-16 (realized), 1.1e-16 (regret), 0 (rollout counts), 1.1e-16 (first-attempt invalid rate),
  9.7e-17 (fallback rate) and 9.1e-13 (mean first-call input tokens).
- Integrity: across 13,056 (episode, seed) pairs, the additive-noise term agrees across **all** runs, policies,
  views and protocols to within 1.6e-15. Minimum regret is −6.7e-16, with 0 oracle-bound violations among
  408,584 complete rollouts.
- Counts: 4,352 test episodes from 990 patients (KPT 1,000 episodes / 557 patients; NP 1,713 / 248;
  NT 1,270 / 593; NPNT 369 / 162). With 3 seeds × 2 views, each LLM agent has 26,112 rollouts. Seeds and tasks
  from one patient are clustered, not treated as independent patients. New-task inference is conditional on
  the 4 selected held-out tasks.

Language − JSON regret (×10⁻³), seeds averaged within episode, 2,000 patient-cluster draws (typed seeds):

| Agent | v1 main (repair on), all splits | Published | No-repair ablation (seed 101) |
| --- | --- | --- | --- |
| Direct | +17.66 [+16.78, +18.62] | +17.7 [+16.7, +18.6] | +22.63 [+21.48, +23.75] |
| In-context M1 | +25.38 [+24.34, +26.44] | +25.4 [+24.4, +26.3] | +26.40 [+25.55, +27.27] |
| Retrieval | +5.07 [+4.48, +5.64] | +5.1 [+4.5, +5.6] | +9.57 [+8.97, +10.16] |
| M1 tool | +3.67 [+3.50, +3.83] | +3.7 [+3.5, +3.8] | +0.011 [+0.007, +0.016] |

Per-split values: `stageA/reconstructed_language_minus_vector.csv`. Retrieval is negative on NT/NPNT in the
main run (−1.79 and −1.64) but positive without repair.

No-repair minus feasible-list repair, same episodes, seed 101, noise terms equal to 1.1e-15 (×10⁻³):
direct −15.69 (language) / −20.80 (JSON); in-context −15.50 / −16.67; retrieval −0.18 / −4.57;
tool −3.62 / 0.00. **The repair turn raises regret relative to the uniform fallback in every unconstrained cell
except tool JSON.**

## A6: Self-retrieval, prior membership and preprocessing sources

The details are in `DATA_PERMISSIONS.md`; the key audited facts are:

- **Self-retrieval occurred in real logs.** KPT: 2,457 of 96,000 retrieval queries (2.56%) in the main run and
  846 of 32,000 (2.64%) in the no-repair ablation included the evaluated episode's own training-seed
  trajectory. NT: 1,530 of 121,920 (1.25%) and 557 of 40,640 queries included the same patient's other-task
  episodes. NP/NPNT: 0. A unit probe against the historical `Retriever` confirms that it has no exclusion.
- **`+own_fit` injection:** all 1,000 KPT episodes carry their own true parameters as a prior candidate. This
  affects `m1_mpc`, `llm_pure_icl` and `llm_tool` on KPT. In addition, 78 KPT episodes are themselves task31
  medoids.
- **Validation membership:** v1 pools include the 581 validation episodes; 2/32, 51/512 and 36/496 candidates
  (global, task, task31) are validation episodes.
- Affected cells: `llm_retrieval`×KPT (self) and ×NT (same patient); `m1_mpc`/`llm_pure_icl`/`llm_tool`×KPT
  (own truth). Validation inclusion affects all prior-using cells, but it is a training/validation-separation
  issue, not test leakage. Non-KPT M1-MPC regret (NP 0.054, NT 0.025, NPNT 0.023 ×10⁻³) is similar to KPT
  (0.057). This suggests, but does not establish, that own-fit injection had little effect on M1-MPC.
- The missing-data denominator is complete for the primary runs (section A4). The constrained ablation's
  denominator is recorded as partial.

## A7: First-attempt, repair and fallback contributions; tokens (`stageA/llm_action_sources.csv`)

Episode regret decomposes exactly into per-step conditional losses along the executed trajectory (telescoping
remaining-horizon DP; unit-tested). Main run (feasible-list repair), all splits and seeds, ×10⁻³:

| Agent / view | Regret | From first-attempt actions | From repair actions | From fallback | Share of steps: first / repair / fallback |
| --- | ---: | ---: | ---: | ---: | --- |
| Direct JSON | 27.46 | 6.48 | 20.98 | 0.000 | 0.175 / 0.825 / 0.000 |
| Direct language | 45.12 | 31.33 | 13.79 | 0.000 | 0.491 / 0.509 / 0.000 |
| In-context JSON | 18.96 | 2.19 | 16.78 | 0.000 | 0.109 / 0.891 / 0.000 |
| In-context language | 44.35 | 34.44 | 9.90 | 0.000 | 0.585 / 0.415 / 0.000 |
| Retrieval JSON | 14.42 | 12.62 | 1.81 | 0.001 | 0.751 / 0.248 / 0.001 |
| Retrieval language | 19.50 | 18.37 | 1.13 | 0.000 | 0.733 / 0.267 / 0.000 |
| Tool JSON | 0.044 | 0.044 | 0 | 0 | 1.000 / 0 / 0 |
| Tool language | 3.71 | 0.11 | 3.60 | 0 | 0.871 / 0.129 / 0 |

No-repair ablation (seed 101): direct JSON 6.78 (5.66 first, 1.12 fallback; 78.7% of steps are fallback);
direct language 29.40 (28.86 first, 0.54 fallback; 58.3% fallback). In-context: JSON 2.42 (84.4% fallback),
language 28.82 (56.0%). Retrieval: JSON 9.78 (19.9%), language 19.35 (28.1%). Tool: JSON 0.044 (0%),
language 0.054 (7.9%).

**Interpretation boundary.** In both protocols, a large part of each JSON arm's advantage is carried by steps
where the executed action was not the model's own first choice: a feasible-list repair or the uniform fallback.
The shares of those steps differ by view, and closed-loop states diverge. So v1 does not identify a pure
representation effect on the model's own decisions. That is the question Stage C was designed for, and it was
not run.

First-attempt failure taxonomy (main run, recomputed reasons; all replies were well-formed JSON):

| Agent / view | Valid | Off-grid | Budget / future-minimum |
| --- | ---: | ---: | ---: |
| Direct JSON | 36,592 | 135,579 | 36,725 |
| Direct language | 102,559 | 34,928 | 71,409 |
| Tool language | 182,048 | 26,738 | 110 |

(Each row covers 208,896 steps.) Numeric conversion labels (for example, units emitted instead of a normalized
dose) were not derived in this stage.

**Tool obedience:** the tool's recommended dose was executed at 100% of JSON tool steps, 92.0% of language tool
steps in the main run, and 99.6% in the no-repair ablation.

**Total tokens, including repair** (the old summary's per-call means used first calls only): 10.70 billion
input+output tokens in the main LLM run, of which 2.89 billion were repair calls. Examples, main run:

| Agent / view | Total tokens | Repair-call tokens | Mean tokens per call incl. repair | Old first-call-only mean input |
| --- | ---: | ---: | ---: | ---: |
| Direct JSON | 559.4 M | 264.8 M | 1,467 | 1,397 |
| Direct language | 366.0 M | 131.6 M | 1,161 | 1,111 |
| In-context JSON | 2,808.0 M | 1,334.2 M | 7,109 | 7,043 |
| Tool language | 1,638.1 M | 186.5 M | 6,949 | 6,937 |

All per-cell totals are in the CSV.

## Acceptance against plan section 4

Delivered: evidence inventory, coverage table, discrepancy log, independently reconstructed tables, and the
explicit scope above. Stated limits:

- Sensitivity, stationary, RL-training, predictive and pilot artifacts remain reported-only.
- Model weights were not re-hashed.
- v1 repair request texts are reconstructible but were not saved verbatim.
- No missing history was regenerated and no model call was made.
