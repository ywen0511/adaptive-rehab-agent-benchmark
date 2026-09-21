# Next-step execution plan: a 24-hour, zero-additional-cost follow-up

> Latest task: [PROMPT_RESEARCH_COMPLETION.md](PROMPT_RESEARCH_COMPLETION.md).
> Both this plan and the intermediate 20260920 plan below are historical.

> Historical plan for the earlier follow-up. The current owner-directed task is
> [NEXT_STEP_PLAN_20260920.md](NEXT_STEP_PLAN_20260920.md): completion-driven,
> CPU-first correction with a narrowly gated zero-charge GPU diagnostic. It has
> no 24-hour deadline. Do not restart this older GPU queue for that task.

## Start here

Repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark

Branch containing this plan: `zt_0913`.
Reviewed results baseline: `1df6eecef20ea08f645d1f9b1620cc5281e50910`.
Plan version: `followup24_v1`, issued after reviewing those results.

**Instruction to the receiving coding agent:** execute this bounded follow-up when
the project owner directs you to read and execute this file. Deliver a useful report
within 24 elapsed hours, including when inputs, permissions, or compute are missing.
Do not resume the old full-study queue. Do not treat a deadline as permission to
skip validation, incur charges, or label unfinished experiments complete.

This file is a plan, not an implemented command or evidence that any follow-up has
run. Implementation and acceptance of the scoped runner are part of your work.
The original `prompt.md` remains the historical receiving-only instruction.

Read `AGENTS.md`, `docs/PRIVATE_RELEASE.md`, `docs/ORGANIZATION_ACCESS.md`,
`docs/ZERO_COST_HANDOFF.md`, `docs/RUNTIME_HANDOFF.md`, and
`gm_fullstudy_zt_0913/README.md` and `study_code/PLAN.md` inside that directory.
Before implementation edits, also follow AGENTS.md's requirement to read README
and all documents under `docs/`. Preserve their scientific and data-use boundaries.

## 1. Authority and non-negotiable boundaries

The owner's current request is a next-step plan for bounded experiments with no
additional charges. When explicitly instructed to execute it, the receiving agent
may audit, implement narrowly scoped fixes/tests, run the CPU stages below, and run
the specified small local-model experiments **only after the live preflight passes**.
This prospective instruction is not a retroactive waiver of earlier deviations.

- Preserve the reviewed commit, all historical runs, failed attempts, frozen inputs,
  manifests, splits, and source adaptive project. Never repair old evidence in place.
- Do not change M1 equations, exponents, main reward, or add clinical mechanisms.
  No new D=0 experiments; old D=0 results are diagnostic variants, not the main task.
- No training, LoRA, distillation, thinking-mode sweeps, new neural predictors,
  paid APIs, hosted inference, cloud rentals, autoscaling, purchases, or paid storage.
- Do not use the engineering agent's chat/session as the evaluated rehab agent.
  No patient records, hidden plans, parameters, or raw clinical material in external
  Claude/GPT chats, tools, or services. Use the approved local open-weight route only.
- Do not change account permissions, retrieve other users' credentials, or copy
  credentials into code, chat, reports, or logs. Existing official authentication
  may be used solely for authorized private input reads.
- No Git commit/push, HF upload, PR, public release, or paper submission is authorized
  for the receiving agent by this plan. Prepare reviewed output bundles locally and
  return the report; the owner will separately authorize result publication.
- Do not run `ops/pipeline*.sh`, `ops/pipeline_v3.py`, or their queued full matrices.
  Do not kill or alter another user's jobs, node settings, drivers, or environments.

### Live preflight and execution guard

The historical global execution policy stays fail-closed. Do not monkey-patch it,
disable assertions, or call an unguarded backend to evade it. A separately tested,
**narrow phase-specific release path** for this plan may be implemented, without
unlocking legacy/full-study commands. It must check all of the following before
model loading or dispatch, fail on missing/false/mismatched evidence, and be tested
with an injected fake backend first:

1. The owner's instruction to execute this exact plan and its SHA-256 is recorded.
2. The human cluster operator has confirmed an existing allocation is permitted
   and incurs **zero incremental monetary charges**. Access to a GPU or an old job
   log alone is not proof. Record the confirmation source; never self-attest it.
3. Exact device/allocation, model revision, runtime, request-plan hash, isolation,
   remaining budgets, and passing audit/acceptance receipts match this phase.
4. Only the two allowed local model IDs below, fixed stages, and bounded paths are
   reachable. No arbitrary subprocess command, endpoint, model, or training route.

