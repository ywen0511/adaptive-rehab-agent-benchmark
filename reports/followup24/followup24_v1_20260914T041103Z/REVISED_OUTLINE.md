# Revised manuscript outline (after followup24_v1; not a submission)

The existing paper snapshot in `gm_fullstudy_zt_0913/paper/` is kept intact. This outline marks which claims
the audited evidence supports. Every section must carry its limits:

- all-data fitted atlas (model-conditional simulated outcomes, not real treatment outcomes);
- historical temporal-training dose grids;
- hash splits on a single all-data fit;
- exploratory post-hoc follow-up analyses.

No clinical, causal-dose or "existing agents fail" claims.

1. **Introduction and scope.** A controlled same-model structured-JSON versus controlled-English comparison in
   a transparent, model-conditional dose-allocation simulator. State the small absolute headroom up front:
   mean uniform regret 0.92 ×10⁻³ reps/s.
2. **Simulator and task (owner's M1).** Open-loop solvability with known parameters; unchanged grids, budgets
   and gaps, labeled honestly (see `DATA_PERMISSIONS.md`).
3. **Evidence audit (new).** Full raw-row reconstruction; three-segment code provenance; the CPython 3.12
   float-sum portability note; expected-matrix coverage; patient/episode/rollout counts.
4. **Why classical planning wins (new; exploratory follow-up).**
   - Fixed-prior allocation removes about 96% of uniform-to-oracle regret.
   - Posterior feedback changes no decision in 240 patients (gain exactly 0).
   - Frame the task as prior-plus-allocation, **not** parameter learning.
5. **LLM agents (v1, verified).**
   - Absolute regret 14–45 ×10⁻³ for the direct/in-context/retrieval agents.
   - First-attempt failure taxonomy: JSON mostly off-grid; language mostly budget/future-minimum.
   - Token totals including repair.
6. **Action-interface confounding (central, partly open).**
   - The language − JSON gaps are large but coexist with very different repair/fallback shares.
   - The repair turn is harmful relative to the uniform fallback.
   - Tool obedience (100% / 92%) explains the tool agent.
   - Present these as confounded closed-loop system results. The normalized-interface test (Stage C) is
     pending and must be reported as not yet run.
7. **Information-permission corrections.**
   - v1 KPT own-fit and self/same-patient retrieval cells are relabeled as privileged comparisons.
   - Corrected rules for future runs.
8. **Limitations.** Single all-data atlas; one model family actually evaluated (Qwen3-8B); four held-out tasks;
   constrained-decoding ablation partial; sensitivity runs reported-only.
9. **Appendix.** Robustness tables (reported-only); the prediction track kept separate (prediction does not
   establish decision transfer).
