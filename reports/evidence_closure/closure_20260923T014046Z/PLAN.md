# PLAN — closure_20260923T014046Z (evidence_closure_v1)

Frozen 2026-09-23T01:40:46Z, before any outcome was known. Amendments appended below with
timestamps; nothing above an amendment line was edited afterwards.

## Obligation inventory (§2)

Three prompts are in force at once. `evidence_closure_v1` carries forward every unfinished
requirement of `research_completion_v1` and `final_validation_v1`; it does not replace them.
`ACCEPTANCE_MATRIX.md` is the row-by-row inventory. Summary of what was open at freeze time:

| Source | Open obligation | Plan |
| --- | --- | --- |
| final_validation §4 | closed-loop atlas declared "not retained" | search beyond `outputs/`; recover or prove absent (§4) |
| final_validation §5 | Gate T validator is unsound | rewrite strictly, six requirements (§5) |
| final_validation §6 | panel loader silently drops records | fail-closed loader + identity match (§6.1) |
| final_validation §6 | paired CI ignores floor dependence | estimand spec + two-stage bootstrap (§6.2) |
| research_completion | Crafter floor unreplicated | prespecified replication, ≥4 extra realisations |
| all three | manuscript claims unmapped | `CLAIM_TO_EVIDENCE.md` + disposition |

## Six evidence bodies (§2) — kept separate, never substituted for one another

1. closed-loop simulation records (`followup24_v1_20260915T015604Z`) + privileged atlas
2. public-benchmark panel (`harness_attr_20260916T034836Z/balrog`)
3. floor replication runs (`__fr1`–`__fr4`), prespecified
4. fixtures and adversarial tamper cases
5. reproducibility probes (seeded reruns, RNG versions, env-seed fix)
6. prior-run reports being superseded

## Prespecified decisions (frozen before outcomes)

- **Floor replication:** 4 additional realisations, seeds `fr1..fr4`, same worlds and task mixture.
  Decision rule fixed in advance: the Crafter contrast is reported as surviving only if the sign is
  stable across all 5 realisations **and** the two-stage interval excludes 0. If the interval
  covers 0, that is the reported result — no additional replicates to chase significance.
- **Estimand:** contrast of a model's mean progression against the *floor policy's* mean
  progression, over the world population, with floor realisation treated as a resampled random
  effect where replicates exist and as conditional where they do not. Stated before recomputing.
- **Closed-loop acceptance:** independent oracle by two methods (DP and exhaustive enumeration)
  agreeing to 1e-12; per-step state hash and dose mapping equality; metric agreement to 1e-9.
  Zero tolerated mismatches.
- **Validator acceptance:** the strict validator must *fail* every adversarial fixture through the
  real CLI (exit code, not a return value), including the empty-input case that the old one passed.
- **Cost:** reuse `NO_CHARGE_AUTHORITY.md` per §3 if still applicable; do not manufacture a renewed
  blocker; record unknown actual cost as unknown.

## Out of scope (declared at freeze)

- Re-running the nine-model historical panels (§8 — no automatic full rerun; impact matrix instead).
- Root-causing live-pipeline nondeterminism beyond preserved evidence (§7 bounds the search).
- Any publication step (separate authorization).

---

### Amendment 1 — 2026-09-23T02:58Z
Atlas recovery succeeded outside the benchmark repository. §4's "prove absent" branch is void;
identity verification proceeds. Recorded with the procedural error that caused the earlier false
negative.

### Amendment 2 — 2026-09-23T05:12Z
Floor-replicate jobs were submitted before `HA_FLOOR_REPLICATE` directory tagging existed and wrote
partial episodes into the panel directory. Jobs killed; panel restored to its single original run;
the four mistagged directories **quarantined, not deleted**, under
`outputs/evidence_closure/<run>/quarantine_floor_mistagged/`. Replication re-run under tagging. The
prespecified decision rule above is unchanged.

### Amendment 3 — 2026-09-23T07:40Z
Cross-implementation testing found the two analysis paths on different estimators
(`paper_assets.py` corrected, `endpoints_v2.py` not). Both converged onto
`paired_inference.two_stage`; a permanent cross-check test now pins them together.
