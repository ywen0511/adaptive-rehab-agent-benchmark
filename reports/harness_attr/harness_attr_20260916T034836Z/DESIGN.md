# Study design: attributing LLM-agent benchmark scores between the model and the harness

Working title: **Who Chose That Action? Default-Action Substitution Makes Agent Benchmarks Measure a Mixture Policy**

Status: design frozen before the new runs. Operator-directed study (2026-09-15). Local open-weight models only;
restricted patient-derived inputs never leave the GM filer; no hosted APIs.

## 1. Problem

Sequential agent benchmarks must do *something* when a model emits an action the environment cannot execute. The
common choices are:

1. **Default-action substitution.** BALROG (ICLR 2025) executes a default fallback action (for example a no-op or a
   fixed move) and logs the event. Our rehabilitation benchmark executes a uniform-budget dose.
2. **Admissible-action prompting.** ALFWorld-style harnesses list the admissible actions in the prompt, which
   removes most invalid outputs.
3. **Repair turns.** Re-prompting the model after an invalid action.
4. **Constrained decoding.** Grammar or enum-restricted sampling.

Each one silently changes *whose* policy is being scored. If invalid outputs are replaced by a default action
`pi_def`, then the executed policy is the mixture

    pi_exec = (1 - v) * pi_def + v * pi_model|valid ,

where `v` is the model's valid-action rate. The benchmark reports the return of `pi_exec`, not of `pi_model`.

## 2. Claims

- **C1 (identifiability).** The measured score is a mixture; with an executable default policy and per-step logging,
  the model-attributable part is identifiable. In an environment with an exact oracle it is computable exactly,
  by decomposing episode regret into per-step conditional losses and attributing each step to model or harness.
- **C2 (non-monotonicity).** When the default policy is strong, improving a model's format compliance can *lower*
  its measured score, because compliance replaces good default actions with worse model actions. Rankings can
  invert. We demonstrate this with real models, not just in theory.
- **C3 (harness dominance).** Across models and benchmarks, the default policy and the interface conditions account
  for a large share of measured differences; the same model moves substantially when only the harness changes.
- **C4 (repair is not free).** A repair turn that forces a model choice is often worse than the default it replaces;
  a generic repair usually fails and is therefore equivalent to the default.
- **C5 (tool agents are obedience-dominated).** Scores of tool-augmented agents track how often they copy the tool,
  not planning quality; corrupting the tool output measures this directly.

## 3. What makes this different from existing harness-effect work

Recent 2026 papers measure harness effects for coding/tool agents and scaffold ownership
(Harness-Bench; "Stop Comparing LLM Agents Without Disclosing the Harness"; the Double Measurement Confound). They
compare whole harnesses on end-task success. None of them:

- formalizes the invalid-action default as a **mixture policy** and identifies its contribution;
- provides an **exact oracle decomposition** of per-decision regret into model-chosen and harness-substituted parts;
- shows **non-monotonicity and rank inversion** caused solely by the default's strength;
- runs the same controlled factorial across **both** a decision-theoretic clinical-simulation benchmark and public
  game/embodied benchmarks.

## 4. Environments

| ID | Environment | Why | Default policy | Oracle |
| --- | --- | --- | --- | --- |
| E1 | Rehabilitation dose allocation (M1 simulator, restricted real patient-derived atlas; 4,352 held-out episodes) | exact DP oracle, strong default | uniform-budget dose | exact |
| E2 | ALFWorld (public, real benchmark) | admissible-action prompting is standard; weak default | no-op ("Nothing happens"), plus manipulated defaults | expert demonstrations / task success |
| E3 | BabyAI or Crafter through the BALROG harness (public) | published default-action substitution | BALROG default action | none (returns only) |

E1 is the identification testbed. E2/E3 show the effect in the wild and let us manipulate the default.

## 5. Factors (E1, fully crossed unless noted)

- **Models (9 local backbones):** Qwen3-1.7B, Qwen3-4B, Qwen3-8B, Qwen3-14B, Qwen3.5-9B, Llama-3.1-8B-Instruct,
  gemma-3-12b-it, phi-4, SmolLM3-3B.
