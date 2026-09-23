# PUBLIC_PANEL_INTEGRITY — the loader that could not tell absence from success

Run `closure_20260923T014046Z`. Modules `evidence_audit/endpoints_v2.py`,
`evidence_audit/paired_inference.py`. Outputs `ENDPOINTS_strict.json`, `CORRECTED_CONTRASTS.json`.

## The defect, confirmed and repaired

The reviewed loader silently skipped records with no `progression`, silently skipped records whose
JSON would not parse, and silently **overwrote** duplicate world identities. Demonstrated: five
files produced two records, the duplicate keeping `1.0` and discarding `0.0`, with no report.

It now fails closed. Nothing is dropped quietly: a missing, non-numeric or non-finite progression, a
corrupt record, a missing seed, a duplicate identity, an empty directory or a missing directory each
raise `PanelInvalid`. Ten adversarial fixtures cover these paths.

The count guard has also been replaced. Equal counts are not equal sets, so the analysis now
requires the **identity sets themselves** to agree before any intersection is taken; an equal-sized
but wrong world set is rejected with the differing identities named.

**Re-running the real panels after the repair gives identical estimates.** That is the outcome to
want: the panels were genuinely clean, and the defect was that the validator could not have told us
if they had not been.

## The interval procedure, corrected to a stated estimand

The reviewed procedure centred on the mean of two runs but drew a **single** replicate per world in
each bootstrap sample, and held the floor at one realisation. Centre and spread described different
quantities, and floor variance was implicitly asserted to be zero.

The estimand is now stated (`STATISTICAL_SPECIFICATION.md`): the difference in **expected**
progression over worlds *and* run-level generation randomness. The procedure is a two-stage
bootstrap whose inner stage has the same functional form as the point estimate. It is checked
against exact hand cases, a zero-variance degenerate case, a fixed-task-mixture case where
stratification provably matters, a coverage simulation on synthetic data with known truth, and a
case confirming it is **tighter** than the legacy procedure — the signature of the mismatch.

## Prespecified floor replication, and what it showed

The one unidentified variance component bearing on a retained claim was the **Crafter floor**: a
single realisation, in an environment known to vary within a world. Per the frozen specification,
**four additional null-agent CPU floor replicates** were run at 128 episodes, giving five.

| Floor realisation | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| mean progression | 0.1065 | 0.1069 | 0.1062 | 0.1112 | 0.1051 |

Mean within-world sd across floor runs: **0.0135** — the per-world noise is real. But the floor
*mean* over 128 worlds is stable (range 0.006), so identifying floor variance barely widens the
contrast.

| Contrast | Legacy (published) | Corrected, 1 floor | **Corrected, 5 floors** |
| --- | --- | --- | --- |
| Qwen3.5-9B − random-valid floor | −0.0224 [−0.0369, −0.0082] | −0.0224 [−0.0366, −0.0082] | **−0.0230 [−0.0368, −0.0089]** |
| Llama-3.1-8B − random-valid floor | +0.0730 [+0.0561, +0.0916] | +0.0730 [+0.0563, +0.0906] | **+0.0723 [+0.0566, +0.0900]** |

Both still exclude zero. **The Crafter claim survives the correction**, and it survives for a reason
that is now measured rather than assumed. The stopping rule was fixed in advance: had the widened
interval covered zero, the claim would have been narrowed to "no detected difference".

BabyAI needed no floor replication: its null-agent floor is exactly reproducible (160/160 identical
across two independent submissions), so that variance component is measured and is zero.

## An operational error, recorded

The first four floor-replicate jobs were submitted before the result directories carried a
replicate tag, so they wrote into the panel directory itself. They were killed, but two had already
written partial output (26 and 43 episodes) and two more landed before the kill took effect. The
panel directory was restored to exactly its original run, and the four mistagged directories were
**quarantined rather than deleted**, under
`outputs/evidence_closure/<run>/quarantine_floor_mistagged/`. The job script now tags replicates so
a strict loader can distinguish a second realisation from a duplicate identity. Had the loader not
already been made strict, those partial writes would have silently entered the panel.