Reuse existing journal/supervision components where practical. If establishing the
release safely cannot fit the deadline, deliver CPU results and the live blocker.
Do not translate this paragraph into a blanket `owner_approved=true` bypass.

## 2. Deadline and shared resource budget

At first execution record `started_utc` and `deadline_utc = start + 24 hours` in an
append-only ledger. Queue time, setup, retries, restarts, and analysis count toward
the deadline. A restart never resets any budget. Finish early if the work is done.

| Resource | Hard upper bound for this follow-up |
| --- | --- |
| Elapsed delivery deadline | 24 hours from first execution |
| New dispatch cutoff | hour 20; reserve final 4 hours for analysis and delivery |
| CPU-only experiments, replay and tests | 4 hours cumulative supervised runtime; <=30 minutes per command |
| CPU parallelism / memory | one compute process, numerical libraries one thread; <=2 GiB aggregate RSS; stream large logs |
| GPU allocation | one authorized healthy A100-class GPU at a time; <=6 allocated GPU-hours total; <=2 hours per job |
| GPU-worker host memory | <=16 GiB total for its process tree, only if the allocation has room |
| VRAM | <=80% of the exclusively assigned device; no sharing with another user's allocation |
| Live model attempts | <=7,200 total, including dev, repair, failures, and uncertain dispatches |
| Model tokens | <=90,000,000 reserved input+output tokens total; reserve before dispatch |
| Per model call | <=12,000 input tokens; <=128 new tokens; no thinking; greedy |
| In-flight inference batch | <=32 requests, reduced if memory/time estimation requires it |

These are ceilings, not targets. Set scheduler walltime plus a process-tree timeout;
track allocated GPU time including loading and crashes, not just generation time.
Do not launch a job whose full reservation exceeds any remaining allowance or the
hour-20 cutoff. Unknown dispatch outcomes retain their full reservations and stop
automatic retry. Preserve completed work and report unattempted requests explicitly.
An exhausted budget means a partial scientific result, not failed diligence.

Suggested order (not a requirement to fill every hour): hours 0-4 evidence audit;
4-8 fixes/tests and CPU diagnostics; 8-16 fixed-history experiment; 16-20 optional
small closed loop; 20-24 analysis, replay, and report. If the early gates take longer,
drop later stages rather than raising limits. Reserve at least 45 minutes of the
CPU budget for final validation. Stop waiting for queued compute by hour 16.

Free public dependencies may be installed in a new isolated environment. Do not
modify the system or an existing Conda environment. Existing GPU environment may
be used read-only after verification; save exact versions and a reproduction spec.

## 3. Inputs, paths, and provenance

Use `configs/remotes.json` and trusted manifests. Expected existing private inputs:
`adaptive-rehab-research/adaptive-rehab-inputs` at
`ba9e1b0b9551f31f19f8ca5a54a3a675bc06a9bd`. Existing historical offline evidence:
`adaptive-rehab-research/adaptive-rehab-runs` at
`01850577ba60388cd5e76da8428129dd69b2bb4b`. The latter does **not** contain the new GM
GPU raw results. Never substitute it as proof that the GPU study is archived.

Locate the actual GM runs through the branch report and operator-supplied local
paths. Do not hard-code the old GM root into new implementation. Never auto-run a
download, training script, or pickle checkpoint simply because a manifest names it.
Use safe data formats; do not deserialize historical `.pt` files for this audit.

Create a new run ID `followup24_v1_<UTC timestamp>` and save:

- Code, tests, schema and configuration: `followup24/` (new, versioned implementation).
- Small English reports: `reports/followup24/<run_id>/`.
- Restricted staging, raw calls, trajectories, per-episode metrics, prior/corpus
  audit details and input plans: `outputs/runs/<run_id>/`, excluded from Git.

Use explicit `Path`/CLI arguments; support a non-project working directory. Snapshot
the exact follow-up source/configs in the restricted run bundle and record SHA-256,
base commit, working-tree diff, interpreter/dependencies, input and model revisions.
Do not claim an uncommitted source snapshot is identified by the base Git commit.

Future destinations, requiring separate owner approval: code and reviewed summaries
to the existing private GitHub project; validated restricted run bundles to the HF
organization's `adaptive-rehab-runs` under a new collision-free prefix. Do not modify
the inputs repository or use the personal model placeholder. No checkpoints are
expected because this plan authorizes no training. Local staging is not remote delivery.

## 4. Stage A: recover and audit existing evidence (CPU, mandatory)

Do not assume the previous review established raw-data correctness. It established
that the published main CSV means match the summary, and identified code concerns.