- **Interface:** feasible-action list on the first turn {absent, present}.
- **Decoding:** free {yes} × enum-constrained {yes, no}.
- **Repair:** {none, generic, feasible-list}.
- **Default policy (counterfactual for fixed histories; separate rollouts for closed loop):** uniform-budget,
  minimum dose, random feasible, balanced-front.
- **Representation:** JSON vector view versus controlled English note.
- **Agent:** direct, M1-tool.
- **Protocols:** fixed-history decisions (64 records from 16 patients) and closed loop (32 patients × 16 visits).

## 6. Metrics

- **Measured score** (what a benchmark would report): mean regret of the executed mixture.
- **Model-attributable score (MAS):** regret restricted to steps the model actually chose, with the harness steps
  attributed to the default; exact per-step conditional regret from the remaining-horizon DP oracle.
- **Harness floor:** score of the default policy alone (no model calls).
- **Valid-action rate**, repair success, default share.
- **Rank stability:** Kendall tau between model rankings under different defaults and interfaces.
- **Non-monotonicity events:** pairs (model A, model B) whose order flips between measured score and MAS.

Uncertainty: patient-cluster bootstrap (E1), episode bootstrap (E2/E3); paired within-record contrasts.

## 7. Deliverables

- LaTeX paper with all tables/figures generated from result files, plus `results.txt`.
- Released harness-audit code and the synthetic/public parts; restricted data stays local.
- Recommendation: benchmarks must report the default policy, the valid-action rate, the harness floor and MAS.

## 8. Resource plan (operator-authorized, recorded in the study ledger)

- Up to 4 A100 GPUs at a time on gc172-177, gc213 (not GPU 1), gc214, gc217; self-terminating LSF jobs only.
- Budget ceilings for this study: 40 allocated GPU-hours, 300,000 model calls, 2e9 tokens; per call ≤12,000 input
  and ≤160 new tokens; greedy; non-thinking.
- Every call goes through the durable reserve-before-dispatch journal; every job through the preflight guard.

---

## Addendum (2026-09-16): additions made during execution

These were added after the first pass of runs, to raise the study from a diagnostic to a publication-grade
measurement. Everything below uses the same models, prompts, tasks and seeds as the arms above; only the stated
factor changes.

### A1. A strong default in the public benchmark (`expert`)

The first BALROG pass swapped BALROG's own default action for a seeded random valid action and for
"repeat the last valid action". All three are *weak* defaults, so the harness floor was 0 in every case and the
honest conclusion was "weak defaults cannot inflate a score". That understates the mechanism: nothing stops a
harness author from choosing a *competent* fallback, and some do.

We therefore added `expert`, which substitutes the action suggested by BabyAI's built-in bot
(`minigrid.utils.baby_ai_bot.BabyAIBot`). The bot is re-synchronised on every environment step with the action
that was actually executed, so it stays consistent with the trajectory even when the model's own actions are the
ones being executed; if it desynchronises or the mission becomes impossible it falls back to the benchmark default
and the fallback is logged.

Measured with the null agent (below), this default's floor is a *perfect* score. It is not a strawman: the
controlled environment's `m1_mpc` default is a real model-predictive planner whose floor is better than every one
of the nine backbones, i.e. a benchmark could ship a default that beats the models it evaluates.

### A2. The null agent (harness floor with no model)

`HA_NULL_AGENT=1` replaces the BALROG client with a stub returning a fixed string outside every action space.
Every executed action is then the harness's, so the resulting score *is* the harness floor. It needs no GPU and no
model, and it is the cheapest possible audit any benchmark could run on itself.

### A3. Thinking-on arm (`__think`)

Reasoning families (Qwen3, Qwen3.5, SmolLM3) open a `<think>` block by default. In that configuration the harness
cannot parse the output, the valid-action rate collapses, and the default policy chooses essentially every executed
action. We run these models both with thinking disabled (`v` near 1) and in their own default configuration
(`v` near 0), because the second is what a user who runs the benchmark out of the box actually measures.

### A4. Compliance sweep (`__cp<p>`)

`HA_CORRUPT_P=p` discards a deterministic, seeded fraction `p` of the model's *valid* actions before execution, as
if the model had emitted an unparseable string. This sweeps the valid-action rate while holding the model, prompts,
tasks and seeds fixed, which is exactly the comparison in Proposition 2: with a competent default, measured score
should *rise* as the model gets worse at producing executable actions. Run against both the expert default and
BALROG's own default, so the sign of the effect can be attributed to the default rather than to the corruption.

