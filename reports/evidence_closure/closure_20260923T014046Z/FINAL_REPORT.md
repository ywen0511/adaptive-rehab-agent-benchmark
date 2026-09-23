# FINAL_REPORT — evidence closure

Run `closure_20260923T014046Z`, executing commit `ec9a26b` of `zt_0922`, against
`PROMPT_EVIDENCE_CLOSURE_20260922.md` (`evidence_closure_v1`).

## Completion status: `partial_with_blockers`

Gates A–H are met. One item remains `not_identifiable_from_preserved_evidence`, and publication of
this run is pending its own authorization. Nothing else is outstanding that I can act on.

## 1. What changed, ran and passed — and what real data it covers

**The validators I shipped last run did not validate.** All four allegations in the closure prompt
reproduce by execution (`DEFECTS_CONFIRMED.md`): the closed-loop checker passed on an **empty**
directory with exit 0, accepted a **missing** source label, never reconciled the requested dose with
the executed one; and the public-panel loader **silently dropped** malformed and missing-progression
records and **overwrote** duplicate identities — five files in, two records out. The previous Gate T
"PASS" is withdrawn as an acceptance.

**The closed-loop atlas was not missing.** I had searched the run directory the loader is normally
called with, found nothing, and declared absence. The files are in `rehab-fullstudy/`, byte-identical
to their manifest. Identity is established, not assumed: all 32 `stage_d` episodes present with
matching patient cluster and task code, and a `split` label **reconstructed** from the atlas's own
`test_patient`/`test_task` fields matching the frozen selection 32/32 (8 in each of four categories).

**Closed-loop metrics are now verified**, on both models — including one the release omits but whose
artifacts exist and feed the tables:

- 4,096 steps replayed; **2,048 state hashes** and **2,048 dose mappings** verified per model
- executed actions and source labels **re-derived** from raw replies via the interface contract
- **256 per-episode metric rows** — expected utility, realized utility, exact-oracle regret —
  recomputed and matching to 1e-9
- the oracle DP **re-implemented** and checked against **exhaustive enumeration** (agreement to 1e-12)

**Coverage, precisely:** the two-model `followup24/stage_d` closed loop only. Not the nine-model
`harness_attr` closed loops, not the fixed-history arm, not the public panels. Every executed action
in this panel is `model` — enum-constrained decoding meant the fallback never fired, so it cannot
exercise fallback failure paths.

## 2. Which results survived, changed, or remain uncertain

| Result | Status |
| --- | --- |
| Models below the BabyAI expert floor | **survived** — −0.256 [−0.306, −0.203], −0.244 [−0.294, −0.194] |
| Qwen3.5-9B below the Crafter floor | **survived a third test** — −0.023 [−0.037, −0.009] with floor variance now identified across 5 realisations |
| Closed-loop expected utility / regret | **changed from unverified to verified** |
| Live pipeline not reproducible | **survived**, quantified prospectively |
| Gate T "PASS" | **withdrawn** and re-established properly |
| "Atlas unavailable" | **withdrawn** — a search error, not missing data |

The Crafter claim has now been withdrawn once and tested twice more. Its stopping rule was fixed in
advance each time: had the floor-replicated interval covered zero it would have been narrowed to
"no detected difference". It did not.

## 3. What this still does not prove

- **No clinical or causal claim.** This is simulation on an all-data-fitted atlas. There is no
  independent patient validation, no treatment-effect evidence, and nothing here supports autonomous
  clinical use.
- **No causal attribution of model ability.** The floor contrasts compare a model against a
  separately run policy. Qwen executed **zero** substitutions on BabyAI and one across 128 Crafter
  episodes, so on its side these are not fallback effects. The causal evidence for the mechanism is
  the E1 fixed-output intervention, kept separate.
- **Nine models are not covered by the two-model protocol**, and no such implication is made.
- **Fallback failure paths in the closed loop** are exercised only by fixtures, which demonstrate
  implementation behaviour, not historical results.

## 4. Remaining blocker

**The cause of the live-pipeline nondeterminism** is `not_identifiable_from_preserved_evidence`:
raw requests, responses and batch composition were never saved for those runs. Alternatives tried:
trace-level divergence localisation (done — divergence is present at the first action, before any
intervention), and per-episode dispatch instrumentation (added, but dispatch index and timing are
**not** raw-request or batch provenance, and I say so). Consequence: the paper states that the live
system does not reproduce and does not assert a mechanism. Smallest external input needed: none —
it needs a fresh run with the richer logging now in place, not a decision from anyone.

This is distinct from ordinary unfinished work: no amount of effort on the saved artifacts recovers
fields that were never written.

## 5. Resources and zero-charge authority

Reused the existing authority in `NO_CHARGE_AUTHORITY.md` — the account-holder's allocation-specific
confirmation of 2026-09-22 — with attribution, per §3, rather than manufacturing a fresh blocker. It
covers account `kztrgg`, queues `gpu_large_shared`/`gpu_rnd` and the seven assigned hosts, and the
gate re-checks applicability and staleness on every request.

**No GPU was used this run.** All new compute was CPU: four null-agent Crafter floor replicates.
Observed monetary cost is recorded as **null, not zero** — a confirmation is evidence of its stated
scope, not observed billing.

An operational error is on record: four floor-replicate jobs were submitted before the output
directories carried a replicate tag and wrote into the panel directory. They were killed, the panel
restored to its original run, and the four mistagged directories **quarantined rather than deleted**.

## 6. Manuscript readiness

39 pages, 0 errors, 0 undefined citations or references, page-by-page QA. 185 tests pass.

**Technically ready; requires author scientific judgement.** Specifically: a claim withdrawn and
reinstated within one phase and then re-tested a third time (Crafter); a study whose headline rests
on a comparison that is deliberately *not* causal; and historical nine-model panels that sit
alongside corrected two-model ones and must not be read as sharing a protocol. Those are editorial
and scientific calls, not build problems. **Not ready to submit**, and submission is not mine to
declare.

## 7. Locations

- Reports: `reports/evidence_closure/closure_20260923T014046Z/`
- Restricted staging (gitignored): `outputs/evidence_closure/closure_20260923T014046Z/`
- Manuscript: `paper2/main.pdf`
- Recovered atlas (outside this repo, unmodified):
  `rehab-fullstudy/runs/20260912T221315Z_atlas_build_1f070f/`
- **Publication of this run: pending.** Nothing committed or pushed. `RESUME.md` carries the exact
  commands another authorized machine needs.
