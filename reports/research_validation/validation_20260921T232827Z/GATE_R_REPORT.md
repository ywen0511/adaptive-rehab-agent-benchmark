# GATE R — the fallback RNG was not bound to the episode

## The defect, confirmed

`_rng()` built its key from `getattr(self, "_ha_episode_seed", "na")`. Across the entire repository
`_ha_episode_seed` was **read in exactly one place and assigned in none**. Every episode therefore
keyed on the literal string `"na"`.

The evaluator did write `ha_episode_seed` into each result record, which is what made this hard to
see: the field exists in the data, so the seeding looks bound. Writing a field into an output
record is not the same as initialising the attribute the RNG consumes.

**Consequence.** The fallback stream depended on policy, global seed, environment, task,
substitution index within the episode, and the invalid candidate text — but **not on the episode**.
Two different episodes of the same task received the *same* substituted action at the same
substitution index. The "seeded random valid action" was, per task, a single action sequence
replayed across every world.

## Blast radius

Only `random_valid` draws from this stream. Conditions where it actually fired:

| Condition | Substitutions | Status |
| --- | --- | --- |
| BabyAI null-agent random-valid | 15,606 | affected — **re-run on CPU** |
| Crafter null-agent random-valid | 5,299 | affected — **re-run on CPU** |
| Crafter Llama-3.1-8B random-valid | 191 | affected — re-run **blocked by Gate Z** |
| BabyAI Llama-3.1-8B random-valid | 39 | affected — re-run **blocked by Gate Z** |
| Qwen3.5-9B, all conditions | 0 | unaffected — the fallback never executed |
| benchmark / sticky / expert | — | unaffected — these policies never call `_rng` |

## The fix

Episode identity is now stamped onto the wrapper **at construction**, inside a patched `make_env`,
from the same config object the environment reads its seed from — so identity and seed have a
single source and cannot disagree. It is propagated down the wrapper chain. In a seeded run a
missing identity raises `MissingEpisodeIdentity` rather than silently drawing from a shared stream.

The stream is versioned. `v2` is correct; `v1` reproduces the legacy episode-independent stream and
exists only to replay pre-existing artifacts. It is never the default, and every seeded result
directory is now tagged with its RNG version so v1 and v2 runs cannot pool.

## Effect on the floors (CPU, re-run)

| Floor | v1 (defective) | v2 (corrected) |
| --- | --- | --- |
| BabyAI random-valid | 0.0750 | **0.1000** |
| Crafter random-valid | 0.1193 | **0.1009** |

The direction differs by environment, which is what one should expect: the defect did not bias the
floor in a fixed direction, it removed variation across worlds. On Crafter the correction **lowers**
the floor, and that is what breaks the Crafter headline claim (see `GATE_D_REPORT.md`).

## Tests

`evidence_audit/tests/test_fallback_rng.py`, 11 tests, driving the **real wrapper** from BALROG's
own `make_env` rather than the hash helper in isolation — a test of the helper alone passes happily
against this bug. Covered: identity bound and correct at the first substituted action; identity
equals the seed the environment actually used; identical identity reproduces the stream; distinct
identities give distinct streams; construction order and resume do not change streams; generation
replicate separates streams; substitution index advances the stream; missing identity raises in a
seeded run; unseeded historical replay still works.

The negative control matters: under `v1` the distinctness test **fails** — all four identities
collapse to one stream. That is what gives the distinctness test its power, and it is asserted.

## Candidate text in the key

Retained deliberately. The key includes the invalid candidate string, so the substituted action
depends on what the model actually emitted. Rationale: two different malformed outputs at the same
point are different events, and giving them the same replacement would make the fallback a function
of position alone. This is a design choice, now stated rather than implicit, and it is versioned —
changing it would produce a `v3` stream rather than silently rescoring `v2`.
