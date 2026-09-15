# followup24_v1 Stage C/D final report (both models + exploratory repair-versus-fallback arm)

Run `followup24_v1_20260915T015604Z` (continuation). The Stage A/B run is `followup24_v1_20260914T041103Z`; its
reports are unchanged. The earlier Qwen-only version of this report is superseded by this file. Status: **complete,
local, unpublished**.

- Stage C and Stage D ran on **both allowed models**:
  - `Qwen/Qwen3-8B` @ `b968826d…`
  - `meta-llama/Llama-3.1-8B-Instruct` @ `0e9e39f2…`
- The exploratory no-list arm (amendment 01) ran on both models.
- All 6 integrity gates passed.
- Nothing was committed, pushed or uploaded.

## Authority, scope and provenance

- **Operator authorization:** "I APPROVE ALL", "go", and the 2026-09-15 instruction to finish the second model
  and the repair-versus-fallback comparison. Recorded in `LEDGER.jsonl`. This is not a new owner-issued plan.
- **Zero-charge basis:** the operator's recorded confirmation from the first run.
- **Prospective freeze** (`release.json`, 01:56:25Z, before any response): selection, priors, the 64 Stage C
  records, all first-turn requests, the Stage D plan, prompts, protocols and seeds.
- **Exploratory amendment 01** (`release_amendment_01.json`, SHA-256 `e8c64a56…`, recorded in the ledger at
  04:09:29Z). **Added after the Qwen Stage C/D responses and scores had been seen.** It only adds:
  1. **The second model.** Its license and access are verified: the gated repository is accessible to the host's
     existing Hugging Face login; the license is `llama3.1` (LICENSE and USE_POLICY texts saved); all 12 local
     files match the hub's SHA-256 or blob ids at the pinned revision; no weights were downloaded and no terms were
     accepted by this process.
  2. **The `stage_cx` arm** on the same 64 records.

  Nothing prospective was changed. The amendment is pinned by hash; the launch guard refuses any change or any
  unrecorded amendment.
- **Credentials:** the tokens and keys pasted in chat were **not used or stored**. Azure/hosted models were **not
  used**: they are paid services, and the restricted patient-derived records may not leave the local route.
- **Launch path:** the owner's execution policy was untouched. The narrow guard `followup24/live_release.py` ran
  before every model load. 39 tests passed on the fake backend under CPython 3.11 and 3.12.

## Stage C: fixed histories (16 patients, 64 records, feasible-dose list on the first turn)

Conditional regret of each executed decision, ×10⁻³ reps/s, scaled by the horizon (privileged remaining-horizon
oracle). The uniform action at the same records scores 0.013.

| Model | Agent | JSON | English | English − JSON [95% CI] | Executes tool recommendation (JSON / English) |
| --- | --- | ---: | ---: | --- | --- |
| Qwen3-8B | direct | 3.92 | 4.75 | +0.83 [−0.18, +2.25] | (coincides 45% / 44%) |
| Qwen3-8B | M1 tool | 0.000 | 0.000 | 0 | 100% / 100% |
| Llama-3.1-8B | direct | 0.585 | 1.783 | **+1.20 [+0.41, +2.18]** | (coincides 70% / 55%) |
| Llama-3.1-8B | M1 tool | 0.000 | 0.688 | +0.69 [+0.00, +1.63] | 98.4% / 92.2% |

- **First-attempt validity:** 0 of 1,024 first attempts invalid, across both models and all 4 protocols. No repair
  was triggered.
- **Constrained decoding** changed almost nothing. Llama English p4 − JSON is +1.18 [+0.38, +2.23].
- **Repeatability:** 8/8 repeat requests returned identical text for each model.

## Stage D: closed loop (32 disjoint patients, 16 visits, constrained decoding, list on every turn)

Episode regret ×10⁻³, patient-level bootstrap. 0 fallback steps in all 4,096 LLM steps.

