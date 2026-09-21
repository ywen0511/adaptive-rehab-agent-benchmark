# FINAL_REPORT — zero-cost evidence audit and scientific correction

Run `audit_20260920_20260921T022720Z` · plan `completion_v2_20260920` · baseline `936e627` ·
branched from `origin/zt_0917` (`bfb3b3b`, documentation-only divergence).

**Delivery status: `complete`.** Every acceptance gate in Section 7 has an artefact; every issue has
evidence of resolution or a precise account of why it is not identifiable from available evidence.
No claim was rescued by weakening it into vagueness, and no unrun experiment was reported as run.

---

## 1. Which headlines survived, changed, were withdrawn, or remain unverifiable?

| Claim | Old | New | Status |
| --- | --- | --- | --- |
| Fallback choice can reverse model rankings | "37% of pairs invertible" | 284/2,592 contrasts (11.0%) change order; 115 (4.4%) with paired-bootstrap sign agreement ≥95%; 0/864 under the enum-constrained interface | **withdrawn and replaced** |
| Model-attributable score beats the raw score at recovering the substitution-free ranking | tau 0.107 → 0.179 "under every default" | 4/16 cells exclude zero; 6/16 point the other way; the featured cell spans zero | **withdrawn** |
| Model-attributable score is invariant to the fallback | "moves by 0.0e+00 while measured moves 494x" | arithmetically reproduced, but it is an implementation property of rescoring stored outputs | **qualified** |
| MAS measures the model's own decision quality | presented as model ability | conditional mean on a model-selected subset; Phi-4 0/64 valid → NA, Llama 3/64, Qwen3.5-9B 9/64 | **qualified; ranking use withdrawn** |
| Scale of E1 evidence | "82,944 scored decisions" | 64 records, 16 patients, 20,736 distinct model calls; remainder is counterfactual rescoring | **withdrawn as stated** |
| Mixture identification | 8.7e-19 | independently reproduced at 8.7e-19, and **extended** to a three-source identity covering repair | **supported, strengthened** |
| BabyAI null-agent floor exceeds every model | 0.600, CI [0.535, 0.670] over 200 episodes | 3 of 5 task families; effective n = 5; the fallback is **privileged** (given the visibility map) | **qualified; interval withdrawn** |
| Qwen3.5-9B scores below the Crafter floor with disjoint intervals | 0.073 vs 0.130 [0.123, 0.135] | world-level floor 0.097 ± 0.018 over 8 worlds, 43/50 episodes sharing one; comparison unpaired; intervals overlap | **withdrawn** |
| Crafter random-valid fallback scores non-zero with no model | 0.130 | 0.097 ± 0.018 at the world level; **no privilege involved** | **supported, restated** |
| Telescoping identity | realized-return form | restated in expectation via the tower property; realized form valid only under deterministic transitions | **corrected** |

## 2. Does actual-default paired analysis support rank reversals?

Yes, at a smaller and better-defined rate than claimed. Holding the panel and stored outputs fixed
and scoring each implemented fallback: **284 of 2,592 contrasts (11.0%)** change a pair's order, and
**115 (4.4%)** have a paired patient-cluster bootstrap disagreeing in sign in ≥95% of replicates.
By interface: `nolist_free` 208/864, `list_free` 76/864, **`list_enum` 0/864**. The last is the
mechanism's own negative control: where the valid rate is one, no substitution occurs and no order
changes. Contrasts overlap in models, records and patients and are not independent replications.

## 3. What does valid-only regret measure, and what can it not identify?

It measures `E[L | valid]`: the model's decision quality **on the records it chose to answer**. It
cannot identify ability on records where the model produced nothing parseable, and it is not
comparable across models without coverage. Coverage in the no-list/direct/JSON cell ranges from
**0/64** (Phi-4 — no score exists, reported NA) through **3/64** (Llama-3.1-8B) to 55/64
(Qwen3-14B). The two models that looked strongest on this statistic are scored on three and nine
records. A constructed panel in the regression suite shows a model valid only on easy records
posting a better conditional mean while being worse on the full panel.

## 4. What explains, or prevents explaining, zero-substitution score differences?

