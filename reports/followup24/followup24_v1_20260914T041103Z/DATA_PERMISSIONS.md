# Data and information permissions audit (followup24_v1)

Scope: GM full-study v1 evidence (`atlas_build_1f070f`, `context_build_0be287`, primary evaluation runs) and the
new follow-up code. Counts come from `stageA/stageA_audit.json` and the real call logs, not from unit fixtures.
Restricted inputs: pseudonymous patient IDs and timestamps from
`adaptive-rehab-research/adaptive-rehab-inputs@ba9e1b0b…`. No patient rows, parameters or plans were sent to any
external chat or service. The follow-up made no model calls.

## 1. Preprocessing input sources (v1, unchanged simulator design)

| Input | Source actually used | Assessment |
| --- | --- | --- |
| Episode parameters `b, D, kappa, tau` (+ global `sigma, q`) | Stage-33 `descriptive_all` all-data atlas fit, seed 101 | All-data fits, including outcomes later treated as "test". Simulated outcomes are model-conditional, not real treatment outcomes. Not patient-heldout. |
| Visit gaps | Recorded Stage-34 schedules, first 16 visits | Fixed design; not agent-visible beyond elapsed gaps. |
| Dose grids | Per task, quantiles of Stage-34 `frozen_split == "train"` doses from **all patients**, including v1 test patients and test tasks | Label honestly: historical temporal-training doses, not policy-training-partition-only preprocessing. Part of the fixed simulator design and preserved unchanged by this follow-up. |
| Budgets | Training median units × horizon from the same temporal-training doses | Same caveat as the grids. |
| Policy splits | Hash-based: 20% test patients, 4/20 test tasks; training pool 6,351 episodes (581 validation); KPT = 1,000 non-validation training-pool episodes with fresh seeds | Outcome-blind, deterministic; verified by recomputation of all expected cells. |
| Heuristic threshold (0.759) | Median uniform-rollout outcome on **all** 6,351 training-pool episodes (including 581 validation and the 1,000 KPT test episodes), training seed 10000 | Minor: KPT test episodes contribute simulated training-seed outcomes to one scalar. |
| Gap distribution for planners | Training-pool gaps (including validation and KPT episodes) | Schedule information from KPT episodes is "known" by the KPT design; validation inclusion is a protocol deviation. |
| Vector RL | Trained on non-validation training-pool episodes (includes KPT episodes by design) with seeds >= 10000; selected on validation | Consistent with the stated KPT design. |

## 2. Finite priors (v1 `priors.build_priors` / `context_for`)

- Pool membership is `pool == "train"` and **includes the 581 validation episodes**. Among k-medoid candidates:
  2/32 (global), 51/512 (task-level) and 36/496 (31-candidate task-level) are validation episodes. This is not
  test-outcome leakage (validation episodes are not test episodes). It violates the separation between training
  and validation.
- **Current-episode truth injection:** every one of the 1,000 KPT episodes receives its own true simulator
  parameters as candidate 32 (`+own_fit`, weight 1/32). Affected cells: `m1_mpc`, `llm_pure_icl` and `llm_tool`
  on KPT, all seeds and both views. Additionally, 78 of the 496 task31 candidates are themselves KPT test
  episodes, so those 78 episodes see their own truth twice. The published "M1-MPC KPT" and "LLM tool/in-context
  KPT" numbers are therefore privileged/idealized comparisons, not ordinary-agent results.
- New-task splits use the global prior. 25/32 global candidates come from patients who also appear as NT test
  patients (on other tasks). Patient identity is known by the NT design, but the prior carries those patients'
  other-task fitted parameters. This is disclosed, not corrected in v1.
- New-patient (NP) and NPNT candidates never come from test patients (0 non-training-pool candidates).

## 3. Retrieval corpus and self-retrieval (v1 `Retriever`)

- The corpus has 31,755 cases = 6,351 training-pool episodes × 5 behavior policies at training seed 10000. It
  includes all 581 validation episodes and all 1,000 KPT test episodes. It contains no NP/NT/NPNT test episode.
- `Retriever.query()` takes no exclusion key. A unit probe against the historical module confirms that it
  returns the current episode (`test_historical_retriever_has_no_self_exclusion_probe`, passed).
- **Actual frequency in real logs (main run, 3 seeds × 2 views):** 2,457 of 96,000 KPT retrieval queries
  (2.56%) included the evaluated episode's own training-seed trajectory (2,457 cases out of 384,000 retrieved).
  1,530 of 121,920 NT queries (1.25%) retrieved 1,575 cases from the same patient's other-task episodes.
  NP and NPNT queries had 0 self and 0 same-patient cases. The no-repair ablation has the same retrieval code path;
  its counts are in `stageA/stageA_audit.json`.
- Affected cells: `llm_retrieval` on KPT (self) and NT (same patient). The retrieved case shows simulated doses
  and outcomes generated with the episode's true parameters, which is privileged information.

## 4. Follow-up corrections (new code in `followup24/permissions.py`; v1 evidence untouched)

1. New priors and corpora use `pool == "train" AND NOT validation`. The implemented rule is stricter still:
   it also excludes every episode of the evaluated (selected) patients, so neither current-episode nor
   same-patient truth can enter a candidate. `assert_no_truth` checks this for every evaluated episode.
2. There is no `+own_fit` candidate in the ordinary condition. v1 `+own_fit` numbers stay labeled as a
   historical privileged comparison.
3. `ExcludingRetriever.query(..., exclude_episode_key=, exclude_patient=)` requires a trusted runner-supplied
   exclusion and enforces both episode and same-patient exclusion. The identity is never rendered to the agent
   (tested). No new retrieval LLM matrix was run.
4. Original temporal splits, v1 grids, budgets and gaps are preserved and labeled as above. A patient-independent
   refitted simulator or a new-grid benchmark is outside this follow-up.

Tests covering these rules are listed in `TEST_REPORT.md`.
