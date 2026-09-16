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
