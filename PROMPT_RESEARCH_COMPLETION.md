# Execute to completion: repair, validate, rerun where necessary, and revise the paper

> Latest continuation: read
> [PROMPT_FINAL_VALIDATION_20260921.md](PROMPT_FINAL_VALIDATION_20260921.md) first.
> It addresses the `zt_0921` review and governs conflicting instructions. All
> unfinished acceptance requirements here remain part of the new task.

Version: `research_completion_v1`.
Repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark
Delivery branch: `zt_0920`.
Reviewed results commit: `0d3d22e011c338c557b1df22e539ad7ae430612d`.
Reviewed audit: `reports/evidence_audit/audit_20260920_20260921T022720Z/`.

## 1. Owner instruction and execution authority

**Execute this task, not another planning-only response.** The owner wants all
feasible remaining corrections, experiments, tests, replay, and manuscript work
completed. Do not stop after the first audit, a passing test batch, a rewritten
report, or a list of future recommendations. Implement and verify the remedies.

There is **no imposed delivery deadline, cumulative CPU/GPU-hour ceiling, model
call/token count ceiling, episode count ceiling, or fixed per-job time limit in
this prompt**. In particular, the previous 24-hour, four-CPU-hour, four-GPU-hour,
4,096-call, 20-million-token and 32-episode limits do not govern this new phase.
Continue as long as useful authorized work remains. This is not an instruction
to waste compute, repeat unchanged failures, or run until significance appears.

**Zero additional monetary cost is mandatory.** No purchases, paid API usage,
cloud rental, paid inference/storage, subscription upgrades or overage. Access
to an account, GPU, credit balance or subscription does not itself establish
that a specific operation is free. Do not spend credits that would incur a
charge, activate trials requiring payment, or buy more agent tokens.

The owner authorizes ordinary implementation fixes, CPU analysis, actual public
environment replay, environment seed/pairing/logging corrections, and necessary
fresh evaluations of the existing study models/environments on verified no-charge
local/institutional GPUs. **Fixing per-episode seeds and rerunning paired public
environment conditions is explicitly in scope.** Do not dismiss that work as
outside a correction phase. No repeated ordinary confirmation is needed.

Read `AGENTS.md` and the historical plans, but this prompt supersedes their
receiving-only, CPU-only, fixed numerical budget and confirmation requirements
for this new task. It does not supersede privacy, immutable evidence, scientific
integrity, account security, or the zero-cost condition. The earlier audit's
`complete`/`next safe action: none` declarations do not close this task.

Scope remains the existing rehabilitation M1 / harness-attribution study and its
BabyAI/Crafter evidence. Do not invent new clinical mechanisms, change the primary
reward or frozen splits, launch unrelated model/environment searches, or begin
training to manufacture a stronger story. New clinical/data-use directions,
public release, paid routes and unrelated studies remain outside this instruction.

### No unnecessary interruptions; no unsafe improvisation

Proceed autonomously on ordinary design/implementation choices and record them.
If an operation requires unavailable access, uncertain billing, a new scientific
direction or missing evidence, stop that operation, log the exact blocker, and
continue every independent safe task. Do not keep asking the owner the same
question, and do not treat silence as additional authority. Do not call a task
blocked merely because implementing its fix takes effort.

Preserve progress across session limits in `RESUME.md`; never bypass a platform
quota or buy credits to keep the session running. No prompt can guarantee that
a hosting platform will keep an agent session alive indefinitely. Resume from
saved work rather than starting over when the existing platform permits it.

## 2. Read the evidence and establish the working state

Read this file, `AGENTS.md`, `README.md`, all `docs/` required by AGENTS, both
earlier next-step plans, the reviewed audit's reports/configs/ledgers, relevant
`reports/harness_attr/` and `reports/followup24/` evidence, `evidence_audit/`,
`harness_attr/`, relevant environment/runtime code and tests, and all `paper2/`
sources used in the manuscript. Read before changing implementation.

