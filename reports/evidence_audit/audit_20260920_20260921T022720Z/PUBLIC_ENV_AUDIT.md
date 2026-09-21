# PUBLIC_ENV_AUDIT — divergence trace, privilege audit, replay limitations

Run `audit_20260920_20260921T022720Z`. Phase C, CPU only. No live model calls, no GPU.

---

## C0. Episode diversity: the finding that governs every other number here

Before diagnosing the divergence we checked what an "episode" is in these runs. It is not what the
reviewed manuscript assumes.

### BabyAI

All 200 episodes of a condition carry `seed = 7`. Grouping by (task, mission string, initial
observation) gives:

| Quantity | Value |
| --- | --- |
| Episode files per condition | 200 |
| **Distinct (task, mission, initial observation)** | **5** |
| Repeats per distinct episode | **40** |
| Distinct seeds | 1 |

Each of the five BabyAI task families contributes exactly one configuration, replayed 40 times. The
null agent is deterministic given the environment, so its 200 outcomes are 40 copies of 5 numbers.
The reported floor of `0.600` is exactly **3 of 5 task families solved** (`goto`, `open`, `pickup`
solved; `pick_up_seq_go_to` and `putnext` not).

**Consequences.**
1. Every bootstrap confidence interval computed over BabyAI episodes in the reviewed manuscript is
   pseudo-replicated by a factor of 40. The effective sample size is **5**, not 200 or 50.
2. The 200-episode scale-up added **no** statistical information: `envs.env_kwargs.seed=7` pins the
   episode, so the extra runs were repeats.
3. The claim that the floor's interval is disjoint from the best model's is **not supported**. At
   the task-family level the floor is 3/5 and the best model 2/5, with n = 5.

### Crafter

| Quantity | Value |
| --- | --- |
| Episodes in the 50-episode floor run | 50 |
| Distinct initial observations | **8** |
| Episodes per distinct world | **43, 1, 1, 1, 1, 1, 1, 1** |
| Pooled mean (reported) | 0.1300, naive CI [0.123, 0.135] |
| **World-level mean** | **0.0966**, sd 0.0512, **SEM 0.0181** |
| Between-world spread | 0.045 to 0.182 |

43 of 50 episodes are the same world. The reported interval is therefore far too narrow. Model runs
and the floor run share **zero** worlds (`bench & null50 overlap: 0 of 8`), so the comparison is
also unpaired. With world-level uncertainty the floor is ≈ [0.061, 0.132] and Qwen3.5-9B is
0.073 [0.041, 0.109]: **these overlap, and the "below the floor with disjoint intervals" claim is
withdrawn.**

---

## C1. The zero-substitution discrepancy

*Issue I7:* Crafter Qwen3.5-9B recorded zero invalid actions under both the benchmark and the
random-valid fallback, yet scored 0.073 against 0.032. An unused fallback cannot change what is
executed, so this required explanation.

`evidence_audit/divergence.py` pairs episodes by (task, run index), confirms both members recorded
zero substitutions, and finds the first step at which the traces differ.

| Cause | Episodes |
| --- | --- |
| `environment` (identical action, different observation) | 9 |
| `observation_and_action` | 1 |
| `model_output` (identical observation, different action) | **0** |
| `substitution_occurred` | 0 |

**The first divergence is at step 0 in all ten episodes**, and the initial observations differ in 8
of 10. The runs did not receive the same worlds. World hashes recur across conditions at different
run indices — `random_valid` run 05 carries the same initial observation as `benchmark` run 03 —
which indicates a shared pool of environment instances assigned to episode slots in an order that
is not pinned. BALROG evaluates with eight parallel workers, and the episode-to-world assignment
follows completion order.

**Cause: episode-to-world assignment is not deterministic across runs.** The earlier hypothesis of
serving nondeterminism is *not* supported for Crafter: no episode diverged with an identical
observation history, which is the signature that decoding-level nondeterminism would leave. The
BabyAI run-order control reported in the manuscript is a separate phenomenon and is not re-attributed
here; what that control measured is the variation produced by re-running, which at 5 distinct
episodes is itself of limited resolution.

