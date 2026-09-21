# SECTION 6 — fresh paired public-environment measurement

Run `completion_20260921T035501Z`. Seed base `c20260921`, replicate 0. Preregistered in
`PREREGISTRATION.md` (with one pre-outcome amendment); seeding verified in
`SEEDING_VERIFICATION.md`; machine-readable results in `PAIRED_RESULTS.json`.

**160 paired BabyAI worlds** (5 task families × 32 episodes) and **32 paired Crafter worlds**.
Every condition covers every world: pairing is 160/160 and 32/32, never partial. This replaces the
superseded design, in which all episodes of a condition shared one environment seed, so each
condition observed a single world per task family and conditions were not paired at all.

## Reproducibility

The expert floor condition was run twice, four and a half hours apart, on different allocations.
**160/160 worlds returned identical progression and identical step counts.** The seeded pipeline is
deterministic end to end.

## BabyAI, 160 paired worlds

| Condition | Progression | 95% CI |
| --- | --- | --- |
| null agent, BALROG's own default | 0.013 | [0.000, 0.031] |
| null agent, seeded random valid | 0.075 | [0.037, 0.119] |
| null agent, expert (as shipped) | **0.613** | [0.531, 0.688] |
| null agent, expert (unmodified bot) | **0.444** | [0.374, 0.512] |
| Qwen3.5-9B, BALROG's own default | 0.350 | [0.281, 0.425] |
| Qwen3.5-9B, seeded random valid | 0.344 | [0.275, 0.419] |
| Qwen3.5-9B, expert | 0.338 | [0.269, 0.412] |
| Llama-3.1-8B, BALROG's own default | 0.369 | [0.287, 0.444] |
| Llama-3.1-8B, seeded random valid | 0.331 | [0.256, 0.400] |
| Llama-3.1-8B, expert | 0.338 | [0.263, 0.412] |

### Swapping the fallback under a model changes nothing

Paired within world, so each row is a like-for-like comparison on identical worlds.

| Model | Contrast | Difference | 95% CI | better/worse/equal |
| --- | --- | --- | --- | --- |
| Qwen3.5-9B | expert − benchmark | −0.013 | [−0.037, 0.013] | 1 / 3 / 156 |
| Qwen3.5-9B | random valid − benchmark | −0.006 | [−0.044, 0.031] | 4 / 5 / 151 |
| Llama-3.1-8B | expert − benchmark | −0.031 | [−0.081, 0.013] | 5 / 10 / 145 |
| Llama-3.1-8B | random valid − benchmark | −0.037 | [−0.081, 0.006] | 4 / 10 / 146 |

Every interval covers zero, and the overwhelming majority of worlds are exactly tied. These models
emit valid actions almost always, so the fallback rarely fires and swapping it cannot move them.

### When the fallback is the whole policy, it is decisive

| Contrast (null agent) | Difference | 95% CI | better/worse/equal |
| --- | --- | --- | --- |
| expert − benchmark | **+0.600** | [0.525, 0.675] | 96 / 0 / 64 |
| random valid − benchmark | +0.062 | [0.025, 0.106] | 11 / 1 / 148 |

### The models sit below the expert floor, and above the others

Paired on the same worlds.

| Comparison | Qwen3.5-9B | Llama-3.1-8B |
| --- | --- | --- |
| model − expert floor (as shipped) | **−0.275** [−0.350, −0.200] | **−0.275** [−0.350, −0.206] |
| model − expert floor (unmodified bot) | **−0.106** [−0.194, −0.019] | **−0.106** [−0.175, −0.037] |
| model − benchmark-default floor | +0.338 [0.269, 0.406] | +0.356 [0.281, 0.431] |
| model − random-valid floor | +0.269 [0.200, 0.338] | +0.256 [0.181, 0.331] |

**The paper's headline survives correct pairing, under both expert configurations.** This is the
central result of the re-measurement: the earlier claim rested on intervals computed over episode
files that were all the same world, and could not have supported it. It now rests on 160 distinct
paired worlds, and the interval excludes zero either way.