Record current Git status, code commit, lock files, package versions, platform,
available allocations, input revisions and hashes. Preserve unrelated edits;
create a new work branch from the delivered result branch without resetting or
overwriting somebody else's work. Preserve all historical results, failures,
manifests and reviewed manuscript versions. Never edit frozen `reference/` data
or the source adaptive project. Required additions use independent provenance.

Create a fresh `completion_<UTC timestamp>` run, linked to previous run IDs:

- `reports/research_completion/<run_id>/`: small, reviewable reports and summaries.
- `outputs/research_completion/<run_id>/`: private/raw staging, excluded from Git.
- Source/tests/configs stay in the existing architecture; do not rebuild the
  project from scratch or leave fixes disconnected from the production path.

First save `PLAN.md`, `ISSUE_TRACKER.md`, `INPUT_INVENTORY.json`,
`resolved_config.json`, `RESOURCE_LEDGER.jsonl`, `CHANGELOG.md`, `BLOCKERS.md`
and `RESUME.md`. An inventory records source, version, SHA-256, availability,
sensitivity and intended use, without credentials or exposed patient material.
Preserve earlier ledgers; link, do not reset or rewrite them.

Every issue needs an ID, code/report location, supporting evidence, proposed
remedy, dependencies, executed commands, validation and explicit status. Mark
old-data analyses retrospective. Freeze fresh-run hypotheses, seed selection,
sample sizes, endpoints and stopping rules before outcomes are inspected.
Timestamp exploratory amendments rather than rewriting the initial plan.

## 3. Zero-cost operation and resource safety without arbitrary time caps

Use the existing included coding session and documented no-charge computing
resources. Never use its chat as the evaluated research model. Restricted data
must not be transmitted to Claude/GPT or other external model services.

Before GPU work, record verifiable evidence that the assigned machine/queue
incurs no incremental monetary charge, its permissible hardware allocation,
runtime/weight revisions and the proposed scientific workload. Historical access
alone is not proof. If free status cannot be established, complete CPU/code/paper
work and report the GPU branch blocked; do not submit jobs speculatively.

Build a phase-specific, fail-closed release path using the existing policy
architecture. This instruction supplies research authorization, not evidence of
free billing. Keep global live-operation locks in place; do not remove checks or
flip global booleans to bypass them. Test rejection of missing cost evidence,
unauthorized destinations/models, missing allocation and prohibited paid routes.
Do not inherit old study queues or their permission scope blindly.

Estimate and log each job's purpose, workload and expected resource usage before
launch; record actual use, errors, retries and partial outcomes afterward. Use
only assigned resources and honor real scheduler/account limits and other users.
Adapt concurrency, memory/VRAM use and batch size to measured capacity. Monitor
the full process tree and disk growth. Terminate hung/runaway jobs on an explained
no-progress or safety condition; a scheduler time limit may require checkpointed
continuation, not declaring the science finished. Do not fill disks or erase old
evidence to make room. Numerical analyses should avoid accidental thread explosion.

No new artificial cumulative budget is needed, but each extension must address
an open question. Choose sample sizes by precision/power and the required unit
of replication, not desired significance. Repeated failures require diagnosis or
a changed remedy, not blind resubmission. No endless sweeps or optional stopping
based on a favorable result. Install free dependencies only in isolation.

## 4. Correct the statistics and independently reanalyse

### S1. Fix Kendall tau-b, then recompute every dependent result

`evidence_audit/selection.py::kendall_tau_b` currently mishandles pairs tied in
both rankings. The reviewed implementation returns 2/3 for identical rankings
`[1,1,2]` and zero for two constant rankings; the required results are 1 and
undefined, respectively. Prefer a tested library implementation in the locked
environment, or prove equivalence against one over exhaustive small examples.

Test perfect agreement/disagreement, ties in one/both rankings, constant ranks,
missing/non-finite values, one model, permutations and declared tie tolerance.
Do not use only a loose boundedness assertion as proof of correctness.
Recompute all cross-interface agreement statistics, paired-bootstrap differences,
intervals, tables, macros, figures and prose. Do not assume the old conclusion
survives the correction; report what changed and what did not.

