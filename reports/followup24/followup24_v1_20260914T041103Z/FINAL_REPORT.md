# followup24_v1 final report

Run `followup24_v1_20260914T041103Z`, from 2026-09-14T04:11:03Z; deadline 2026-09-15T04:11:03Z.
Human operator: zhengtaoyao. Plan: `NEXT_STEP_PLAN.md` (SHA-256 `73f75ffd…330a`, owner commit `b19b4fd`).
Status: **partial, local, unpublished**. Stages A and B are complete. Stages C and D were not attempted.
Nothing was committed, pushed or uploaded.

## Summary

- **v1 evidence.** The primary GM v1 evidence reproduces exactly from raw rows: 6.4 million step rows, all 336
  published primary cells, the noise pairing and the oracle bound.
- **Information leaks.** The audit found two leaks that affect specific cells:
  - The known-patient-task (KPT) priors inject each episode's own true parameters.
  - The retriever returned the evaluated episode's own trajectory in 2.6% of KPT retrieval queries.
- **Feedback.** Posterior feedback adds **exactly nothing** to the matched fixed-prior planner: 0 of 7,680
  planner decisions changed across 240 patients. The fixed-prior planner already removes 96% of the small
  uniform-to-oracle gap. The prior and the allocation explain M1-MPC's performance, not parameter learning.
- **Interface question.** Whether the language penalty survives action-interface normalization is **still
  open**. v1 cannot separate it from repair and fallback, and the Stage C experiment designed for this was not run.
- **Process failure.** A blocking question consumed 18 of the 24 hours (details in question 5).

## 1. Which v1 results were independently verified, and which remain reported-only?

**Independently verified** (full stream recomputation of every saved step row with new code and the owner's
frozen M1; see `AUDIT_REPORT.md`):

- The main decision matrix: 9 non-LLM policies including M1-MPC and the oracle, vector PPO, and 4 LLM agents ×
  JSON/language × 3 seeds × 4,352 test episodes.
  - 5,849,088 rows, 365,568 rollouts, 0 discrepancies.
  - All 336 published summary cells match to ≤3.3e-16.
  - Noise pairing holds to 1.6e-15; 0 oracle-bound violations.
  - The language − JSON patient-cluster intervals reproduce (e.g. direct +17.66 [+16.78, +18.62] ×10⁻³).
- The no-repair ablation (seed 101): 557,056 rows, 0 discrepancies, complete coverage.
- The constrained-decoding ablation is verified **as partial only**: 8,200 of 34,816 rollouts complete. It is
  not a completed condition.
- Code provenance: each main-run shard came from three recoverable code segments (steps 0 / 1 / 2–15). The
  uploaded `study_code` is the v2 ablation code; the mismatch is explained and no provenance was rewritten.

**Reported-only** (bytes, gzip CRC and JSON parse verified; semantics not recomputed):

- sensitivity runs (budget, grid, 32 visits, D=0, population-only) and stationary initialization;
- the RL training histories and selection;
- the classical prediction track;
- the synthetic pilot;
- the paper tables and figures;
- model-weight hashes, which were not re-read.

**Qualified:** the v1 KPT results for `m1_mpc`, `llm_pure_icl` and `llm_tool` are privileged/idealized, because
of `+own_fit`. The `llm_retrieval` KPT and new-task (NT) results include self or same-patient retrieval
(question 2).

## 2. Did self-retrieval occur, what did the prior/data audit find, which cells are affected, and is the denominator complete?

**Yes, in the real logs.**

- 2,457 of 96,000 KPT retrieval queries (2.56%) returned the evaluated episode's own training-seed trajectory
  (no-repair ablation: 846 of 32,000).
- 1,530 of 121,920 NT queries (1.25%) returned the same patient's other-task episodes (no-repair: 557 of 40,640).
- New-patient (NP) and new-patient-new-task (NPNT) queries: 0.
- The historical `Retriever.query()` has no exclusion argument (unit probe passed).

**Prior and data audit.**

- **Own-fit injection:** every one of the 1,000 KPT episodes receives its own true simulator parameters as a
  prior candidate (`+own_fit`). In addition, 78 KPT episodes are medoids of their own task prior.
- **Validation in the pool:** v1 prior and corpus pools include the 581 validation episodes (2/32, 51/512 and
  36/496 candidates).
- **Grids:** the v1 dose grids use Stage-34 temporal-training doses from all patients and tasks (historical
  preprocessing, not policy-training-only).
- **Heuristic threshold:** includes simulated training-seed outcomes of validation and KPT episodes.
- **NT prior:** the global prior carries fitted parameters of NT patients' other tasks (25/32 candidates).

