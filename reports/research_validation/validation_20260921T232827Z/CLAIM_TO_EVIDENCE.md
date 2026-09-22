# CLAIM_TO_EVIDENCE — every retained headline, with what supports it

Run `validation_20260921T232827Z`. One row per retained headline claim. A claim with no row here is
not a retained claim.

---

## C1. On BabyAI both models score below the harness's own expert fallback

| Field | Value |
| --- | --- |
| **Estimand** | Mean difference in episode progression between the model and the null-agent expert-fallback floor, over the population of worlds the seed base defines, equally weighted across the five task families |
| **Run** | `harness_attr_20260916T034836Z`, conditions tagged `__ep32__seedc20260921r0__rngv2__cfix` (+ `__rep1`) |
| **Models** | Qwen3.5-9B, Llama-3.1-8B-Instruct, pinned revisions, local vLLM on loopback |
| **Tasks / worlds** | 5 BabyAI task families × 32 per-episode seeds = **160 paired worlds**; every condition on the same worlds |
| **Seeds** | episode seed = SHA-256(`c20260921`, env, task, episode index, replicate 0), truncated to 32 bits |
| **Generation** | greedy, `max_tokens=512`, thinking disabled |
| **Parser / fallback** | BALROG's own parser; fallback RNG **v2** with episode identity bound at environment construction |
| **Privileges** | the comparator (expert fallback) is given the environment's full visibility map, which the agent never receives. The models receive no privilege |
| **Metric** | episode progression as BALROG computes it |
| **Denominator** | 160 worlds per condition per run; 2 runs per condition; 0 episodes missing, corrupt or excluded |
| **Uncertainty** | paired bootstrap, 2,000 draws, seed 20260920; worlds resampled **stratified within task**; replicate index resampled so live-pipeline run-to-run variation is inside the interval |
| **Result** | Qwen3.5-9B **−0.256** [−0.306, −0.206]; Llama-3.1-8B **−0.244** [−0.294, −0.194] |
| **Supporting output** | `ENDPOINTS_v2.json`, `ASSET_LINEAGE.json`, `paper2/tables/babyai_paired.tex` |
| **Limitations** | Not a causal claim about either model: the fallback executed 0 times (Qwen) and 23 times (Llama) inside their own runs, so this compares a model against a separately run policy. The comparator is privileged, and it fails on 87.4% of its invocations, so the floor is itself a mixture of expert and benchmark-default actions |

---

## C2. The expert fallback solves three BabyAI task families outright with no model

| Field | Value |
| --- | --- |
| **Estimand** | Per-task-family mean progression of the null agent under the expert fallback |
| **Run / seeds / parser** | as C1, null-agent condition (no model, no GPU) |
| **Denominator** | 32 worlds per family, 160 total; none excluded |
| **Result** | `goto` 1.000 (32/32), `open` 1.000 (32/32), `pickup` 1.000 (32/32), `pick_up_seq_go_to` 0.062 (2/32), `putnext` 0.000 (0/32); aggregate **0.6125**, which is exactly the mean of those five |
| **Supporting output** | `paper2/tables/floor_by_task.tex`, `ASSET_LINEAGE.json` |
| **Limitations** | The earlier statement that it "fails the other two" was wrong — one is solved occasionally. The planner is privileged and raises on 87.4% of invocations, whereupon the benchmark default is executed |

---

## C3. Under its own shipped default the floor is near zero, but not exactly zero

| Field | Value |
| --- | --- |
| **Estimand** | Null-agent mean progression per fallback policy |
| **Result** | BabyAI: benchmark **0.013** [0.000, 0.031], sticky 0.013, random-valid **0.100** [0.056, 0.144], expert **0.613** [0.600, 0.631]. Crafter: benchmark 0.000, sticky 0.000, random-valid **0.112** |
| **Denominator** | BabyAI 160 worlds; Crafter 128 episodes |
| **Uncertainty** | as C1 (BabyAI stratified within task; Crafter unstratified, single task) |
| **Supporting output** | `paper2/tables/leaderboard_audit.tex`, `PAIRED_RESULTS_v2.json` |
| **Limitations** | The non-zero BabyAI benchmark floor is visible only because episodes are now seeded individually; at a single fixed seed it was exactly 0. A zero floor does **not** license inferring that a published score is uninflated — it says only that this particular default earns nothing on these worlds |

---

## C4. The live pipeline does not reproduce across identical runs

