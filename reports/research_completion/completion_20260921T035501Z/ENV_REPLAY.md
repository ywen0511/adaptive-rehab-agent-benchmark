# ENV_REPLAY — E4: what the fallback intervention does, replayed in the real environments

`evidence_audit/env_replay.py`, 5 BabyAI task families × 8 seeded worlds = **40 worlds**, four
fallback policies (`benchmark`, `random_valid`, `sticky`, `expert`). Output:
`env_replay_babyai.json`.

## Why replay rather than read the trajectory CSVs

The reviewed evidence argued about the intervention by reading trajectory CSVs. That instrument
cannot answer the question. BALROG writes the `Observation` column **after** the step, so a
divergence that begins at step *k* appears in row *k* as an already-changed observation and is
easily attributed to step *k+1*. Every check below drives the environment directly and compares
environment state — grid encoding, agent position and direction, mission, step count — not rendered
text.

## Results

| Check | Claim | Result |
| --- | --- | --- |
| A | A tape whose every action is valid produces byte-identical traces under all four policies | **PASS 40/40** |
| B | All policies share an identical **pre-action** state at the substituted step and differ only after it | **PASS 40/40** |
| C | Invoking the deep-copy expert planner is a no-op on the live environment | **PASS 40/40** |
| D | *Negative control:* the pre-fix planner, run on the live environment, perturbs it | **FAIL 0/40** |

**A** is what licenses attributing any difference between policies to the fallback: with zero
substitutions triggered, the four policies produce the same trace field for field, so the fallback
is not silently changing runs it never acts in.

**B** is the statement the CSV could not make. At the substituted step every policy is standing in
the same world; they differ only in which action they take from it. Where the policies chose
different substitutions the traces separate from that step onward, and where they happened to
choose the same action they stay identical — which is the behaviour a confined intervention should
have.

**C** holds the action sequence fixed and varies only whether the expert planner was invoked and
its answer discarded. The trajectory, the rewards and the solved/not-solved verdict are unchanged
in all 40 worlds.

An earlier version of check C spliced invalid actions into the solving tape and asked whether the
episode was still solved. It failed on 15 of 20 worlds — and that failure was an artefact of the
test, not a finding: a substituted action knocks a *scripted* plan off course, so the remaining
tape is no longer the right plan and the episode fails for reasons that have nothing to do with
verifier integrity. The check was redesigned to hold the action sequence fixed. This is recorded
because the first design would have supported a false conclusion.

## The negative control failed, and the claim it was testing is withdrawn

**D is the important result here, and it is negative.** The project previously asserted — in the
`_expert_action` docstring, and as the justification for deep-copying the environment — that
planning BabyAI's bot on the *live* environment corrupts the mission's success verifier, so that
episodes the agent had solved stop being recognised as solved. D reruns exactly that pre-fix code
path. Across all 40 worlds it produces **no effect whatsoever**: no change to the instruction
descriptors (checked directly, before and after planning, on four task families), no change to the
trajectory, no change to the solved verdict.

The claim is therefore **withdrawn**, and the docstring in `harness_attr/balrog_patch.py` has been
corrected to say so. The deep copy is retained as defensive isolation — it makes the confinement in
check C true by construction rather than by the planner happening to be free of side effects — but
it must not be cited as a fix for a demonstrated fault, because no fault was demonstrated.

The honest consequence for check C: it passes, but because D shows no power to detect this
particular failure mode on this environment version, C should be read as *"no leakage was observed"*
rather than as *"leakage would have been caught."* The two are different, and only the first is
supported.

## Scope

BabyAI only. Crafter has no analogous scripted expert, so A and B were not replayed there; the
Crafter conditions in Section 6 use `benchmark` and `random_valid`, for which no planner touches
the environment at all.