**Affected cells:** `llm_retrieval` × KPT (self) and × NT (same patient); `m1_mpc`, `llm_pure_icl` and
`llm_tool` × KPT (own truth); all prior-using cells (validation membership, which is a train/validation
separation issue, not test leakage).

**Denominator:** complete for the v1 primary runs and the no-repair ablation, using expected-matrix coverage
rather than an inner join. It is incomplete and recorded as such for the constrained ablation (17,936
incomplete, 8,680 not attempted).

The new code (`followup24/permissions.py`) fixes all of these for future runs:

- the prior pool is `train AND NOT validation AND not an evaluated patient`;
- there is no own-fit candidate;
- retrieval requires a trusted episode-and-patient exclusion.

Tests cover these rules. v1 evidence is untouched.

## 3. Does posterior learning materially improve over the matched fixed-prior planner?

**No. The improvement is exactly zero in this design.**

**Design.** 240 result-blind episodes (one per patient), 60 per original split, all 20 tasks, 2 fresh seeds,
unchanged 16-visit grids and budgets. The prior is the corrected common prior (no validation, no evaluated
patient, no own-fit, guard asserted). Both planners share candidates, initial weights, gap distribution and
horizon, and differ only in mixture-weight updating (tested).

Results (patient-level bootstrap, 2,000 draws; ×10⁻³ reps/s):

| Quantity (all splits, 240 patients / 480 rollouts) | Mean [95% CI] |
| --- | --- |
| Regret, uniform budget | 0.801 [0.660, 0.948] |
| Regret, balanced-front | 0.543 [0.434, 0.665] |
| Regret, fixed-prior planner | 0.0319 [0.0183, 0.0480] |
| Regret, posterior planner | 0.0319 [0.0187, 0.0482] |
| **Feedback gain (posterior − fixed-prior expected utility)** | **0.000 [0.000, 0.000]**; 0/240 episodes positive or negative |
| Fixed-prior − uniform expected utility | +0.769 [+0.633, +0.907] |
| Balanced-front − uniform expected utility | +0.258 [+0.208, +0.313] |

- **Per split:** the feedback gain is exactly 0 in KPT, NP, NT and NPNT. Posterior-planner regret per split is
  0.036 / 0.051 / 0.019 / 0.021 ×10⁻³ (`cpu_feedback.csv`).
- **Not a vacuous null:**
  - The posterior weights differ from the fixed weights at all 7,200 post-cold-start steps (mean entropy
    3.28 → 2.29 nats, against a K=32 maximum of 3.47), yet the discrete budget allocation never changed.
  - A constructed two-candidate world confirms the posterior planner can act differently (test passes).
- **Integrity:** noise spread 4.4e-16, minimum regret 0, semantic replay passed.

**Interpretation, under this model only.** M1-MPC's near-oracle performance comes from knowing the M1 structure
and a population prior, plus exact budget allocation. Within 16 visits, feedback does not change the
decisions. Neither planner values future information; neither is Bayes-optimal. The candidate parameters are
all-data atlas fits. This is not a statement about clinical learning. Following the plan's decision guidance:
**do not portray this as a difficult parameter-learning task.**

## 4. Does representation have a consistent effect after action-interface normalization? Model-driven or fallback-driven? Tool obedience?

**Normalized-interface effect: not measured.** Stage C was not run, so there is no evidence with the explicit
feasible-dose list on the first turn.

What the verified v1 evidence does and does not show:

- **The language penalty exists under both protocols,** but it is entangled with the action interface:

  | Agent | Language − JSON, feasible-list repair | Language − JSON, no repair |
  | --- | --- | --- |
  | Direct | +17.7 | +22.6 |
  | In-context | +25.4 | +26.4 |
  | Retrieval | +5.1 | +9.6 |
  | Tool | +3.7 | +0.011 |

  (×10⁻³, patient-cluster CIs exclude 0.)

- **The JSON arms are carried by repaired or fallback actions** far more than the language arms:

  | Arm | Steps executed from repair | Steps executed from uniform fallback (no-repair run) |
  | --- | --- | --- |
  | Direct JSON | 82.5% | 78.7% |
  | Direct language | 50.9% | 58.3% |
  | In-context JSON | 89.1% | 84.4% |
  | In-context language | 41.5% | 56.0% |

  In the no-repair run, the uniform fallback is near-optimal, so a higher fallback share mechanically lowers
  regret. The v1 JSON advantage is therefore **substantially fallback-driven**, and the closed-loop states
  differ by view. The share of the gap that reflects the model's own choices cannot be identified from v1.