| System | Qwen3-8B | Llama-3.1-8B |
| --- | --- | --- |
| LLM direct / JSON | 34.8 [25.2, 45.4] | 50.0 [25.5, 77.1] |
| LLM direct / English | 45.9 [35.7, 56.9] | 29.2 [22.9, 36.5] |
| **Direct: English − JSON** | **+11.1 [+6.4, +16.7]** | **−20.8 [−45.0, +0.8]** |
| LLM M1 tool / JSON | 0.055 [0.002, 0.146] (copies 100%) | 0.148 [0.007, 0.375] (copies 99.8%) |
| LLM M1 tool / English | 0.343 [0.002, 0.977] (copies 99.6%) | 9.47 [3.98, 15.39] (copies 91.8%) |
| **Tool: English − JSON** | +0.29 [0.00, +0.86] | **+9.3 [+4.1, +15.4]** |

CPU references on the same plans and seeds:

| System | Regret ×10⁻³ |
| --- | --- |
| Privileged oracle | 0 |
| M1-MPC (corrected prior) | 0.055 |
| Balanced-front | 0.571 |
| Uniform | 0.784 |

Integrity for both models: replay passed from saved replies; the noise term agrees across all systems to 6.7e-16.

## Exploratory arm: v1 first turn without the feasible list; repair versus fallback on the same failures

Same 64 records. Protocols: p1x (fallback), p2x (v1 generic repair), p3x (v1 feasible-list repair). Repair is
requested only after an invalid first reply and is scored on that same saved reply and record.

**First-attempt invalid rate and dominant error.** The error label is supported by the numeric output and the request.

| Model / agent | JSON | English | Dominant error |
| --- | --- | --- | --- |
| Qwen / direct | 62.5% | 50.0% | JSON: units instead of normalized dose (20/40); English: other off-grid values (22/32) |
| Qwen / tool | 0% | 7.8% | units instead of dose |
| Llama / direct | 95.3% | 100% | units instead of dose (59/61, 60/64) |
| Llama / tool | 10.9% | 100% | units instead of dose (64/64 in English) |

**Repair versus fallback on common first failures** (both views pooled; per-decision regret difference ×10⁻³):

| Model / agent | Generic repair: success; repair − fallback | Feasible-list repair: success; repair − fallback |
| --- | --- | --- |
| Qwen / direct (n = 72 failures, 16 patients) | 22/72; +0.04 [0.00, +0.08] | 72/72; **+3.06 [+1.70, +5.24]** |
| Llama / direct (n = 125, 16 patients) | 1/125; 0.00 | 125/125; **+4.39 [+2.52, +6.79]** |
| Qwen / tool (n = 5, 5 patients) | 5/5; 0.00 | 5/5; +1.49 [0.00, +3.64] |
| Llama / tool (n = 71, 16 patients) | 1/71; 0.00 | 71/71; **+1.88 [+0.92, +2.98]** |

**Effect of adding the feasible list to the first turn** (Stage C p1 minus p1x, same records, direct agent, both views):

| Model | Invalid rate change | Executed regret change (×10⁻³) |
| --- | --- | --- |
| Qwen | −56 pp [−66, −47] | **+2.81 [+0.95, +5.22]** |
| Llama | −98 pp [−100, −95] | **+1.17 [+0.54, +1.99]** |

## Answers to the plan's questions (updated)

### Q4. Does representation matter after normalizing the interface? Model-driven or fallback-driven? Tool obedience?

1. **Normalization removes invalid actions but not poor decisions.** With the feasible list on the first turn, both
   models were valid on every first attempt and every closed-loop step. Their own choices remain far worse than
   uniform:
   - per decision: 0.6–4.8 versus 0.013;
   - closed loop: 29–50 versus 0.78, i.e. **37–64× uniform regret**.
2. **v1's apparent interface benefits were fallback-driven.** On identical records, adding the list *raises* executed
   regret (Qwen +2.8, Llama +1.2 ×10⁻³ per decision): it replaces a near-optimal uniform fallback with the model's
   own choice. A repair turn never helps. The generic repair rarely succeeds, so it is about equivalent to fallback.
   The feasible-list repair always succeeds but is worse than fallback on the same failures (+3.1 Qwen, +4.4 Llama).
   This is the same mechanism v1 saw in closed loop, now identified within record.
3. **The representation effect is not consistent across models.**
   - **Fixed histories, per decision:** English is slightly worse in both models: Qwen +0.83 (CI includes 0), Llama
     +1.20 (CI excludes 0).
   - **Closed loop, direct agent:** English is worse for Qwen (+11.1, CI excludes 0) but better for Llama (−20.8, CI
     includes 0). The sign flip is driven by a few very high-regret Llama JSON episodes.
   - **Conclusion:** there is no model-general closed-loop representation effect in this pilot.