*Status of I7:* **resolved** — cause identified as unpinned episode-to-world assignment, with the
consequence that cross-condition public-environment comparisons in this evidence base are unpaired.

---

## C2. Expert and null-policy controls

### The expert fallback is a privileged control

`harness_attr/balrog_patch.py::_expert_action` sets `bot.vis_mask[:] = True` before planning. The
BabyAI bot's visibility mask records which cells it has observed; setting it to all-true grants the
fallback **full map knowledge of cells the ordinary agent has never seen**. The ordinary model
receives only the partial, egocentric language observation.

This is an information asymmetry introduced by us, not a property of BALROG. It must be labelled a
**privileged control** wherever it appears: it shows what a fallback *with oracle map access* can
score, not what a fallback available on equal terms would score. The manuscript's description of it
as "the strongest default we can construct from the benchmark's own code" is accurate only in the
sense that the code is BALROG's; the information it is given is not.

*Status of I8:* **resolved as a required relabelling.** The expert floor is retained as a privileged
upper bound and is no longer described as a fallback a harness author would plausibly ship on equal
terms. The Crafter `random_valid` fallback carries **no** such asymmetry and remains the
non-privileged demonstration.

### Isolation and determinism

| Check | Finding |
| --- | --- |
| Environment mutation | The bot plans on `copy.deepcopy(env.unwrapped)`. This was a correction made during the reviewed work after the live-environment version corrupted the success verifier; the fix is present and is exercised by the no-substitution invariant test in Phase D. |
| Exception handling | A broad `except Exception` falls back to `env.default_action`. It does not re-raise, so a systematic bot failure would be silently scored as the benchmark default. Frequency is not currently logged. **Recorded as a residual weakness**; the fallback-of-the-fallback is not distinguishable in the saved logs. |
| Fallback RNG | `random_valid` draws from a SHA-256 keyed generator over (policy, seed, env, task, substitution index, candidate). Deterministic given those inputs, and independent of the model. |
| Null client | Returns a fixed string outside every action space, so `v = 0` by construction; verified in the episode records (`invalid_rate = 1.000` in every null-agent condition). |

---

## C3. Conditional local-GPU diagnostic

**Not run. Status: not needed for the questions this phase raised.**

C3 exists for questions that saved logs and CPU rescoring cannot answer. The two candidate
questions were resolved without it:

- I7 (zero-substitution divergence) was answered from saved trajectories: the cause is unpinned
  episode-to-world assignment, established at step 0 of ten paired episodes.
- The episode-diversity finding (C0) is a property of the existing artefacts and needs no new
  generation to establish.

A GPU re-run would not repair either problem. The correct remedy for both is a **seeding and
pairing fix** in the harness followed by a re-run with per-episode seeds, which is new
experimental work outside this correction phase and is recorded as the recommended next
experiment rather than performed here. Running paired seeds now would also require the model
serving stack, and the value of that evidence would be low until the seeding defect is fixed.

`GPU_DIAGNOSTIC_PLAN.md` and `GPU_RELEASE.json` record this not-needed status with zero GPU hours,
zero live calls and zero cost.

---

## Replay limitations

- Public-environment replay used saved per-episode JSON and trajectory CSVs. Prompt hashes,
  tokenizer revisions and per-request generation settings are **not** recorded in these artefacts,
  so a decoding-level cause could not have been confirmed even where it was absent; the step-0
  divergence makes that moot for Crafter but the missing fields are listed here as a gap.
- No scripted action-tape replay was executed against a live environment in this phase; the
  invariant it would test (an unused fallback cannot alter a trace) is instead covered by a unit
  test on the substitution path in Phase D.
- ALFWorld, NetHack, MiniHack and BabaIsAI remain out of scope; TextWorld accepts any string and so
  never substitutes.
