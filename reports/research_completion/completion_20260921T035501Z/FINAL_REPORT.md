# FINAL_REPORT — research completion phase

Run `completion_20260921T035501Z`, executed 2026-09-21 against
`PROMPT_RESEARCH_COMPLETION.md` (`research_completion_v1`).

## What this phase was asked to do, and what it did

The prompt asked for execution, not another plan: fix the identified statistical and experimental
defects, run whatever fresh measurement was needed to resolve them, correct the manuscript, and
produce a compiled PDF — at zero monetary cost, with no compute ceiling.

The central defect was that every public-environment episode had been run at one fixed environment
seed. Each condition therefore observed a single world per task family, conditions were not paired,
and no interval computed over those episode files described variation across worlds. Several of the
paper's claims rested on exactly such intervals.

**That has been fixed and the affected comparisons re-measured.** The headline conclusions survive.

## Results

### The re-measurement

160 paired BabyAI worlds and 32 paired Crafter worlds, every condition on the same worlds, pairing
complete (160/160, 32/32). Full numbers in `SECTION6_RESULTS.md` and `PAIRED_RESULTS.json`.

| Claim | Before | Now |
| --- | --- | --- |
| Models sit below the BabyAI expert floor | disjoint *unpaired* intervals over 5 worlds | paired **−0.275** [−0.350, −0.200] (Qwen), **−0.275** [−0.350, −0.206] (Llama) over 160 worlds |
| …and below an *unmodified* expert bot too | not measured | paired **−0.106** [−0.194, −0.019] / [−0.175, −0.037] |
| Qwen3.5-9B below the Crafter random-valid floor | asserted from disjoint intervals over runs sharing **no** worlds | paired **−0.038** [−0.070, −0.009] over 32 worlds |
| Swapping the fallback under a model changes little | asserted | all four contrasts cover zero; 145–156 of 160 worlds exactly tied |
| The fallback is decisive when it *is* the policy | asserted | null agent, expert − benchmark = **+0.600** [0.525, 0.675] |

Reproducibility: the expert floor condition was run twice, 4.5 hours apart on different
allocations. **160/160 worlds returned identical progression and identical step counts.**

### What we had to retract

Three claims did not survive, and are withdrawn in the manuscript rather than quietly dropped:

1. **"Live-environment planning corrupted the success verifier and inflated the floor to a spurious
   1.0."** Not reproducible. Re-running the floor with live planning deliberately restored gives
   *exactly* the deep-copy result (0.600 on the same 40 worlds), and direct inspection of the
   instruction objects shows no mutation on any of 40 worlds across 4 task families.
2. **"8 distinct Crafter worlds."** Recovered by clustering trajectory text, but BALROG records
   each observation *after* the step, so the grouping counted post-first-action texts. By the
   recorded seeds the 50-episode floor was **one** world.
3. **"Episode-to-world assignment follows worker completion order."** The environment is built per
   episode from the configured seed; completion order plays no part. The real cause was simply one
   fixed seed.

### What we found that nobody was looking for

**The expert fallback fails 87.4% of the time, and the paper described it wrongly.** Instrumenting
it (which the prompt asked for) shows 7,597 exceptions in 8,693 invocations in the floor run, every
one an `AssertionError: "nothing left to explore"` from `baby_ai_bot.py:543`. The cause is this
project's own modification — `bot.vis_mask[:] = True`, added to make the fallback *stronger* — which
leaves the planner no exploration subgoal. On those 87.4% the fallback silently returned the
benchmark default, so the reported "expert floor" was a mixture, not the expert policy.

Removing the modification eliminates the failures entirely (0 of 11,554) and *lowers* the floor to
0.444: a bot rebuilt at each substitution with no remembered visibility spends its actions
re-exploring. Both variants are now reported, and the models sit below the floor either way.

## Defects fixed

| ID | Defect | Fix | Evidence |
| --- | --- | --- | --- |
| S1 | `kendall_tau_b` mishandled pairs tied in both rankings | delegated to `scipy.stats.kendalltau(variant="b")` | dependents recomputed |
| S2 | cluster bootstrap truncated unequal clusters; `sign(b1)!=sign(b2)` counted tie-vs-nontie as a reversal | cluster sums/counts; strict opposite nonzero signs | qualified flips 115 → 102 |
| S4 | call counts irreconcilable (20,736 vs 6,912 vs 9,642) | `evidence_audit/counts.py` reconciles from journals | 6,912 first actions, 2,730 repairs, 9,642 rows, 0 not saved |
| E1 | episode identity inferred from observation similarity | identity established from environment seeds and verified against the environment | `SEEDING_VERIFICATION.md` |
| E2 | divergence mis-timed by reading post-action observations | replay comparing environment state, pre- and post-action | `ENV_REPLAY.md` checks A, B — 40/40 |
| E3 | no per-episode seeds, no pairing, expert exceptions uninstrumented | seeded, paired, instrumented | `SECTION6_RESULTS.md` |
| E4 | no real environment replay | scripted-tape replay in the real environments | `ENV_REPLAY.md` |
| §7 | guards: `setdefault` could not override an inherited `CUDA_VISIBLE_DEVICES`; a missing policy file passed silently; RSS saw only direct children; `reproduce` ran unsupervised; the "one job at a time" reservation did not exist | all five fixed | `test_guards.py`, `test_reservation.py`, power-checked |
| §7 | replication constants hardcoded (and wrong) | computed from episode records | `test_generated_assets.py` |
| §8 | manuscript asserted withdrawn claims; PDF unbuildable | manuscript revised, PDF compiles | `paper2/main.pdf`, 35 pages |

**71 tests pass.** Where a test guards a specific bug, its power was verified by running it against
the old implementation: the RSS test initially had **no** power (the allocation sat one level too
shallow) and was deepened until the old code failed it.

## The PDF blocker is cleared

The manuscript could not previously be compiled: the conda `texlive-core` in this project ships
pdflatex but an empty macro tree (0 `.sty` files). TeX Live 2025 scheme-small was installed from a
free academic CTAN mirror (`ftp.math.utah.edu`), no account or licence. `paper2/main.pdf` now
builds at **35 pages, 0 errors, 0 undefined citations, 0 undefined references**, and was inspected
page by page — which is how three further defects were caught: a stale figure that still showed the
fixed-seed numbers under a caption describing paired worlds, a float backlog pushing tables past
the bibliography, and an unescaped underscore that had been aborting the build.

## Cost

Zero monetary cost. All compute on the assigned on-premises institutional LSF allocation; inference
served by a local loopback vLLM; weights from the offline cache (`HF_HUB_OFFLINE=1`); no external
service contacted, nothing downloaded but free TeX packages, nothing uploaded. Six GPU jobs of
roughly ten minutes each on one A100, plus CPU floor jobs. Every GPU job passed the fail-closed
gate in `evidence_audit/gpu_release.py` (23 rejection tests); `configs/execution_policy.json`
remains locked, and a test asserts it. `GPU_COST_EVIDENCE.md` records what was verified *and*
states plainly what internal inspection cannot establish.

## Honest status

- The paper's central claims are now supported by evidence that can carry them. They were not
  before.
- Three claims were retracted. One new defect (the 87.4% expert failure) was found and reported
  rather than smoothed over.
- `ENV_REPLAY.md` check C passes but its negative control does not fire, so it establishes "no
  leakage was observed", not "leakage would have been caught". This is stated in the report.
- Published to branch `zt_0921` (commit `f11f7d2`) under separate owner authorization, after the
  work was complete. The retractions and the corrected description of the expert fallback are in
  the pushed manuscript and should be read by an author before submission (`BLOCKERS.md` #2).