- **The repair turn is harmful.** Replacing feasible-list repair with the uniform fallback lowers regret in all
  unconstrained cells except tool JSON. For example, direct: −15.7 (language) and −20.8 (JSON) ×10⁻³ on
  identical noise.
- **Tool obedience explains the tool agent.**
  - The tool's recommendation was executed at 100% of JSON steps, 92.0% of language steps with repair, and
    99.6% without repair.
  - Tool JSON regret (0.044) equals M1-MPC.
  - The tool-language gap (3.71) is 97% repair-step loss (3.60). Without repair it nearly vanishes (+0.011).

## 5. What completed, failed, was not attempted, or requires new authority? Exact totals

**Completed**

- Stage A: inventory, reconciliation, recomputation, coverage, summaries and intervals, data audit, A7
  decomposition, token totals.
- Stage B: permission fixes; 23 invariant tests passed (tamper, missing-row, replay, supervisor, planner
  distinction, historical-retriever probe); CPU feedback diagnostic; semantic replay.

**Failed and fixed (evidence preserved in `CPU_LEDGER.jsonl` and logs)**

Three supervised commands exited non-zero on coding errors (a missing `patient_cluster` column in v1 metadata)
and were rerun after the fix. No failed attempt had produced output bundles. The first recomputation attempt on
the constrained run also exposed the CPython-version hash difference; its outputs were superseded by the
corrected rerun.

**Not attempted**

- Stage C (fixed-history GPU interface experiment) and Stage D (closed loop).
- The narrow live-release path, the journal-based live runner and its fake-backend interruption tests.
- Llama-3.1-8B license, hash and compatibility verification.
- Numeric conversion error labels for the v1 logs.
- Semantic recomputation of sensitivity runs.

**Process failure (disclosed)**

At about 04:35Z, before any CPU work, the agent asked the operator the plan-required zero-charge confirmation as
a *blocking* question. The answer arrived at 22:27Z, so about 18 hours passed with no work. The hour-4/8/16
checkpoints were missed. The unaffected CPU stages should have run in parallel. By the time Stages A/B were done
(about 23:05Z) the run was past hour 16 ("stop waiting for queued compute"). The hour-20 dispatch cutoff
(00:11Z) left no room to build and test the live-release path first. The plan says to drop later stages rather
than skip validation, so C/D were dropped.

**Exact totals**

| Resource | Used |
| --- | --- |
| GPU | 0 allocated GPU-hours; 0 LSF jobs submitted |
| Live model attempts | 0 |
| Tokens | 0 |
| CPU | See `RESOURCE_REPORT.json` (≈0.5 h supervised of the 4 h allowance) |
| Peak process-tree RSS | 874 MiB (limit 2 GiB) |
| Monetary | $0 incremental. Free-allocation basis: the operator's recorded confirmation (unused) and CPU on the existing GM login host. No cloud, API, purchase or upload. |

**Requires new authority**

- Any Stage C/D run: a new time-boxed plan and ledger; this plan's budget and deadline must not be reused.
- Result publication to GitHub or HF.
- Any fully refitted patient-independent simulator.
- Paper submission and authorship decisions.

## 6. Continue, narrow, or pause?

**Recommendation: narrow; pause any broad LLM expansion.**

1. **Pause** the old v2 queue (extra backbones, thinking, high-headroom LLM runs, LoRA/"method" ideas).
   - Absolute stakes are small. Mean uniform regret is 0.80 ×10⁻³ reps/s, and balanced-front already reaches
     0.54 ×10⁻³.
   - The direct, in-context and retrieval LLM agents are 15–50× worse than uniform (14–45 ×10⁻³). The tool
     agent only matches M1-MPC by copying it. The v1 gaps are driven largely by the action interface.
2. **Do not frame the benchmark as parameter learning.** Feedback gain is exactly 0 across 240 patients; prior
   plus allocation suffices.
3. **Narrow the paper to reproducible findings plus interface/fallback confounding:**
   - near-optimality of simple schedules and prior-based allocation;
   - LLM action-validity failures;
   - the harmful repair turn;
   - fallback-share confounding of the language − JSON gap;
   - tool obedience.
   Relabel the KPT own-fit and retrieval cells as privileged.
4. **The one cheap, decision-relevant experiment** is Stage C, under a fresh owner-approved time box: ≤3,072
   calls, estimated at under one A100-hour (not measured). If representation differences largely disappear once the feasible-dose
   list is on the first turn, the interface/fallback confound is the paper. If they persist across the two
   models and protocols, propose (do not execute) broader validation.

Nothing here supports clinical claims, causal dose effects, or a general failure of existing agents.
