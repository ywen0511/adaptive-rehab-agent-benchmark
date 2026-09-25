# Claim review: receiving-side corrections

This is a review of delivered evidence, not a new experiment. Input commits and
digests are in PLAN.md and RECEIVING_CHECK.json. The original paper_v4 is unchanged.
All changes below are in the separate paper_v5_candidate and its reproducible patch.

| Issue | Evidence and correction | Remaining limit |
| --- | --- | --- |
| Model-call denominator | fixed_acceptance.json gives 6,912 first attempts + 2,730 conditional repairs = 9,642 journal rows. The 82,944 scored rows reuse outputs; the earlier 20,736-call claim is removed. | This counts the fixed-history panel, not all E1/E2 inference; journals are not delivered. |
| Maximum default-policy spread | All 36 figure coordinates match hash-bound closed_loop_summary.csv. Maximum unrounded ratio is 480.79856175755094, displayed 480.8x, not 482x from rounded cells. | Summary arithmetic, not raw closed-loop replay. |
| Closed-loop pairing | Same initial patients, seeds, template and decoder do not imply identical later states, requests or replies. Captions and prose now distinguish closed-loop runs from fixed-output rescoring. | Original figure bytes retain their historical short annotation; the caption clarifies its template-level meaning. |
| Attribution permissions | Logs identify who supplied an action, not its regret. The loss decomposition requires exact or appropriately validated per-step L. | Public environments lack that oracle; report action sources, not identified model-attributable regret there. |
| Theory scope | History/time-augmented state, stochastic defaults, no-repair two-source case, three-source repair accounting and undefined empty conditional means are explicit. | Accounting does not establish causal intrinsic model competence or a better ranking. |
| Fixed-history default column | The displayed floor is the all-state mean; it is not the failure-conditioned component of the identity. Header/caption now say so. | No receiving-side recomputation of conditional components without records/metric rows. |
| Joint interface intervention | Feasible-action list plus enum-constrained decoding yields full validity in this panel. | Cannot attribute that effect to listing alone. |
| Rank stability scope | 0.23148 vs 0.19048 are the direct-agent/JSON six-default-pair means. Across four agent/view cells, exploratory 24-pair means are 0.39468 vs 0.49206. | Neither permits a global claim that the conditional score is always less/more stable. Historical statistic is tau-a-like, not corrected tau-b. |
| Corrected rank results | Existing result files contain 284/2,592 observed and 102/2,592 uncertainty-qualified flips; 2/16 agreement differences exclude zero and 6/16 point the other way. | Arithmetic checked, bootstrap not rerun here. Shared patients/models are not independent contrasts. |
| Parser example | Closed-loop regret and fixed-history parser-rescoring regret were mixed. The fixed-history example is about 0.01 to 5.64 in 1e-3 units. | No fabricated cross-panel fold improvement. |
| Public floor comparisons | BabyAI shipped-default floor is 0.013, not zero; the retained expert floor is 0.613, not the superseded 0.600 aggregate. Expert is privileged. | Comparator strength is not an equal-information model result. |
| Public figure vs tables | Existing Figure 2 sidecar uses two model realizations per world; table/contrast rows use other recorded aggregation paths. Figure enlarged without regenerating data; caption discloses scope. | Need full panels and generator lineage for raw-to-asset acceptance. No inference from visual CI overlap. |
| Noise and CI scope | Observed 0.20 run-order range is not a significance threshold. World resampling does not automatically capture shared model-run variation. | Population-of-runs calibration remains unresolved; no new estimand chosen. |
| Harness catalog | 13/20 empty commit fields; seven abbreviated pins. Two rows say invalid output cannot occur and one is artifact scoring. Removed all-20-pinned/all-20-substitution and prevalence claims. | Historical verification labels retained as annotations, not a completed source audit. |
| No-model comparator vs fallback | GLAM random and NetPlay handcrafted scores do not by themselves measure the deployed failure branch. | Source-level linkage would be required for a fallback-floor claim. |
| Reproducibility/public release | Producer replay receipts and receiving checks are separated. No public release or independent full raw replay is claimed. | Original runtime untracked state, incomplete public request/batch records and historical cost remain unresolved. |

## What was deliberately not changed

All original numerical macro files, numerical table rows, figures and bibliography
were preserved. No new data, reward, simulator mechanism, cohort, endpoint, model
run or uncertainty estimator was introduced. The candidate is an internal review
draft, not a submission-ready paper or a replacement for the delivered manuscript.

Historical asset generators were not rewritten. Some generate the old captions or
rounded display statistic. The reviewed source patch is therefore an explicit
post-generation editorial delta. Do not run an old finalizer over it and assume the
corrections survive; future generator maintenance needs separate regression checks.