## Crafter, 32 paired worlds

| Condition | Progression | 95% CI |
| --- | --- | --- |
| null agent, BALROG's own default | 0.000 | [0.000, 0.000] |
| null agent, seeded random valid | 0.119 | [0.099, 0.139] |
| Qwen3.5-9B, benchmark / random valid | 0.081 / 0.081 | [0.058, 0.108] / [0.061, 0.101] |
| Llama-3.1-8B, benchmark / random valid | 0.159 / 0.173 | [0.141, 0.179] / [0.148, 0.197] |

| Comparison | Difference | 95% CI |
| --- | --- | --- |
| Qwen3.5-9B − random-valid floor | **−0.038** | [−0.070, −0.009] |
| Llama-3.1-8B − random-valid floor | +0.054 | [0.024, 0.082] |
| null agent: random valid − benchmark | +0.119 | [0.099, 0.141] |

**Qwen3.5-9B scores below the random-valid floor**, paired on the same 32 worlds, interval
excluding zero. The superseded manuscript asserted this from *disjoint unpaired intervals* over 50
episode files that were all one world — an inference the data could not carry. The conclusion is
the same; the evidence for it is now real. Llama-3.1-8B is above the floor, also decisively.

## The expert fallback is not what the manuscript describes

Newly instrumented (E3). Counts are of fallback invocations, not episodes.

| Condition | Invocations | Exceptions | Rate |
| --- | --- | --- | --- |
| Qwen3.5-9B, expert | 0 | 0 | — |
| Llama-3.1-8B, expert | 25 | 0 | 0% |
| null agent, expert (as shipped) | 8,693 | 7,597 | **87.4%** |
| null agent, expert (unmodified bot) | 11,554 | 0 | **0%** |

Every failure is the same one: `AssertionError: "nothing left to explore"` raised at
`minigrid/utils/baby_ai_bot.py:543` in `replan_before_action`. The cause is the project's own
modification. `_expert_action` set `bot.vis_mask[:] = True` to mark the whole map explored, on the
reasoning that a harness author would give the planner the visibility it already has and that this
made the fallback as strong as possible. It does the opposite: with nothing left to explore, the
bot's exploration subgoal asserts, the exception is caught, and the fallback silently returns
BALROG's own default action.

So the floor the manuscript reports as an "expert default" was, on 87.4% of the actions it chose,
**the benchmark default** — a mixture, not the expert policy, and not described as one.

Removing the modification fixes the planner completely (0 exceptions in 11,554 invocations) and
*lowers* the floor, to 0.444. That ordering is not a paradox: rebuilt fresh at every substitution,
the unmodified bot starts each time with an empty visibility map and spends its actions
re-exploring, whereas the shipped variant either goes straight for the target or defers to the
default. Both are reported, neither is hidden, and the qualitative conclusion is unchanged under
either.

## Withdrawn: the "live planning corrupted the verifier" claim

The manuscript records that an early expert implementation planned on the live environment, which
"corrupted the environment's own success verifier and inflated the floor to a spurious 1.0". That
is **not reproducible**. Re-running the identical floor condition with live-environment planning
deliberately reinstated (`HA_EXPERT_LIVE_PLANNING=1`) gives mean progression **0.600 on the same 40
pilot worlds — identical to the deep-copy arm**, and direct inspection of the instruction
descriptors before and after planning shows no mutation on any of 40 worlds across four task
families (`ENV_REPLAY.md`, check D). The claim is withdrawn from the manuscript and from the
`balrog_patch` docstring. The deep copy is retained as defensive isolation, not as a fix for a
demonstrated fault.

## Cost

Six GPU jobs (four model conditions, ~10 minutes each on one A100) and four CPU floor jobs, all on
the assigned institutional allocation, all local-loopback vLLM, no external service, no download.
Released through the fail-closed gate in `evidence_audit/gpu_release.py` (`RELEASES.json`).
