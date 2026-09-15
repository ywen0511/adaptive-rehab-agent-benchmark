# Next-agent handoff (after Stage C/D)

- **Evidence:** everything is local under `outputs/runs/followup24_v1_20260915T015604Z/` (restricted) and
  `reports/followup24/followup24_v1_20260915T015604Z/`. The code in `followup24/` is untracked. Nothing is
  published.
- **Resume or reuse.** Journals refuse changed identity, plan or limits. A new experiment needs a new run ID, a new
  freeze and a new authority record. Do not reuse this run's budget. Stage C and D journals are complete.
- **Done in this continuation:**
  - the second model (Llama-3.1-8B, license verified);
  - repair versus fallback, estimated in exploratory amendment 01 (no-list first turn).
- **Open scientific items:**
  1. The representation effect is model-dependent: the closed-loop sign flips between models. Validating the small
     per-decision English penalty needs more patients, seeds and model families (propose only).
  2. Stage D is one seed with 32 patients; Llama JSON has a heavy tail of high-regret episodes.
  3. Amendment 01 is post hoc: treat its results as exploratory.
- **Cautions:**
  - Feasible lists include binary floating-point artifacts, as in the v1 repair text.
  - Run replays with the GPU interpreter (CPython 3.12) for hash consistency.
  - Tool agents copy the planner, so their results measure obedience, not representation.