### A5. Proposition 3 and `rank_inversion.csv`

Because the measured gap between two models is affine in the default's conditional loss,

    Delta(l) = [v_A * MAS_A - v_B * MAS_B] + (v_B - v_A) * l ,

it changes sign at a computable critical loss `l* = (v_B*MAS_B - v_A*MAS_A) / (v_B - v_A)` whenever the valid rates
differ. `harness_attr.score` now emits, for every model pair and condition, `l*` and whether it falls inside the
range of default losses actually spanned by the four default policies. This turns "rankings are harness artefacts"
from an anecdote about observed flips into a quantitative statement about how many comparisons are decidable by the
harness author.

`rank_stability.csv` additionally reports Kendall tau for the *model-attributable* ranking alongside the measured
one, which is the testable form of the protocol's claim: the measured ranking should move with the default and the
attributable ranking should not.

### A6. Run hygiene

- `balrog_pilot/` holds the first, pilot-grade BALROG pass (5 episodes per task, 60-step cap, and one early
  thinking-enabled smoke run). It is superseded by `balrog/` and is not used in the paper.
- The definitive BALROG grid uses BALROG's own settings: 10 episodes per task and the environment's native step
  budget (`max_steps_per_episode=null`).
- `balrog_failed/` holds an attempted Crafter floor run. BALROG's Crafter path imports the NetHack Learning
  Environment, which is not installed on this cluster, so all episodes errored and produced no data. We did not
  install it, because the shared `balrog` environment was in use by running jobs. The public-benchmark arm is
  therefore BabyAI only; this is stated as a limitation.

### A7. Correction (2026-09-16): the expert default corrupted BabyAI's success verifier

**What was wrong.** The first implementation of the `expert` default constructed `BabyAIBot` on the *live*
environment and kept it synchronised by hooking `EnvWrapper.step`. `BabyAIBot._process_instr` stores references to
the environment's own `ObjDesc` instances, and the bot's planning calls `ObjDesc.find_matching_objs(env,
use_location=True)` on them. On the live environment that re-matches the instruction's target object set against
the agent's *current* position, permanently altering the state the environment's own verifier uses to decide
success. The harness then reported success for trajectories that had not achieved the mission, and the null-agent
floor under the expert default read as a perfect 1.000.

**How it was caught.** Llama-3.1-8B measured 0.400 under the benchmark default and 0.340 under the expert default
while both runs recorded *zero* substitutions. With no substitutions the two runs execute identical actions and
must be identical. Three replicate runs of one unchanged condition were bit-identical (0 of 50 episodes differed),
which excluded server or batching nondeterminism and isolated the patch. Comparing trajectories showed the two runs
diverging at step 1 from an identical step 0.

**The fix.** `_expert_action` now deep-copies `env.unwrapped`, builds the bot on the copy, and reads one suggested
action from it. Nothing the bot touches is shared with the live environment, and the bot is only invoked when a
substitution is actually required, so enabling the policy cannot perturb a run in which it never fires. The
`EnvWrapper.step` hook and the cross-step synchronisation it existed to support were removed. Because the bot is
rebuilt from the current state, it is memoryless; it is given the visibility map it would already have
(`vis_mask[:] = True`) so that it does not re-explore.

**Effect on results.** The corrected null-agent floor under the expert default is **0.60**, not 1.00: the bot
solves `goto`, `open` and `pickup` in full and scores 0 on `pick_up_seq_go_to` and `putnext`, which need progress
carried across steps. The qualitative claim is unchanged and now rests on a credible number --- 0.60 still exceeds
the best score achieved by any of the nine backbones on this benchmark (0.40). Because our expert default holds no
plan across steps, 0.60 is a *lower* bound on what a stateful expert fallback would score.

All expert-policy runs made before the fix are in `balrog_superseded/` and are not used in the paper. Runs under
the `benchmark`, `random_valid` and `sticky` defaults never invoked this code path and are unaffected, as is all
of E1.

### A8. Run-to-run variation of the public benchmark, and what it licenses us to claim

