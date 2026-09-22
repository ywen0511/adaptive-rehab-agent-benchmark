# GATE D — the zero-substitution discrepancy, and what it costs us

## The observation

Qwen3.5-9B on BabyAI ran under three fallback policies and executed **zero substitutions in all
three**, yet reported different mean progression: 0.3500 / 0.3438 / 0.3375. A fallback that never
executed cannot produce that difference.

## What actually happened

`evidence_audit/gate_d_divergence.py` pairs episodes by the environment seed the harness recorded
and finds the first step at which the executed actions differ. With zero substitutions every
executed action is the model's own, so any divergence is the model's decision from a state the
conditions share.

| Panel | Substitutions | Worlds | Identical | Diverge | **At step 0** | Progression differs |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-9B, BabyAI, 3 conditions | 0 / 0 / 0 | 160 | 114 | 46 | **3** | 11 |
| Qwen3.5-9B, Crafter, 2 conditions | 0 / 0 | 32 | **0** | 32 | **5** | 25 |
| Llama-3.1-8B, BabyAI, 3 conditions | 31 / 39 / 25 | 160 | 27 | 133 | 5 | 23 |

Divergence at **step 0** is the decisive case: identical world, identical observation, no action yet
taken, no substitution anywhere in the episode — and the model emits a different first action. That
is the serving stack, before any harness intervention is possible. Where divergence occurs later,
the action prefix was identical and the environment is deterministic, so those states are shared
too; every one of these divergences is a model decision, not a fallback effect.

On Crafter **no world at all** reproduced its action sequence across two nominally identical runs.

## What this means for the previous phase's claims

**1. The "paired fallback contrasts" for Qwen measured nothing about fallbacks.**
The reported expert − benchmark = −0.013 and random-valid − benchmark = −0.006 were computed across
conditions in which the fallback never executed. They are measurements of live-pipeline run-to-run
variation. The qualitative reading ("swapping the fallback barely moves a model that rarely needs
it") survives, but its stated mechanism does not: for Qwen the fallback did not fire *at all*, so
the correct statement is that the comparison is vacuous as a fallback contrast and informative as a
nondeterminism estimate.

**2. The reproducibility claim was over-generalised.** The previous phase reported that per-episode
seeding makes the public-environment runs "exactly reproducible", citing 160/160 identical results.
That measurement was of the **null agent** — no model, no GPU, no server. It establishes that the
environment and the fallback policies are deterministic on a seeded panel. It says nothing about
the live LLM pipeline, which the table above shows is *not* reproducible: 46/160 BabyAI worlds and
32/32 Crafter worlds diverge across nominally identical configurations. The three claims are now
kept separate in the manuscript.

**3. The uncertainty on every model-versus-floor contrast was understated.** Those intervals
resampled worlds only, treating each model score as a fixed number. It is not: re-running the same
configuration moves it. Qwen's zero-substitution conditions are nominally identical runs and give a
direct replicate estimate, so the contrasts are now bootstrapped over worlds *and* replicates.

## Corrected headline contrasts

| Contrast | World bootstrap only (reported before) | **+ run-to-run replicates** | Verdict |
| --- | --- | --- | --- |
| Qwen − BabyAI expert floor | −0.2687 [−0.3396, −0.1938] | **−0.2687 [−0.3438, −0.1938]** | **survives** |
| Qwen − Crafter random-valid floor (v2) | −0.0199 [−0.0412, +0.0007] | **−0.0199 [−0.0455, +0.0071]** | **withdrawn — includes zero** |

The BabyAI result is large enough that propagating run-to-run variation barely widens it. The
Crafter result is not: two nominally identical Qwen runs differ by [−0.0327, +0.0341] on the same
worlds, which is the same size as the effect being claimed.

**The Crafter claim that a model scores below the harness floor is withdrawn.** It fails for two
independent reasons — the Gate R RNG defect had inflated the floor (0.1193 → 0.1009), and the
uncertainty ignored live-pipeline variation. With either correction alone the interval covers zero.
The point estimate remains negative and both replicates agree on its sign, so the direction is
suggestive; it is reported as *no detected difference*, not as equivalence.

## What cannot be resolved from preserved evidence

Raw requests and responses were not saved, and per-step serving metadata (batch composition,
continuous-batching order, server-side ordering) was not recorded. So **why** the serving stack is
nondeterministic under greedy decoding is not identifiable here. The usual explanation — batching
changing reduction order in floating-point arithmetic — is consistent with what we see but is not
evidenced by anything we hold.

That is recorded as a specific unresolved uncertainty. It is not evidence of nondeterminism in
general, and not evidence of determinism. Resolving it needs a prospectively specified
same-condition replicate with serving order recorded, which requires GPU dispatch and is therefore
**blocked by Gate Z**. Diagnostic cases quoted above were selected *because* they diverged and are
labelled as such; the counts are from the complete panels, not from selected cases.