1. Inventory main runs, no-repair runs, partial constrained runs, atlas plan, priors,
   retrieval corpus, raw first/repair calls, trajectories, episode metrics, actual
   job code snapshots, model manifest, resolved settings and dependency records.
   Classify each required artifact as present/verified/missing/corrupt/unavailable.
2. Reconcile exact code snapshots with each shard and restart. The uploaded
   `agents.py`, `runner.py`, and `llm_vllm.py` differ from main-run provenance hashes.
   This is not itself proof of wrong results; recover the versions that generated
   each segment. Never replace old provenance with today's code hash.
3. Stream-recompute action feasibility, executed units, budgets, mean outcomes,
   action-dependent utility and oracle regret. Verify common exogenous noise,
   reconstruction versus saved outcomes, and row-to-call-to-request correspondence.
   Perform full primary accounting if feasible; otherwise specify the exact audited
   subset and do not describe it as full reproduction.
4. Check the **expected** episode x seed x policy x representation x step matrix.
   An inner join is not a completeness check. Include missing/failed/not-attempted
   counts; assert pair/seed coverage before paired estimates. Partial shards stay
   partial and are not pooled as completed conditions.
5. Recompute summaries and patient-cluster paired intervals where raw data permit.
   Record patient/episode/rollout counts separately. Repeated seeds and multiple
   tasks from one patient are not independent patients. New-task inference is
   conditional on the four selected tasks, not arbitrary unseen-task generalization.
6. Audit self-retrieval using actual source keys, excluded validation membership,
   current-episode parameter injection, and every preprocessing input source.
   Current `Retriever.query()` can return the current episode; a tiny unit probe
   confirms the missing exclusion, but actual frequency must come from real logs.
7. Report first-attempt, repair and fallback contributions separately. Recompute
   total tokens including repair (the old mean-per-call summary uses first-call
   fields only). Do not infer model-only performance from fallback-assisted scores.

Acceptance: an evidence inventory, coverage table, discrepancy log and independently
reconstructed tables, with explicit scope. Missing raw evidence blocks claims of
full replay. Continue code audit/tests; do not silently regenerate missing history
using new model calls. If source identity cannot be reconciled, retain prior numbers
as reported-only, not independently verified.

## 5. Stage B: fixes, tests, and CPU science (mandatory before new model calls)

Implement these in the new scoped follow-up code, importing unchanged M1 components
and reusing existing architecture. Do not replace or overwrite the GM v1 evidence.

### Data and information permissions

- For new priors/corpus use `pool == train AND NOT validation`. Add membership tests.
- Remove current-episode truth injection in the new ordinary-agent condition.
  Keep v1 `+own_fit` only as a labeled historical privileged/idealized comparison.
- Retrieval, if retained for diagnostics, must accept a trusted excluded episode
  key and enforce it. Do not pass that identity to the LLM. Define same-patient
  exclusions explicitly. No new retrieval LLM matrix is required in this plan.
- Preserve original temporal splits and v1 dose grids. Label those grids honestly:
  they use historical temporal-training doses, including patients/tasks outside the
  later policy-training partition. They are part of the fixed simulator design,
  not evidence of strictly training-patient-only preprocessing. A fully refitted
  patient-independent simulator or a new-grid benchmark is outside this follow-up.
- All-data fitted atlas priors remain model-conditional, even after pool filtering.
  Simulated outcomes derived from real records are not real treatment outcomes.

### Engineering acceptance

- Freeze config and plan before calls; reject changed model/config/source on resume.
- Resolve model revision explicitly, never from a mutable `refs/main` at run time.
  Verify file SHA-256, not just sizes. Capture tokenizer/template and decoding.
- Commit raw response and accounting durably before applying its action; join calls
  and steps by stable IDs. Test interruption between every persistence boundary.
  Missing or uncertain calls must stop resume, not be silently skipped/requeried.
- Preserve full original request and repair conversation, raw output, parse reason,
  executed action/source, exceptions, fallback, token counts and model identity.
- Test hidden-parameter/future-data exclusion, both-view equivalence, budgets,
  malformed output, empty responses, timeout, quota exhaustion, and changed records
  rehashed by an attacker. Semantic replay must reject those tampered copies.
- Test missing pair/seed/shard/call detection and first+repair token accounting.
- Verify installation/import and replay from a non-project directory using the
  isolated environment. Document commands actually implemented and tested; do not
  claim the historic GM scripts are already portable.

### CPU diagnostic: does feedback explain M1-MPC's performance?

Use at most 240 result-blind selected atlas episodes, one per patient, across tasks
and original policy splits, with the corrected common prior. Select by deterministic
hash within strata, never by regret. Use two fresh environment seeds per episode.
Compare uniform, balanced-front, fixed-prior planning, posterior-updating planning
and privileged exact oracle at the unchanged 16-visit primary setting.

