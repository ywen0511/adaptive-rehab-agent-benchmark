# ISSUE_TRACKER — validation_20260921T232827Z

**closed** = fixed with discriminating evidence · **withdrawn** = claim retracted ·
**blocked** = needs something we do not hold · **open** = feasible, not done ·
**not-identifiable** = preserved evidence cannot settle it

| # | Gate | Issue | Status |
| --- | --- | --- | --- |
| 1 | Z | `CostEvidence.check()` accepted absence of chargeback fields as zero cost | closed |
| 2 | Z | Endpoint validated by string prefix | closed |
| 3 | Z | Model revision unpinned / not verified against local cache | closed |
| 4 | Z | Release not bound to the job manifest nor checked at execution | closed |
| 5 | Z | No applicable no-charge authority held | closed 2026-09-22 (owner confirmation; recorded with scope and what was refused) |
| 6 | R | `_ha_episode_seed` read but never assigned | closed |
| 7 | R | Fallback stream independent of episode | closed |
| 8 | R | No legacy replay path / unversioned rescoring risk | closed |
| 9 | R | Affected CPU floors | closed (re-measured) |
| 10 | R | Affected model conditions | re-measuring (Gate Z granted; jobs dispatched under PREREGISTRATION_v2) |
| 11 | D | Zero substitutions yet differing progression | closed (diagnosed) |
| 12 | D | "Seeded pipeline is deterministic" generalised from a null-policy run | withdrawn |
| 13 | D | Intervals ignored live-pipeline run-to-run variation | closed |
| 14 | D | Cause of serving nondeterminism | **not-identifiable** |
| 15 | D | Prospective same-condition replicate with serving order | re-measuring (2 runs per condition on identical worlds; dispatch order now recorded) |
| 16 | E | Crafter replay omitted | closed |
| 17 | E | `crafter.Env` built without a seed; conditions never shared worlds | closed (fixed) |
| 18 | E | Crafter trajectories irreproducible (identity-hashed set iteration) | closed (reported; environment property) |
| 19 | E | "32 paired Crafter worlds" | withdrawn |
| 20 | E | Crafter model-versus-floor claims | withdrawn, then **reinstated** on the re-measurement (pre-correction figures stay withdrawn) |
| 21 | E | Expert-probe check had no demonstrated detector | closed (positive tamper control) |
| 22 | E | Pre-fix planner negative control does not fire | left failing, not revived |
| 23 | E | Condition keys could collide | closed |
| 24 | E | Completeness assumed; missing data could read as zero | closed |
| 25 | E | Unmatched cases unreported for model-floor contrasts | closed |
| 26 | E | Uncertainty unit unjustified for the fixed five-task design | closed (task-stratified) |
| 27 | M | `sec_method` claimed logs + default identify oracle regret | withdrawn |
| 28 | M | Unsupported upper/lower bound claims | closed |
| 29 | M | Expert floor vs "three families solved, other two always fail" | closed (per-task table) |
| 30 | M | Stale assets could regenerate superseded numbers | closed (lineage + build-breaking macros) |
| 31 | M | 160 vs 512 generated tokens; per-experiment settings table | closed (verified from recorded runs; stated per experiment) |
| 32 | M | Nine-model historical panels vs new two-model panels | open (separated, not tabulated) |
| 33 | T | Repair request/reply reparse and reconciliation | closed (6,912 first actions + 2,730 repairs replayed; eligibility reconstructed) |
| 34a | T | Closed-loop action/accounting replay | closed (4,096 steps; raw re-parse, source labels, budget ledger, per-episode aggregates all verified) |
| 34b | T | Closed-loop expected-utility / regret recomputation | **blocked** — privileged atlas not retained; no synthetic substitute used |
| 35 | T | Semantic tamper rejection against trusted raw journals | closed (8 tests incl. a coordinated multi-column edit) |
| 36 | — | Publication of this run | **blocked** (needs its own authorization) |
| 37 | — | Prior status recorded both resolved and open | closed (superseded, originals unedited) |
| 38 | M | Controlled-arm rank-stability figures (mean $\tau=0.23$ / $0.19$) are hardcoded in the prose rather than emitted as macros | **open** (pre-existing; the controlled arm was not re-measured this phase, so the values are current but their provenance is not machine-checked) |
| 39 | — | Crafter re-measurement at the preregistered size | closed — 128 worlds x 2 runs, both models |
| 40 | — | `paper_assets` compared a 128-world Crafter model condition against the 32-episode floor | closed — caught by the new cross-implementation test, which now pins denominators |