| Field | Value |
| --- | --- |
| **Estimand** | Share of worlds on which two runs of one condition, on identical worlds, agree |
| **Design** | prespecified in `PREREGISTRATION_v2.md`; two runs per condition, same seeds, dispatch index / pid / start time / duration recorded per episode |
| **Result** | Outcome disagreement: Qwen3.5-9B **2/160**, Llama-3.1-8B **12/160**. Executed action sequence: **39/160** and **126/160** |
| **Denominator** | 160 worlds; action comparison over worlds where both runs saved a trajectory |
| **Supporting output** | `ENDPOINTS_v2.json`, `GATE_D_REPORT.md` |
| **Limitations** | The cause is **not identified**: raw requests, responses and batch composition were not recorded for these runs. Batching changing floating-point reduction order is consistent with the pattern but is not evidenced here. The null-policy panel *is* exactly reproducible (160/160), which is a different claim |

---

## C5. Getting worse at formatting can raise the measured score

| Field | Value |
| --- | --- |
| **Estimand** | Measured progression as a function of a deliberately forced invalid fraction, model and worlds held fixed |
| **Run** | E2 compliance sweep, **historical** runs — *not* re-run on the corrected harness |
| **Result** | Qwen3-8B rises from 0.00 to 0.60 as half its valid actions are discarded under a competent default; unchanged under BALROG's own default |
| **Supporting output** | `paper2/tables/balrog_sweep.tex` |
| **Limitations** | Historical panel, fixed environment seed, one world per task family; its intervals are pseudo-replicated and are presented with that caveat. It was **not** re-measured in this phase, and it is the causal evidence for the mechanism precisely because the substituted fraction is set deliberately rather than observed |

---

## C6. On Crafter one model scores below the random-valid floor

| Field | Value |
| --- | --- |
| **Estimand** | Mean difference in progression between the model and the null-agent random-valid floor, over the worlds the seed base defines |
| **Run** | conditions tagged `__ep128__seedc20260921r0__rngv2__cfix` (+ `__rep1`), i.e. fallback RNG v2 **and** the configured seed delivered to `crafter.Env` |
| **Worlds** | **128 paired**, every condition on the same worlds; 2 runs per condition on identical worlds |
| **Generation / parser / fallback** | greedy, `max_tokens=512`, thinking disabled; BALROG's parser; seeded random-valid fallback on the corrected stream |
| **Privileges** | none on either side |
| **Denominator** | 128 worlds per run, 2 runs; none missing or excluded (the analysis refuses a condition below the preregistered size) |
| **Uncertainty** | paired bootstrap, 2,000 draws, seed 20260920, unstratified (one task); replicate index resampled |
| **Result** | Qwen3.5-9B **−0.022** [−0.037, −0.008] — below the floor, interval excluding zero. Llama-3.1-8B **+0.073** [+0.056, +0.092] — above |
| **Supporting output** | `ENDPOINTS_v2.json`, `ASSET_LINEAGE.json`, `paper2/tables/crafter_paired.tex` |
| **Limitations** | This claim was **withdrawn earlier in this same run** and is reinstated only on the re-measurement; the point estimate is about half the original, which had been inflated by the fallback-RNG defect. Crafter does not reproduce *within* a world (identity-hashed set iteration), so the pairing is at reset and within-world variation is carried by resampling the two runs. Qwen3.5-9B executed 1 substitution across 128 episodes, so on its side this is a comparison against a fallback-only policy, not a fallback effect inside its own execution |

---

## Withdrawn — no row, and no restatement

| Claim | Disposition |
| --- | --- |
| Pre-correction Crafter model-versus-floor figures | **withdrawn and not restated.** Those conditions never shared worlds. The reinstated claim (C6) rests only on the re-measurement |
| "32 paired Crafter worlds" | **withdrawn** — the pairing was bookkeeping the environment ignored |
| Per-episode seeding makes the public runs exactly reproducible | **narrowed** to the null policy (see C4) |
| Logs plus an executable default identify the oracle-based regret | **withdrawn** — `L = V* − Q*` requires the oracle; stated as a remark in the method |
| Privileged expert as an upper bound; memoryless expert as a lower bound | **removed** — observed scores and permissions reported instead |
| Live-environment planning corrupted the success verifier | **withdrawn** — not reproducible across 40 worlds |
| Closed-loop expected utility and regret | **not independently verified** — the privileged atlas is not retained, so they cannot be recomputed from preserved evidence |