### S2. Repair cluster-bootstrap and rank-flip edge cases

Both bootstrap implementations construct variable-sized patient resamples and
truncate them to a minimum width. That silently drops records if cluster sizes
differ. Handle unequal cluster sizes correctly or reject unsupported input
explicitly; document patient-weighted versus record-weighted estimands. Tests
must include unequal cluster sizes, duplicates, missing cells and inconsistent
record-to-patient mappings, not just the current equal-size panel.

Recompute actual-default contrasts holding saved outputs and states fixed. Keep
the denominator explicit: condition, agent, view, model pair and default pair.
These contrasts overlap and are not independent replications. Validate complete
panels and missingness rather than silently skipping missing results.

The current bootstrap uses `sign(b1) != sign(b2)`, which can count a tie versus
non-tie as a reversal. Use strictly opposite nonzero signs under the declared
tolerance, consistent with the point estimate. Report ties, undefined replicates,
effective replicate counts and sensitivity. A bootstrap flip frequency is not
automatically a multiplicity-controlled significance claim. Recheck the reported
284/2,592 observed and 115/2,592 qualified contrasts instead of copying them.

Strengthen the common-constant-loss regression: merely showing a threshold differs
from an all-state mean does not demonstrate an incorrect reachability decision.
Construct a case where the old rule and actual implemented-default scoring disagree,
and assert that outcome explicitly. Keep the old 37% result retired unless a
new valid, clearly labeled analysis supports a different statement.

### S3. Keep estimands and information permissions explicit

Distinguish valid-only loss, fallback loss on invalid states, default loss on all
fixed states, complete null-policy return, and unconditional source contributions.
Do not substitute one for another. Handle zero validity with NA plus coverage,
not a perfect score. Report common-valid comparisons with their selected coverage;
they still do not identify intrinsic full-panel model ability.

Exact regret requires the relevant V*/Q* oracle or justified estimates. Generic
step logs plus an executable fallback do not suffice. Correct the proposition,
not only the limitations. Separate executed-action accounting from causal credit
attribution. Repair needs first-model / repair / terminal-default categories.
For stochastic dynamics the action-gap telescoping result is in expectation;
do not substitute a sampled successor into a nonnegative-gap identity.

Do not use a zero null-policy return to assert published scores cannot be inflated:
the model's failure states have a different distribution. A privileged expert
controller is a privileged comparator, not automatically a mathematical upper
bound, nor does memorylessness prove a lower bound against every stateful policy.

### S4. Reconcile actual calls, reused scores and failures

Count request IDs, attempts, saved replies, first actions, repair actions,
timeouts/uncertain dispatches, scored cells and independent patients separately
from durable journals. Protocol/default rescoring is not another model call.
The audit says 20,736 distinct first calls, while its replay and request-generation
logic imply 6,912 first replies. Historical fixed-journal integrity summaries sum
to 9,642 attempts including repairs; verify all counts from journals rather than
treating either summary as definitive. Likewise reconcile six ledger entries
versus the reported seven jobs. Preserve failed attempts and partial denominators.

## 5. Validate the new public-environment explanations before relying on them

### E1. Establish real episode identity, not just observation similarity

Recheck the reported five BabyAI configurations and eight Crafter worlds from
raw artifacts and the exact environment reset/worker implementation. A repeated
partial text observation does NOT establish an identical full world. Identify
the actual reset seed, environment instance, RNG state/version, task/mission and
full initial-state/map identity where accessible. Keep privileged state hashes in
trusted evaluator diagnostics, never in the evaluated agent's input.

If old logs only support groups of identical observations, label them that way;
do not call them proven distinct worlds or an exact effective sample size.
Repeated stochastic model runs can estimate within-world variability even though
they add no new-world coverage. Separate world, task, model-generation and
fallback-policy randomness. Do not say all repeats provide no information.

