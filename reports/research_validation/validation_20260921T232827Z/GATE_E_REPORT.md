# GATE E — environment replay, and the Crafter pairing failure

## Summary

BabyAI replay is complete and now has a working positive control. Crafter replay was implemented as
required, and implementing it uncovered that **Crafter was never seeded by this study's episode
seeds, and its trajectories are not reproducible even when it is.** Every paired Crafter claim is
withdrawn.

## BabyAI — 40 seeded worlds, 5 task families

| Check | Claim | Result |
| --- | --- | --- |
| A | A tape of only valid actions yields identical traces under all four fallbacks | **PASS 40/40** |
| B | All policies share the **pre-action** state at the substituted step | **PASS 40/40** |
| C | Invoking the deep-copy expert planner is a no-op on the live environment | **PASS 40/40** |
| D | *Negative control:* the pre-fix planner perturbs the live environment | **does not fire, 0/40** |
| E | *Positive control:* a probe that really corrupts live state **is detected** | **PASS 40/40** |

Check E is new and closes the weakness the previous phase recorded as "accepted". C had passed, but
its only control (D) never fired, so C might have been passing for want of a detector rather than
for want of corruption. E injects a probe that genuinely moves the agent and clears the mission's
matched object set; the same comparison C uses catches it on all 40 worlds. **C's clean result is
therefore informative.**

D still does not fire. That remains a legitimate negative result — the pre-fix planner really does
not corrupt anything on this minigrid version — and the withdrawn claim is not revived to make the
control look successful.

## Crafter — the environment ignored our seeds

Implementing Crafter replay surfaced two defects, in order of severity.

### 1. The recorded episode seed never reached Crafter

`crafter.Env.__init__` does `seed = np.random.randint(0, 2**31-1) if seed is None else seed`, and
BALROG constructs it with **no seed**. Its world is therefore keyed on whatever the *global numpy
stream* held at construction — which the evaluator seeds only afterwards. `env.reset(seed=...)`
does not repair this: Crafter's own `reset()` takes no seed and re-keys from
`hash((self._seed, self._episode))`.

Measured directly: two constructions in one process gave `_seed` 937341083 and 2133873575. Each
condition ran in its **own process**, where the global stream starts from OS entropy, so the draw
differed per condition.

**Consequence: the Crafter conditions never shared worlds.** The harness recorded an episode seed
faithfully and the environment ignored it. Every "32 paired Crafter worlds" statement in the
previous phase is false — the pairing was bookkeeping, not fact.

**Fixed.** `harness_attr/balrog_patch.py` injects the configured seed at construction. Verified
across two separate processes: `crafter_seed=424242` and identical full-state fingerprints, where
before the seeds and fingerprints differed.

### 2. Crafter trajectories are not reproducible even when correctly seeded

With identical seeds, identical initial fingerprints and an identical world RNG stream, replaying
the same action tape twice diverges — first at step 8 of 40.

The cause is iteration order, not randomness. `World.nearby()` returns `{self._objects[i] for i in
indices if i > 0}` — a **set** of objects, whose iteration order follows identity-based hashes and
therefore memory addresses. Object updates are applied in different orders while consuming exactly
the same amount of randomness, which is why the RNG state stays equal while the world diverges.
Canonically ordering that one call site moves the first divergence from step 8 to step 28 without
eliminating it, so there are further such sites (`_balance_chunk` iterates `chunks.items()` over
sets as well).

This is a property of Crafter, not of this harness, and patching the environment's internals is out
of scope. It is reported, not worked around.

| Crafter check | Result |
| --- | --- |
| Reset determinism (same seed rebuilds the same world) | **PASS 6/6** |
| Divergence timing (pre-action state shared at the substituted step) | **PASS 6/6** |
| Episode identity bound to the fallback stream (Gate R, in Crafter) | **PASS 6/6** |
| Unused-fallback invariance | **FAIL 0/6** — environment, not harness |
| Deterministic fallback replay | **FAIL 0/6** — environment, not harness |

The two failures are the environment's irreproducibility showing through; the checks are correct and
are kept failing rather than relaxed to pass.

## Consequences for the results

**Crafter.** All paired Crafter comparisons are withdrawn, for three independent reasons: the
conditions ran different worlds; the environment is not reproducible within a world; and the
fallback RNG defect (Gate R) affected the floor. The corrected floors are measurable on CPU and are
reported as *unpaired means over 32 episodes*:

| Crafter floor | v1 (defective RNG, unseeded env) | v2 RNG | **v2 + seed fix** |
| --- | --- | --- | --- |
| benchmark | 0.0000 | — | **0.0000** |
| random-valid | 0.1193 | 0.1009 | **0.1122** |
| sticky | 0.0000 | — | **0.0000** |

The spread across those three runs is itself a measurement of Crafter's irreproducibility.
The model side cannot be re-run: **Gate Z blocks GPU dispatch**, so no corrected model-versus-floor
Crafter contrast exists and none is claimed.

**BabyAI is unaffected by the Crafter defect** and reproduces exactly across independent jobs
(expert floor 0.6125 and benchmark floor 0.0125 identical on separate submissions).

## Analysis pipeline

`evidence_audit/paired_analysis.py` was rebuilt:

- **Condition identity now carries every factor** — model, environment, episodes per task, policy,
  thinking mode, forced-invalid fraction, generation replicate, fallback RNG version,
  environment-seed-fix flag, expert variant, run index — so conditions differing in any factor can
  never pool. Directory names that do not parse into a complete identity are rejected, not defaulted.
- **Completeness is enforced before estimation.** An expected-episode manifest is built from the
  task set and episode count; duplicates, missing or unexpected episodes, corrupt JSON and records
  without a progression field reject the condition. Missing data is never read as an observed zero,
  and the command exits non-zero rather than publishing a success-only panel.
- **Unmatched worlds are reported on both sides** of every model-floor contrast, not only for
  within-model contrasts.
- **Uncertainty**: BabyAI worlds are resampled **stratified within task**, which is the correct unit
  for the fixed, equally weighted five-task mixture; replicate index is resampled where nominally
  identical replicates exist, so live-pipeline run-to-run variation enters the interval instead of
  being assumed zero. Stratification markedly narrows the BabyAI floor intervals (expert floor
  0.6125 [0.6000, 0.6312]) because between-task variance no longer inflates a within-task estimand.
- Contrasts where the model executed **zero** substitutions are flagged in the output as not
  measuring a fallback effect.
- Multiplicity is declared, and an interval covering zero is reported as *no detected difference*,
  never as equivalence.