**Explained.** In all ten paired Crafter episodes the first divergence is at **step 0**; in nine the
same action yields a different observation, and in **zero** does an identical observation yield a
different action — the signature decoding nondeterminism would leave is absent. World hashes recur
across conditions at different run indices. The cause is that **episode-to-world assignment is not
pinned**: BALROG evaluates with eight parallel workers and worlds are consumed in completion order.
Consequence: public-environment conditions are **unpaired**. The earlier serving-nondeterminism
hypothesis is not supported for Crafter.

## 5. What can be independently reproduced with currently available artifacts?

- **Executed-action source accounting**, recomputed from raw components without the production
  scorer: two-source identity 8.67e-19, three-source identity 8.67e-19, source labels agreeing
  1.000, and measured regret matching the production summary to **0.0** across 1,296 cells.
- **Raw replay**: 6,912 first actions re-parsed from the nine journals, **0 mismatches**, validity
  and taxonomy agreement 1.000. This also quantifies the parser's role: **660 of 1,365 invalid first
  actions (48.4%)** are the harness's own category `format:code_fence_wrapped_valid_action` — a
  feasible action discarded by the parser.
- **A CPU-only entry point** (`python -m evidence_audit.reproduce`) that runs the full analysis path
  from outside the repository, with a synthetic fixture whose outputs are labelled software
  validation rather than findings.
- Not reproducible from aggregates alone: patient-level intervals, conditional means and raw replay
  all required the journals.

## 6. Is a narrower paper defensible, and what single experiment would add most value?

**Yes.** The defensible paper is: the executed policy is a mixture; the decomposition is exactly
identified and independently verified, including a three-source form for repair; fallback choice
demonstrably reverses real model orderings at a measured rate with an internal negative control;
the parser alone decides whether nearly half of a model's rejected actions count; and a no-model
fallback lands in the same range as real models on two public environments. What must go is the
estimator-superiority claim, the 37% figure, and every public-environment interval computed over
repeated episodes.

**The single most valuable next experiment: per-episode seeding with paired condition assignment in
the public environments.** Every public-environment interval currently rests on 5 (BabyAI) or 8
(Crafter) distinct configurations. Until that is fixed, more episodes add no information — which
the 200-episode scale-up demonstrated at some expense. It is proposed, not run.

## 7. What changed, failed, or remained blocked? What resources were used?

Changed: the rank-reversal analysis, the agreement statistic, the coverage reporting, the scale
claim, the telescoping appendix, the public-environment replication unit, and the labelling of the
expert fallback as privileged. Three regression tests failed on first authoring and were fixed as
**test** defects (a fixture with zero bootstrap variance twice, and a path collision); none was
resolved by weakening an assertion. Blocked: the frequency of the expert fallback's exception path
(I11), not identifiable from saved evidence.

| Resource | Used | Limit |
| --- | --- | --- |
| CPU jobs | 7 | 1 concurrent |
| Cumulative CPU | ~46 s | no fixed cap; per job 20 min |
| Peak job memory | 0.175 GiB | 2 GiB default |
| **GPU hours** | **0.0** | 4.0 conditional |
| **Live model calls** | **0** | 4,096 conditional |
| **Monetary cost** | **$0.00** | $0 |

Section 5 C3 was **not needed**: both candidate questions were answered on CPU. The global
execution policy remained fail-closed and no guard was modified or bypassed.

## 8. What stayed local, what was already remote, what was newly published?

All restricted material — journals, per-record patient-derived CSVs, raw replies and prompts —
stayed in `outputs/evidence_audit/<run_id>/` and private staging, and is referenced in the
reviewable report by repository-relative path and hash only. The reviewable report contains
aggregates, counts and hashes. Publication of new results is **not** authorised by this plan;
delivery is local, on branch `audit_20260920_20260921T022720Z`, with a reviewable diff prepared.
Remote publication is **pending** a separately applicable owner authorisation.

---

## Recommendation

The corrected manuscript is defensible and materially stronger than the reviewed version, because
its central claims now rest on direct measurement with stated denominators and an internal negative
control rather than on an idealised threshold and uncertainty-free point estimates. It is **not**
submission-ready: the public-environment arm needs per-episode seeding before any interval there
can carry weight, and that is new experimental work requiring separate authorisation.