Episode-weighted and equally world-weighted means answer different questions.
Changing 0.130 to 0.097 is not automatically a correction of the same estimand.
Report weighting and sampling assumptions, justified uncertainty and sensitivity.
Do not infer effective n solely from task-family count. If the old worlds cannot
be recovered, withdraw unsupported independent-world intervals and mark the
limitation instead of fabricating identifiers.

### E2. Correct the divergence diagnosis

`evidence_audit/divergence.py` compares same-index Action/Observation fields, but
does not establish their pre-/post-action timing or full-state/RNG identity.
Document the trajectory schema and align pre-action observation, request, response,
executed action and post-action observation before classifying a first divergence.
Run index alone is not proof of paired worlds.

Identical actions with different observations establish a trace difference, not
by themselves its mechanism. Investigate reset seed, worker assignment/completion
order, stochastic transitions, parser and server behavior separately. Establish
any claimed worker-order cause through code plus reproducing evidence. Do not
rule out all decoding variation from a step-zero environmental mismatch.
When required fields are absent, report the precise uncertainty.

### E3. Fix and instrument the actual environment path

Implement explicit per-episode seeds and paired condition assignment independent
of worker completion order. Derive RNG streams reproducibly from stable episode
IDs, environment/task, generation replicate and policy stream; never Python's
salted hash or a global completion counter. Include episode identity in random
fallback seeding. Shared environmental randomness must remain paired where the
simulator supports it; document where action-dependent trajectories prevent this.

Persist initial-state/seed identities, observations or hashes, prompt versions,
model/tokenizer revisions, decoding settings, raw responses, parsing, requested
and executed actions, sources, failures, termination and step ordering. Account
for every expected episode including failed/missing episodes.

Instrument expert exceptions: distinguish deliberately chosen benchmark actions
from exception-triggered fallback-of-fallback, record sanitized exception type
and reason, and preserve the denominator. Do not retroactively claim old missing
exception frequencies are recovered. Test deep-copy isolation against actual
environment state and success verifier; ensure hidden map access stays labeled.

### E4. Perform actual CPU environment replay

Install/build available free dependencies in isolation where feasible. Execute
saved/scripted valid-action tapes in real BabyAI and Crafter environments, from
identical complete initial states and RNG states. Unused fallback configurations
must not change the trace. Also exercise null clients, invalid actions, expert
exceptions, unsupported missions, termination, resets and seed repeatability.

The existing synthetic test only compares loss arrays; it does not exercise the
environment, the expert's deep copy, or the verifier. Keep that unit test, but do
not substitute it for integration replay. Save real replay traces and hashes.
If a dependency genuinely cannot be built, record commands/errors and exhausted
free alternatives, then continue the other environment and independent work.

## 6. Run necessary fresh, free evaluations after fixing the harness

Fresh paired measurement is explicitly authorized when needed to resolve the
above issues. It is not sufficient to diagnose bad pairing and leave its repair
and verification as a recommendation. Do not rerun the known-broken configuration
as though more episodes would fix it.

First pass CPU, semantic-integrity and free-compute release gates. Then create a
new versioned experiment manifest with genuinely distinct initial configurations,
paired seeds/conditions, preregistered primary endpoints and scientifically
justified replication. Distinguish held-out new configurations from reused ones;
neither constitutes clinical validation of the all-data-fitted atlas.

Prioritize the affected Qwen3.5-9B and Llama-3.1-8B public-environment comparisons.
Expand to other models already in the nine-model study when required to support
a retained across-model claim; otherwise narrow that claim rather than pretending
two models validate nine. No arbitrary model-call/episode ceiling applies, but
every batch needs a purpose and prospective analysis plan. Do not add unrelated
backbones/environments or train a model just to extend the run.

Use matched historical settings for direct replications. If changing token limits,
thinking mode, prompts, quantization or parser behavior, declare it a separate
factor; truncated reasoning under a short cap is not proof of poor reasoning
ability. Keep vector/language comparisons information-matched and same-model
where claiming representation effects; different systems support different claims.