4. **Tool obedience explains the tool agent.** Its regret tracks how often it executes the planner's recommendation.
   Llama follows the planner less in English (91.8% vs 99.8%), which produces its +9.3 English penalty. Qwen copies
   in both views, with no effect. Language here acts mainly by lowering tool obedience, not by altering planning.
5. **Error taxonomy.** Without the list, the dominant failure is numeric conversion: emitting integer action units
   instead of the normalized dose. It is most extreme for Llama and for English views.

### Q5. What completed, what was not attempted, and exact totals?

**Completed:**
- Stage C × 2 models;
- Stage D × 2 models, plus CPU baselines;
- the exploratory no-list/repair arm × 2 models;
- all scoring, replay and integrity receipts.

**Not attempted:** nothing planned is outstanding for these stages. Repair − fallback for the tool agent in Qwen has
only 5 failures, so it is imprecise.

**Deviations (disclosed):**
- **Llama and the no-list arm were added after the Qwen results were seen** (exploratory, hash-pinned amendment).
- **VRAM:** nvidia-smi peaks of 65,693–65,857 MiB (80.2–80.4%) exceeded the plan's 80% bound by ≤321 MiB, from CUDA
  context overhead on top of vLLM's 0.80 cap. Qwen Stage C was 78.2%.
- **GPU concurrency:** up to 2 GPUs ran at once (operator allowed 4; the plan said 1).

**Totals** (`RESOURCE_REPORT.json`):

| Resource | Used (limit) |
| --- | --- |
| GPU jobs | 6, all on `dcwipphhgc214`, all exit code 0 |
| Allocated GPU time | **0.247 GPU-hours** (6) |
| Model attempts | **6,210** (7,200) |
| Tokens | **20,643,500** (90 M): input 20,538,495, output 105,005 |
| Peak host memory | ≤ 8.0 GiB for all of the operator's processes on the node (16) |
| Supervised CPU (this continuation) | 199.6 s |
| Monetary | $0 incremental: existing on-premises GM LSF allocation; no Azure, API, cloud, purchase or upload |

No project process or job remains. The job `lc2_hold_*` under the same account belongs to another project and was
not touched.

### Q6. Recommendation

**Narrow the paper to interface/fallback confounding, obedience and prior-plus-allocation. Propose, do not execute,
broader validation of the small fixed-history representation effect.**

Following the plan's decision guidance, representation differences largely disappear or flip once the interface is
normalized and fallback is removed from the comparison. The robust, model-general findings are:
1. Simple schedules and prior-based allocation are near-optimal; feedback adds nothing (Stage B).
2. Prompted 8B LLMs choose far worse doses than uniform, with or without valid-action support.
3. Apparent interface and repair benefits come from falling back to a near-optimal default.
4. Tool agents are obedience-dominated.

The per-decision English penalty (+0.8 to +1.2 ×10⁻³) is small and needs more patients and models before any claim.
Nothing supports clinical, causal-dose or "all agents fail" claims.

## Files

**Reports:**
- combined tables: `interface_summary.csv`, `paired_contrasts.csv`, `closed_loop_summary.csv`,
  `closed_loop_contrasts.csv`, `repair_fallback_summary.csv`, `repair_fallback_contrasts.csv`, plus the per-model
  copies;
- receipts: `stage_{c,d,cx}_integrity_<model>.json`;
- ledgers and resources: `LEDGER.jsonl`, `GPU_LEDGER.jsonl`, `CPU_LEDGER.jsonl`, `RESOURCE_REPORT.json`;
- documentation: `TEST_REPORT.md`, `REPLAY_REPORT.md`, `COMMANDS.md`, `CHANGELOG.md`, `NEXT_AGENT_HANDOFF.md`.

**Restricted** (`outputs/runs/followup24_v1_20260915T015604Z/`):
- release records: `release.json`, `release_amendment_01.json`;
- model manifests and the Llama license verification;
- request plans;
- per-model journals, scored records, Stage D steps and baselines;
- job snapshots with source SHA-256 and monitors.
