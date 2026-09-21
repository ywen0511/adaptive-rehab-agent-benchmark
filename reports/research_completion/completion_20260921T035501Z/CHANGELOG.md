# CHANGELOG — completion_20260921T035501Z

Every change made in this phase, in the order the prompt lists them. "Withdrawn" means a claim this
project previously made that the evidence does not support.

## Statistics

- `evidence_audit/selection.py` — `kendall_tau_b` delegated to `scipy.stats.kendalltau(variant="b")`.
  The previous implementation double-counted pairs tied in both rankings (0.667 vs 1.0 on an
  identical-with-tie case; 0.0 vs NaN on a constant). All dependents recomputed.
- `evidence_audit/selection.py` — cluster bootstrap no longer truncates to the smallest cluster; it
  concatenates the drawn clusters' members, so records are not silently dropped.
- `evidence_audit/rank_flips.py` — reversal rule changed from `sign(b1) != sign(b2)` (which counted
  tie-vs-nontie as a reversal) to strictly opposite nonzero signs under a 1e-10 tolerance. Emits
  `bootstrap_strict_reversal_rate`, `bootstrap_tied_replicates`, `bootstrap_effective_replicates`.
  Qualified flips 115 → 102.
- `evidence_audit/counts.py` (new) — reconciles the call ledger from the journals: 6,912 first
  actions, 2,730 repairs, 9,642 rows, 0 not saved. **Withdrawn:** the "20,736 first calls" figure,
  which multiplied 6,912 by three protocols.

## Experiments

- `harness_attr/balrog_patch.py` — per-episode seeding. Episode seed =
  SHA-256(base, env, task, episode index, replicate), independent of worker and wall clock, so
  episode *i* is the same world in every condition.
- `harness_attr/balrog_patch.py` — expert fallback instrumented: per-episode invocation count,
  exception count and sanitised exception types, merged into the episode JSON after the evaluator
  writes it.
- `harness_attr/balrog_patch.py` — exception *types* changed from a cumulative dict to a per-episode
  delta (they had been over-counting by the running total).
- `harness_attr/balrog_patch.py` — two deliberate controls added, both off by default and both
  tagging their own output directories: `HA_EXPERT_LIVE_PLANNING` (pre-fix planner) and
  `HA_EXPERT_VIS_MASK` (unmodified bot).
- `harness_attr/balrog_patch.py` — **withdrawn** docstring claim that live-environment planning
  corrupts the success verifier. Not reproducible; see below.
- `harness_attr/ops/balrog_job.sh`, `balrog_floor_job.sh` — seed base and controls plumbed through;
  result directories tagged so seeded runs can never pool with fixed-seed runs.
- `harness_attr/ops/submit_seeded.sh`, `submit_floor_seeded.sh` (new) — submission gated on the
  release gate's output.
- `evidence_audit/verify_seeding.py` (new) — four checks against the environment, not against our
  own logs: recorded seed equals the specified hash (120/120); episode *i* is the same world in all
  conditions (40/40); rebuilding the env at the recorded seed reproduces the recorded mission
  (40/40); all worlds distinct (0 duplicates).
- `evidence_audit/env_replay.py` (new) — scripted-tape replay through the real environments.
  Unused-fallback invariance 40/40; divergence timing (pre-action state identical at the substituted
  step) 40/40; expert probe is a no-op 40/40; negative control **does not fire**, and that is
  reported.
- `evidence_audit/paired_analysis.py` (new) — paired bootstrap over world identities. Fixed a key
  collision where the 8-episode pilot silently replaced the 32-episode run (floor comparisons were
  landing on 40 worlds instead of 160).

## Measurement

- 160 paired BabyAI worlds, 32 paired Crafter worlds; Qwen3.5-9B and Llama-3.1-8B; policies
  benchmark / random-valid / sticky / expert. Pairing complete in every condition.
- Reproducibility: expert floor run twice 4.5 h apart — 160/160 identical progression and steps.
- **New finding:** the expert fallback raises on 87.4% of its 8,693 invocations
  (`AssertionError: "nothing left to explore"`), caused by this project's own `bot.vis_mask[:] = True`.
  On those invocations it silently returned the benchmark default, so the reported expert floor was a
  mixture. Without the modification: 0 exceptions in 11,554, floor 0.444 instead of 0.613.

## Release control

- `evidence_audit/gpu_release.py` + 23 rejection tests (new) — fail-closed scoped release: eligible
  models and environments, host allowlist, loopback-only endpoints, cost evidence, offline weights,
  and a check that the global execution policy is still locked.
- `evidence_audit/request_release.py` (new) — builds and gates the requests; writes `RELEASES.json`
  and the submission queue only if every request is granted.

## Guards

- `guards.apply_single_thread` — `CUDA_VISIBLE_DEVICES` is now **assigned**, not `setdefault`; the
  old form could not override the value an LSF GPU job exports to its children.
- `guards.assert_cpu_only` — a missing or unreadable policy file is now refused. Previously the
  check ran only when a path was supplied *and* the file existed, so it passed unconditionally when
  the policy went missing.
- `guards._rss_gib_tree` — walks the full descendant set instead of `ps --ppid` (direct children
  only), which missed the memory of any worker that forks its own pool.
- `guards.reservation` (new) — the documented "one compute job at a time" limit now exists, as an
  flock that persists across processes and sessions and is released by the kernel if the holder dies.
- `guards.supervise` (new) — in-process entry points get the same time cap, memory cap, reservation
  and ledger record as subprocess jobs. `reproduce.py` had been running with none of them.

## Assets and manuscript

- `evidence_audit/corrected_assets.py` — replication constants are **computed** from the episode
  records instead of hardcoded. The hardcoded values were wrong: the Crafter floor was one world,
  not eight. **Withdrawn:** `CrafterDistinct=8`, `CrafterMaxRepeat=43`, and the world-level mean
  ± SEM derived from that grouping.
- `evidence_audit/paper_assets.py`, `evidence_audit/figures_paired.py` (new) — paired macros,
  tables and the headline figure, all generated from the episode records.
- `harness_attr/paper.py` — generated table cells are LaTeX-escaped. An unescaped `_` in `m1_tool`
  had been aborting the PDF build.
- `paper2/` — abstract, introduction, method, results, limitations and reproducibility sections
  revised; the superseded `tables/crafter.tex` replaced by a pointer; `tables/balrog_floor.tex`
  retired from the build (its random-valid floor of 0.000 is an artefact of a single world);
  `mathtools` and `placeins` added; float parameters relaxed.
- `paper2/main.pdf` — builds at 35 pages, 0 errors, 0 undefined citations, 0 undefined references.
  Previously unbuildable.

## Environment

- TeX Live 2025 (scheme-small) installed to `/data/rtxw01/nbak/robot_intel/kztrgg/texlive2025` from
  a free academic CTAN mirror. The conda `texlive-core` ships pdflatex but zero `.sty` files.
- PyMuPDF installed into the analysis env for page-by-page visual QA.

## Tests

71 passing. New: `test_gpu_release.py` (23), `test_guards.py` (17), `test_reservation.py` (9),
`test_generated_assets.py` (7). Where a test guards a specific bug its power was verified against
the old implementation — the RSS test initially had none and was deepened until the old code failed.