Include the relevant original default, corrected alternative default, null policy
and no-substitution control; compare privileged experts separately. Plan repeat
generation only to estimate within-world variability. Counterbalance serving
order when appropriate and retain that schedule. Pair by true episode identity,
not file/run order. Determine sample sizes by desired precision or power before
outcomes, including cluster structure and multiple comparisons. A negative or
inconclusive result is an acceptable scientific answer.

If old E1 raw evidence has an implementation/measurement error that cannot be
fixed by rescoring, rerun only the affected approved E1 conditions on the existing
private local infrastructure, preserving its input permissions and scientific
design. Do not expose patient prompts or hidden parameters to external models.

Record actual CPU/GPU allocation time including startup, requests/attempts/tokens,
errors, quotas and provenance. A free GPU branch with unverified cost remains
blocked; no paid fallback is allowed. Continue all nonblocked tasks regardless.

## 7. Finish replay, validation and the engineering delivery

Extend saved-output replay beyond first-action parsing to repair replies and
representative closed-loop trajectories covering every failure category. Derive
actions, budgets, transitions and regret from verified inputs, not only from
already-scored columns. Verify the V*/Q* evaluator independently on tiny exact
cases and reconcile complete-episode totals with saved metrics.

Upgrade tamper tests to a real validation failure: modify action/source/loss,
recompute hashes, and require the validator/entry point to reject the artifact.
Testing merely that a reported error statistic becomes nonzero is insufficient.
Check maliciously consistent edits across multiple derived fields against trusted
inputs/journals. Missing/corrupt inputs, missing policy files, absent revisions,
incomplete journals and failed episodes must never silently pass.

Fix resource/guard weaknesses found in the audited code: missing policy currently
can pass, in-process GPU visibility is only set with `setdefault`, the reproduce
entry point is not necessarily wrapped by time/memory supervision, RSS accounting
does not traverse all descendants, a reservation is not actually persisted before
dispatch, and concurrency/disk safeguards must be real rather than prose. Verify
these observations and implement appropriate safeguards without reintroducing
arbitrary overall time/compute caps. Do not equate hidden CUDA visibility or a
hardcoded zero-cost ledger field with proof of no external API charges.

Connect corrected analysis to the documented production workflow. Legacy scoring
may be retained for exact old-run reproduction, but clearly version/deprecate it
and prevent current manuscript generation from silently selecting old estimators.
Test clean isolated installation, non-repository working-directory execution,
documented commands, and fixture plus real-artifact paths. Report platform limits
honestly; a same-host test is not another-machine validation.

Make public-environment replication counts/means/intervals computed outputs, not
hardcoded constants in `evidence_audit/corrected_assets.py`. Preserve a machine-
readable lineage from each manuscript number to input hashes, analysis version
and output row. Add a consistency test for generated tables/macros/captions.

## 8. Revise and verify the entire manuscript, not isolated paragraphs

Update abstract, introduction, method/propositions/proofs, experiments, results,
discussion, limitations, appendix, tables, figures, captions and generated macros.
Keep a claim-to-evidence matrix with old claim, new result, uncertainty, support
level and location. Recompute rather than manually edit numerical conclusions.

At minimum fix these known inconsistencies:

- Main text withdrew disjoint-interval conclusions but `tables/crafter.tex` and
  the `fig_floor_vs_models` caption still retain them. Remove/regenerate stale
  assets and captions, not just add a disclaimer elsewhere.
- The method still says logs plus an executable default identify oracle regret;
  state the missing V*/Q* requirement and limits of causal attribution.
- A zero null-policy score still implies uninflated published scores in the text;
  remove that invalid inference.
- Expert access is called both ordinary visibility and privileged full-map
  access; fix information permissions everywhere and avoid unproved bounds.
- Integrity prose claims fully paired noise and journal replay more broadly
  than the actual E1/public-environment coverage. Match each claim to its scope.