The no-substitution agreement check (`no_substitution_agreement.csv`) asserts something that must hold by
construction: two default policies compared on the same model with *zero* substitutions execute identical actions
and must report identical scores. It is what caught the expert-default bug in A7. After that fix it flagged a
second disagreement --- Llama-3.1-8B reading 0.40 under three defaults and 0.24 under `sticky`, again with no
substitutions anywhere.

This one is not a bug in the harness patch. Repeating an identical condition (same model, default, tasks, seed and
server, nothing changed) gives, over ten evaluations, mean progressions of
0.40, 0.40, 0.40, 0.40, 0.28, 0.30, 0.34, 0.30, 0.40, 0.40 --- a spread of 0.12, reaching 0.20 across conditions
(`run_order_control.csv`). Greedy decoding does not make an LLM-served benchmark reproducible: successive
evaluations sharing a vLLM server disagree, and the number of invalid actions the model emits varies too (one of
the ten repeats produced 22 substitutions where the others produced none).

Consequences we adopt:

- The **null-agent floors are exact**. No language model is involved, and repeats are bit-identical
  (`benchmark` 0.0000|0.0000, `expert` 0.6000|0.6000). Every floor number in the paper is reproducible.
- **Differences among the three weak defaults for models with `v` near 1 are not interpretable** and we do not
  interpret them. They are smaller than 0.20.
- The claims we do make clear that bar by a wide margin: the expert floor at 0.60 against 0.00 for the weak
  defaults; the compliance sweep taking Qwen3-8B from 0.00 to 0.60 while the same corruption under the benchmark
  default leaves it at 0.00; and every model's own score sitting at or below 0.40 against a 0.60 floor.

This is itself a measurement result about the benchmark, and it is the reason the paper reports a noise floor
alongside its effects rather than quoting differences of a few points.

### A9. Second environment, statistical power, and the leaderboard audit (2026-09-17)

**Crafter unblocked.** BALROG's `balrog/environments/wrappers/__init__.py` imports an NLE-only time-limit wrapper
at module scope, so importing *any* environment requires the NetHack Learning Environment, which needs a CMake
toolchain this cluster does not have. That is a packaging bug rather than a real dependency: `NLETimeLimit` is
applied only to NetHack environments and is never instantiated for Crafter or BabyAI. `harness_attr.balrog_patch`
now installs a stub satisfying exactly that import, and the stub raises if an environment that genuinely needs NLE
is constructed, so it cannot mask a real problem. Result directories are scoped per environment in both the GPU
and the CPU job, so a Crafter run cannot land in BabyAI's namespace.

**The mechanism reproduces under a different fallback.** On Crafter the null-agent floor is 0.000 under BALROG's
own default (a no-op) and under `sticky`, but **0.130 [0.123, 0.136]** under a seeded random valid action: random
play unlocks Crafter achievements and the benchmark credits them to the agent. In BabyAI it took an expert bot to
lift the floor; in Crafter the most innocuous fallback anyone might write is enough. Two environments, two
different fallbacks, the same failure.

**Statistical power.** Every BabyAI condition was re-run at 40 episodes per task (200 per condition) under an
`__ep40` tag so the larger runs are never pooled with the 10-per-task ones. This matters for the headline claim:
at 50 episodes the expert floor [0.510, 0.690] overlapped the best model [0.280, 0.540]; at 200 episodes the floor
is **0.600 [0.535, 0.670]** and the best model **0.400 [0.335, 0.470]**, and the intervals are disjoint. The claim
that a null agent outscores every model tested is now statistically separated rather than merely suggestive.

**Leaderboard audit.** Because the floor needs no model, it can be run against a public benchmark's own code.
Under the defaults BALROG actually ships, the floor is 0 on both environments, so its published BabyAI and Crafter
numbers are not inflated. This is a result of measuring rather than an assumption: the same harness scores 0.600 on
BabyAI if its fallback is changed to the expert bot, a one-line edit. The audit costs one CPU run per environment
and no GPU. `published_rates.csv` records, with table locations, the invalid-action rates and no-model floors that
public benchmarks already report.

**Still open.** Five of nine backbones score exactly 0.000 on BabyAI, so for those models the mixture is
degenerate and only the floor term is informative. Crafter model runs (Llama-3.1-8B and Qwen3.5-9B under the
benchmark and random-valid defaults) are in flight to give a complete model-plus-floor mixture in a public
environment where the models are not degenerate.
