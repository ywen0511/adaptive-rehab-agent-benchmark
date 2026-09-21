# CLAIM_AUDIT — reviewed claim to evidence to corrected status

Run `audit_20260920_20260921T022720Z`. Baseline `936e627`. Status is one of
**supported**, **qualified**, **withdrawn**, **unresolved**, **not checked**.
Old numbers are retained here rather than erased from the record.

---

## C1. "For 37% of model pairs the critical default lies inside the range spanned by ordinary defaults"

*Location:* `paper2/sec_intro.tex`, `main.tex` §results, macro `\InvertiblePct`;
produced by the inversion block in `harness_attr/score.py`, `rank_inversion.csv`.

*Evidence found:* The affine threshold of the reviewed Proposition 3 is defined in terms of the
default's conditional regret **on the states where the model failed to parse**. The implementation
compares that threshold against a range built from `harness_floor_regret`, which
`fixed_summary` computes at line 196 as `mean(default_conditional_regret)` over **all** panel
states. `floor_invalid`, the failure-state quantity, is computed separately and used only for the
identity check. The threshold and the range are therefore in different conditionings, and the
resulting proportion is not interpretable. The formula additionally assumes a single admissible
policy realising a constant loss on **both** models' failure subsets, which is not established.

*Correction:* Retired and replaced, not re-derived. `evidence_audit/rank_flips.py` holds the state
panel and the stored model outputs fixed and scores every **actually implemented** default:
`R_i(d) = mean_r[ valid·L^model + (1-valid)·L^def_d ]`. Order changes are then counted directly.

*New result (different denominator, stated explicitly):* of **2,592** contrasts
(12 condition/agent/view cells x 6 default pairs x 36 model pairs), **284 (11.0%)** show an
observed order change and **115 (4.4%)** have a paired cluster bootstrap that disagrees in sign in
at least 95% of replicates. 35 of 36 model pairs flip in at least one cell. **Rows overlap and are
not independent replications.** By interface: `list_enum` **0/864** flips (the valid rate is one,
so no substitution occurs — an internal negative control), `list_free` 76/864, `nolist_free`
208/864.

*Status:* **withdrawn and replaced.** The 37% figure is retired; the new proportion has its own
clearly defined denominator and is not substituted for the old one.

---

## C2. "The model-attributable score is more informative than the raw measured score" (ranking recovery)

*Location:* `sec_intro.tex`, results §"Does it beat what benchmarks report today?",
`tables/ranking_recovery.tex`, macros `\RecoveryAttr`, `\RecoveryRawBest`, `\RecoveryRawWorst`.
Reviewed claim: tau 0.107 → 0.179 under every default, "our estimator dominates".

*Evidence found:* The reviewed analysis reported point estimates with **no uncertainty**, used a
tau without explicit tie handling, and treated the enum-constrained interface as the target of
recovery. Recomputed with tie-aware Kendall tau-b and a 2,000-replicate paired cluster bootstrap
that preserves model alignment: of **16** (agent, view, default) cells, only **4** have a
difference interval excluding zero — all in `m1_tool/english`. In **6** cells the point difference
is **negative** (valid-only agrees *worse*). In the featured `direct/json` cell the differences are
+0.073 to +0.468 with intervals such as [-0.149, +0.291] and [-0.253, +0.515], **all spanning
zero**.

*Status:* **withdrawn.** The superiority claim is not established by this evidence. The statistic is
renamed **cross-interface rank agreement**; the enum-constrained ranking is a different interface,
not ground truth for the unconstrained policy.

---

## C3. "The model-attributable score is invariant to the default (moves by 0.0e+00 while measured moves 494x)"

*Evidence found:* Arithmetically correct and reproducible, but it is an **implementation property**:
the same stored outputs are rescored under different defaults, so the valid-only mean cannot move.
It is not evidence of unbiasedness, of fair ranking, or of anything about closed loops.

*Status:* **qualified.** Retained as an implementation check, relabelled as such, with the
closed-loop non-invariance (already measured: attributable tau 0.19 vs measured 0.23) kept adjacent.

---

## C4. "MAS / model-attributable score" as a measure of the model's own decision quality

*Evidence found:* It is `E[L | valid]`, a conditional mean over a subset **each model selects for
itself**. Coverage in `nolist_free/direct/json`: Phi-4 **0/64** valid (score correctly **NA**, not a
perfect 0), Llama-3.1-8B **3/64** (4.7%), Qwen3.5-9B **9/64** (14.1%), up to Qwen3-14B 55/64
(85.9%). The two models that appeared strongest on this statistic are scored on **three** and
**nine** records respectively. A model valid only on easy records obtains a favourable conditional
score without superior full-panel performance.

*Status:* **qualified, with the ranking interpretation withdrawn.** Renamed `valid_only_regret`.
Reported only with coverage, and never as an estimate of intrinsic ability.

---

## C5. "82,944 scored decisions" as the scale of E1 evidence

*Evidence found:* 82,944 = 9 models x 3 conditions x 3 protocols x 4 defaults x 64 records x
2 agents x 2 views. Distinct first model calls are **20,736**; the default and protocol axes are
counterfactual rescoring of the same stored outputs. The panel is **64 records from 16 patients**
(closed loop: 32 patients).

*Status:* **withdrawn as stated.** Replaced by explicit reporting of records, patients, distinct
model calls and counterfactual reuse as separate quantities.

---

## C6. Mixture identification verified at 8.7e-19

*Evidence found:* The identity check in `fixed_summary` correctly uses `floor_invalid`, the
failure-state conditional mean, and the two-source decomposition applies to the no-repair protocol
it is computed on. Independent recomputation pending in B3.

*Status:* **supported so far**, pending the independent replay in B3.

---

## C7. Telescoping appendix

*Location:* `paper2/main.tex`, Appendix "Telescoping the per-step attribution".

*Evidence found:* As written the derivation telescopes a **realized** return difference. In a
stochastic MDP the per-step optimal action gaps sum to **expected** regret under an
expectation/martingale argument; a sampled temporal-difference residual is not automatically a
nonnegative action gap.

*Status:* **unresolved pending correction in Phase D** — the statement will be restricted to the
expectation form, or to the deterministic-transition setting of the E1 model where it holds as
written. Tracked as I6.

---

## C8. Public-environment findings (null-agent floors, Crafter below-floor result)

*Status:* **not checked in this section**; handled in Phase C (`PUBLIC_ENV_AUDIT.md`). The
zero-substitution discrepancy (I7) and the expert-privilege question (I8) are open there.