- The 20,736 distinct-first-call count and the old/public-world sample sizes
  must match independently verified inventories and replication definitions.
- Clarify SEM versus a confidence interval and the weighting behind the new
  Crafter mean. Do not label mean +/- SEM as a 95% interval.
- Do not present new tau-b results until corrected and recomputed. Do not use
  MAS invariance as evidence of universal fairness or intrinsic ability recovery.

Revisit novelty assertions against primary sources where necessary; do not invent
citations or pay for access. Scope the paper to supported harness effects and
diagnostics. No claim that all agents fail, all benchmarks are inflated, or the
simulator validates clinical treatment follows from these data.

Compile the final manuscript using a free isolated/local toolchain. Inspect the
rendered PDF for stale graphics, clipping, references, table readability and
contradictory captions. Check every included asset and regenerate figures from
the final evidence. If genuinely blocked, record the toolchain failure and retain
the unmet compilation gate; do not call an uncompiled manuscript fully verified.

## 9. Required deliverables, handoff and completion

Maintain all deliverables in the new report/staging directories with provenance:

- Issue tracker, initial plan and amendments, resolved configs, resource/call
  ledgers, input inventory, code/dependency revisions and SHA-256 manifests.
- Corrected metric specification, paired reanalysis, tie/missingness/coverage
  diagnostics, actual request counts and reconciled denominators.
- Episode identity/seed audit, worker-order investigation, raw replay diagnostics,
  exception/fallback accounting and CPU integration traces.
- Fresh experiment design, zero-charge evidence and release checks, run manifests,
  outcomes/uncertainty and full failure records, or precise blocked prerequisites.
- Unit/integration/semantic-tamper/regression reports, independently recalculated
  metrics, complete reproduction commands and clean-environment acceptance.
- Claim-to-evidence matrix, consistent generated manuscript assets, compiled PDF
  and visual QA, or explicit unmet gates; README and agent-handoff instructions.
- `FINAL_REPORT.md`, `BLOCKERS.md`, `RESUME.md` and final manifest.

Current private artifacts belong in private staging, not GitHub simply because
they are CSVs. Preserve prompt/action/failure traces for authorized local replay;
never put raw restricted material or credentials into the coding conversation.
Document which artifacts are local, already remote, or newly published. Do not
claim local delivery is a verified remote upload.

The present request authorizes publishing this **prompt and routing notes** to
the existing private GitHub repository. Result pushes/HF uploads must use any
separately applicable owner authorization and existing approved destinations;
otherwise prepare a sanitized, upload-ready allowlist and report publication
pending without interrupting the research. No public release, force-push,
historical overwrites or paid/automatic hosted CI. Do not fabricate an upload
receipt or invent new repositories to bypass permissions.

### Completion gate: evidence, not number of documents

Before ending, revisit every issue and follow each dependency through its fix,
validation, affected reanalysis and manuscript update. A renamed limitation may
correct a claim but does not replace an implementable logging/seeding/statistical
fix. Do not leave feasible work as a future recommendation.

Use `complete` only if all applicable gates actually pass. Remaining required
gates mean `partial_with_blockers`, with the exact unavailable evidence/resource
or authority, attempted safe alternatives and consequences for the paper.
Use `blocked_no_safe_work` only when no independent authorized progress remains.
The presence of an artifact for each checklist item is not proof of completion.

The final readable report must distinguish:

1. What was fixed in production code versus only described or diagnosed.
2. What was actually run, reconstructed or independently validated.
3. Which headline claims survived, changed, were withdrawn or remain uncertain.
4. Which results depend on new data versus retrospective rescoring.
5. Actual costs/resource use and the evidence supporting the zero-charge route.
6. What remains genuinely blocked, and whether the paper is submission-ready.

**Start now. Work through all feasible stages, including the necessary no-charge
evaluations and whole-paper revision. Do not ask again for ordinary permission,
do not stop at the former time limits, and do not report incomplete work as done.**