Fixed-prior and posterior planners must share candidates, initial weights, future-gap
information and horizon. Both may update candidate latent filters; only parameter
mixture-weight updating differs. Verify this distinction with a test. If the existing
planner cannot express it, implement and validate it explicitly; do not use a different
planner or true parameters and label the result a fair feedback ablation.

Report absolute paired feedback gain, remaining regret and patient-level uncertainty.
Do not call a planner that ignores future information value Bayes-optimal. Little
feedback gain supports a prior/allocation explanation; nonzero gain supports feedback
value under this model, not a clinical learning claim. No-noise deterministic policies
need not be resimulated merely to duplicate identical contrasts.

## 6. Stage C: small fixed-history action-interface experiment (conditional GPU)

Goal: separate input presentation from conversion/feasibility burden, repair, and
fallback. This is an exploratory follow-up after inspecting v1, not retroactively
preregistered confirmation. Freeze selection/config before seeing NEW responses.

### Selection and model scope

- Choose 16 atlas episodes from 16 distinct patients, four per original policy split
  where available, balancing task coverage by a deterministic hash rule. Use all
  four original held-out tasks where feasible; document limitations, not hand picks.
- Generate uniform-policy histories under a new seed namespace, sample visits
  0, 3, 7 and 15: 64 canonical records total. Derive all seeds from the typed namespace
  `followup24_v1` and study seed `2026091301`; never use Python's salted `hash()`.
- Fix these histories across all views/protocols/models. At the same record, tool
  output and candidate prior must be identical across arms. Held-out noise is not
  independent clinical validation. These small samples provide exploratory estimates.
- Model 1: existing `Qwen/Qwen3-8B` snapshot
  `b968826d9c46dd6066d109eabc6255188de91218`, non-thinking.
- Model 2: already-local `meta-llama/Llama-3.1-8B-Instruct`, only if its existing license,
  access, complete snapshot hash and serving compatibility can be verified. Freeze
  its full revision before calls. Otherwise omit it and report one-model scope; do
  not download/accept gated terms, substitute another model, or add more families.
- Pin a compatible local runtime and chat template per model. Within each model all
  arms have identical generation settings. No claim of deterministic GPU regeneration;
  replay saved responses, and preserve batch membership/order for numerical auditing.

### Matrix (maximum two models)

Two agents: `direct` and `M1 tool`. Two views: original JSON vector and controlled
English. Four action protocols, **all with the same explicit feasible normalized-dose
list on the FIRST turn**, derived only from visible units/mask/dose_unit:

1. Unconstrained first output, no repair, uniform fallback on invalid output.
2. Unconstrained first output, one generic repair, uniform fallback if still invalid.
3. Unconstrained first output, one feasible-list repair, then uniform fallback.
4. Feasible-enum constrained decoding, no repair; record backend/validation failures
   and apply the same logged fallback. Constrained validity is an interface guarantee,
   not evidence the LLM learned constraints.

This gives `64 records x 2 agents x 2 views x 4 protocols x 2 models = 2,048`
first attempts, plus at most 1,024 repair attempts: **3,072 maximum**. Add at most
16 synthetic development attempts and 16 synthetic repeat/nondeterminism checks
across the entire follow-up; all count in the shared limit. The three unconstrained
arms may share an exactly identical durably saved first reply as a declared paired
branching design; freeze reuse rules in advance and count only actual generation.

The explicit dose list is equal information presented more directly, but changes
the v1 interface. Label this a v2 normalization control; do not attribute a v1-v2
score change solely to representation or pool corrections. Do not compare v1's
closed-loop histories directly to these fixed-history records as paired states.

Score first attempts, repair attempts and executed system actions separately.
For every valid dose compute conditional regret with the same privileged exact
remaining-horizon oracle; true parameters/future gaps remain scorer-only. Invalid
outputs have no invented model-only dose. Record their reasons and fallback scores.
Do not compare valid-only subsets as if random or representative.

For repair versus fallback, score both on the SAME saved invalid first attempt and
record. This identifies its local action effect without downstream-history confounding.
Track off-grid, budget violation, normalized-dose conversion, format, empty/truncated
answer and service errors; conversion labels must be supported by the actual request
and numeric output, not guessed rationale. Test task-instruction and tool copying.

Primary comparisons: language-minus-JSON conditional executed-action regret and
first-invalid rate within each model/agent/protocol; repair-minus-fallback on common
first failures. Report patient-cluster intervals, patient counts, missing pairs,
actual first/repair/fallback proportions and absolute units. No LLM judge.

