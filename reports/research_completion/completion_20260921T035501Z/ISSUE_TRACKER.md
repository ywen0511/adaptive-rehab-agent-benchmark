# ISSUE_TRACKER — completion_20260921T035501Z

Status: **closed** = fixed and evidenced · **closed (withdrawn)** = claim retracted ·
**open** = needs a human · **accepted** = known limit, documented, not fixable here.

| # | Prompt | Issue | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | S1 | `kendall_tau_b` mishandles pairs tied in both rankings | closed | scipy delegation; dependents recomputed |
| 2 | S2 | cluster bootstrap truncates unequal clusters | closed | sums/counts resampling |
| 3 | S2 | `sign(b1)!=sign(b2)` counts tie-vs-nontie as a reversal | closed | strict opposite signs; flips 115→102 |
| 4 | S3 | estimands/permissions must be explicit in the propositions, not only the limitations | closed | method and limitations revised |
| 5 | S4 | 20,736 vs 6,912 vs 9,642 irreconcilable | closed (withdrawn) | `counts.py`: 6,912 / 2,730 / 9,642 / 0 |
| 6 | E1 | episode identity inferred from observation similarity | closed | `SEEDING_VERIFICATION.md`, 4 checks |
| 7 | E1 | "8 distinct Crafter worlds" | closed (withdrawn) | seeds say 1 world; grouping used post-action text |
| 8 | E1 | "worker completion order" assignment mechanism | closed (withdrawn) | env built per episode from the configured seed |
| 9 | E2 | divergence mis-diagnosed from post-action observations | closed | `ENV_REPLAY.md` check B, 40/40 |
| 10 | E3 | no per-episode seeds | closed | 160 + 32 distinct paired worlds |
| 11 | E3 | conditions not paired | closed | 160/160 and 32/32 |
| 12 | E3 | expert exceptions not instrumented | closed | 7,597/8,693 — and it mattered |
| 13 | E4 | no real environment replay | closed | `ENV_REPLAY.md` checks A–D |
| 14 | E4 | "live planning corrupts the verifier" | closed (withdrawn) | identical floor with the pre-fix planner restored |
| 15 | §6 | paired public-environment re-measurement | closed | `SECTION6_RESULTS.md` |
| 16 | §7 | `setdefault` cannot override inherited `CUDA_VISIBLE_DEVICES` | closed | `test_guards.py`, power-checked |
| 17 | §7 | missing policy file passes silently | closed | `test_guards.py` |
| 18 | §7 | RSS misses non-direct descendants | closed | deepened test; old code fails it |
| 19 | §7 | `reproduce` unsupervised | closed | `guards.supervise` + ledger |
| 20 | §7 | reservation not persisted (never existed) | closed | flock, survives holder death |
| 21 | §7 | replication constants hardcoded and wrong | closed | computed; `test_generated_assets.py` |
| 22 | §7 | no generated-asset consistency test | closed | drift fails the build (verified) |
| 23 | §8 | manuscript asserts withdrawn claims | closed | abstract, intro, method, results, limitations, reproducibility |
| 24 | §8 | stale `tables/crafter.tex`, figure caption | closed | replaced by generated paired versions |
| 25 | §8 | headline figure drawn from fixed-seed data under a paired caption | closed | `figures_paired.py`; caught in visual QA |
| 26 | §8 | PDF unbuildable | closed | TeX Live 2025 from a free mirror; 35 pages, 0 errors |
| 27 | §8 | unescaped `_` aborts the build | closed | `paper.py` escapes generated cells |
| 28 | §8 | floats pushed past the bibliography | closed | `placeins` + relaxed float parameters |
| 29 | §9 | deliverables | closed | this directory |
| 30 | new | expert fallback fails 87.4% of invocations; floor is a mixture | closed (reported) | instrumentation + unmodified-bot variant |
| 31 | — | publication of results not authorized | **open** | `BLOCKERS.md` #1 |
| 32 | — | retractions should be seen by an author before submission | **open** | `BLOCKERS.md` #2 |
| 33 | §3 | institutional cost accounting unverifiable from inside | accepted | `GPU_COST_EVIDENCE.md` |
| 34 | E4 | check C's negative control does not fire | accepted | stated in `ENV_REPLAY.md` and the paper |