Stage C passes if journal/coverage/replay pass, not if language is worse. A null,
reversed or small effect is valid. If only one protocol/model completes, describe
that exact subset; do not choose a favorable subset for the headline.

## 7. Stage D: optional small closed loop (only after Stage C integrity passes)

Do not select this stage based on the sign or significance of Stage C's results.
Proceed only if remaining allocation, deadline, input audit and call/token reservations
permit completing a predeclared block. Otherwise omit it and finish the report.

Use 32 different atlas episodes from 32 distinct patients, disjoint by patient from
Stage C, stratified across original splits and tasks by the same result-blind rule.
One new environment seed, horizon 16, unchanged primary grid/budget. Compare direct
and M1-tool, JSON and controlled English, using **protocol 4 only**, and the same up
to two models. Identical feasible-dose lists are supplied in both views. Ordinary
tool priors exclude validation and current-episode truth as in Stage B.

Maximum: `32 episodes x 16 visits x 2 agents x 2 views x 2 models = 4,096` first
attempts; no repair calls. Together with Stage C and dev/repeat this is <=7,200.
Include CPU uniform/balanced-front/corrected M1-MPC/oracle on the same plans and seeds.
Log every trajectory and fallback. Closed-loop histories may legitimately diverge
after actions; compare whole-system outcomes under common exogenous noise, not
identical per-step information once those histories have diverged.

Report absolute utility/regret and the information/compute privileges of each system.
The 32-patient panel is a pilot, not a replacement for the 4,352-episode v1 matrix or
evidence of broad cross-model/clinical generalization. No automatic expansion.

## 8. Reporting, checkpoints, and what changes the recommendation

By hours 4, 8, 16 and 20 (or earlier stage completion), save a brief progress record
with gates, resource totals, discoveries, blockers and the next bounded action.
Do not wait for the owner when unaffected authorized work remains.

Save these English artifacts under `reports/followup24/<run_id>/`:

- `STATUS.md`, `EXECUTION_PLAN.json` (prospective settings, hashes and deadlines),
  `CHANGELOG.md` (exploratory amendments separately timestamped).
- `EVIDENCE_INVENTORY.json`, `DATA_PERMISSIONS.md`, `AUDIT_REPORT.md`,
  `TEST_REPORT.md`, `REPLAY_REPORT.md`, `RESOURCE_REPORT.json`.
- Aggregate `cpu_feedback.csv`, `interface_summary.csv`, `paired_contrasts.csv`,
  and `closed_loop_summary.csv` only when those stages actually ran.
- `FINAL_REPORT.md`, `NEXT_AGENT_HANDOFF.md`, and exact tested commands in `COMMANDS.md`.

Keep record-level plans, raw requests/replies, bootstrap membership, sensitive IDs,
unredacted scientific trajectories, code snapshots and comprehensive manifests in
the restricted `outputs/runs/<run_id>/` staging bundle, with `remote_revision: null`.
Reports link to local artifacts without claiming that another computer has them.
Review reports for patient details and credentials before preparing any upload list.

Final report, due by hour 24, must answer:

1. Which v1 results were independently verified and which remain reported-only?
2. Did self-retrieval occur, what did the prior/data audit find, and which cells are
   affected? Is the missing-data denominator complete?
3. Does posterior learning materially improve over the matched fixed-prior planner?
4. Does representation have a consistent effect after action-interface normalization?
   Is improvement model-driven or fallback-driven? Does tool obedience explain it?
5. What completed, failed, was not attempted, or requires new authority? Exact actual
   GPU/CPU/attempt/token totals; verified free-allocation basis, not an invented bill.
6. Continue, narrow, or pause: support the recommendation with absolute effect sizes
   and uncertainty. Do not choose a headline because it is favorable.

Decision guidance: if representation differences largely disappear with normalized
interfaces, focus the paper on interface/fallback confounding. If differences persist
across the two models and protocols, propose (do not execute) broader validation. If
feedback adds little, avoid portraying this as a difficult parameter-learning task.
If data/provenance remain unresolved, prioritize reproducibility over new compute.
The separate prediction table alone does not establish prediction-to-decision transfer.

Keep old reports/paper snapshots intact. Prepare a revised outline or manuscript in
the new report directory, labeling exploratory follow-up and all-data-atlas limits.
Do not promise LoRA improvement, general failure of existing agents, or clinical value.

**Stop by the deadline and return the final report to the human operator.** Successful
execution of this plan is not approval for a full study, publication, or further GPU
work. An honest partial report with specific blockers satisfies the time-boxed handoff;
it must never be represented as completion of unrun scientific tests.
