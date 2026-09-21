# Execute: finish the remaining fixes, evidence, replay, and manuscript validation

Version: `validation_completion_v1`.
Repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark
Delivery branch: `zt_0921`.
Reviewed result: `c09d55c29f04c12b85fd77532006f22361feb142`.
Reviewed run: `reports/research_completion/completion_20260921T035501Z/`.

## 1. Start now; finish the work, not just the report

The owner instructs you to complete all feasible remaining work in the current
study: production fixes, discriminating tests, actual environment/trajectory
replay, necessary fresh measurements, analysis, and the entire manuscript.
Do not return only a proposal, stop after one passing test suite, or replace a
feasible fix with a limitation paragraph. This is execution authorization for the
work below, without repeated ordinary confirmation.

Read this prompt first, then `PROMPT_RESEARCH_COMPLETION.md`. The previous prompt's
unfinished requirements remain acceptance obligations; this prompt clarifies the
latest defects and takes precedence in a conflict. Historical reports saying
"complete", "closed" or "accepted" are claims to verify, not permission to skip
an obligation. Preserve work already done rather than restarting the study.

There is **no arbitrary deadline, fixed per-job duration, cumulative CPU/GPU-hour
cap, model-call/token cap, or episode-count cap** imposed by this task. Do not
revive the old 24-hour or numerical budgets. Respect actual hardware/scheduler
limits, monitor resources, checkpoint work, and terminate unsafe or stalled jobs.
No cap means permission for useful work, not endless sweeps, blind retries or
running until a favorable result appears.

**Zero additional monetary cost remains mandatory.** No paid APIs, cloud rental,
paid storage, upgrades, extra coding-agent credits, overage or other charges.
Necessary local-GPU evaluation is authorized only on demonstrably no-charge
resources, after the corrected release gate below passes. Do not interpret
"no external service" as proof that institutional compute is free to the owner.

Scope is the existing M1 / agent-harness study, existing models and BabyAI/Crafter.
No new clinical mechanisms, reward changes, split regeneration, unrelated
environment/model searches or training to improve the story. Frozen references,
historical results, original adaptive sources and private-data permissions remain
unchanged. Do not transmit restricted records/prompts to an external assistant.

If cost, permissions or evidence genuinely block a branch, record the exact issue
and continue every safe independent task. Do not repeatedly ask ordinary questions.
Do not manufacture cost evidence or missing trajectories. End as partial if a
required gate cannot pass; do not declare success just because every issue has
a document. Persist `RESUME.md` across platform/session interruptions without
buying credits, resetting ledgers or rerunning completed work.

## 2. Establish a traceable acceptance matrix

Read `AGENTS.md`, README and the required `docs/`, the prior prompt, all latest
completion reports, relevant code/tests and the full manuscript source tree.
Record the actual executing commit, clean/dirty state, dependency locks, platform,
input revisions/hashes and available resources. Preserve unrelated edits in a
new work branch; never force-reset or overwrite somebody else's work.

Create `validation_<UTC timestamp>` with small reports under
`reports/research_validation/<run_id>/` and restricted/raw artifacts under
`outputs/research_validation/<run_id>/` (excluded from Git). Link prior runs by
revision and manifest. Do not overwrite them; corrected results are new versions.

Create `PLAN.md`, `ACCEPTANCE_MATRIX.md`, `ISSUE_TRACKER.md`, `RESUME.md`,
`INPUT_INVENTORY.json`, `resolved_config.json`, `RESOURCE_LEDGER.jsonl`,
`CHANGELOG.md`, and `BLOCKERS.md`. Map **every requirement of both prompts** to:

- actual implementation location and execution command;
- input/expected-output identities and executed evidence;
- a test or independent verification that could detect the specified defect;
- status: not started / implemented but unverified / verified / blocked / not
  identifiable from preserved evidence.

Reopen issues prematurely marked closed. Count documents separately from passed
gates. Treat this review's observations as hypotheses to verify in the current
code, not instructions to force a predetermined finding. Retrospective analyses
and exploratory amendments must stay labeled; freeze fresh-run decisions before
looking at their outcomes.

## 3. Gate Z: establish real zero-charge authority before any new GPU dispatch

The latest cost report explicitly cannot establish institutional chargeback.
`CostEvidence.check()` currently accepts absence of scheduler chargeback fields
as sufficient. That does not establish zero incremental cost. Correct the gate
and its evidence standard before dispatching anything new.

Accept an applicable allocation/account policy, administrative statement, or
explicit allocation-specific confirmation from the responsible human that the
owner will incur **no additional monetary charges**. Record source, date, scope
and applicable account/queue; keep sensitive originals private. The general owner
instruction "must be free" is not itself a confirmation of an allocation's fees.
Prior access or prior executions on the same cluster are not substitutes.

If no applicable evidence already exists, mark live GPU work blocked and continue
all CPU/code/replay/paper tasks. Do not silently label this uncertainty "accepted"
or redefine the owner's requirement as only banning external API fees. This does
not assert that past jobs were charged: report what is and is not established.

Strengthen the scoped release path to fail on missing/unreadable policy, missing
or inapplicable no-charge evidence, mismatched actual host/allocation, unpinned or
incorrect actual model/runtime revision, and non-local inference routes. Validate
the parsed endpoint host rather than a permissive string prefix. Bind the release
to the actual job manifest and verify it at execution, not only submission.
Keep global locks closed and test rejection paths with fakes; no paid call is
needed to test them. Do not acquire other users' credentials or modify billing.

## 4. Gate R: connect random-fallback RNG to the actual episode

In the reviewed tree, `_rng()` reads `getattr(self, "_ha_episode_seed", "na")`,
but the repository contains no assignment of `_ha_episode_seed` to that wrapper.
The evaluator writes `ha_episode_seed` into result records, which is not the same
as initializing the wrapper attribute consumed by `_rng()`.

Trace actual construction/reset/step objects. Bind episode identity before any
fallback call, propagate it through wrappers, and verify it against the seed the
environment actually uses. Reject missing identity in the seeded path rather than
silently using `"na"`. Retain an explicit versioned legacy replay mode for old
artifacts if necessary, never as an unnoticed default for new measurements.

Specify RNG streams for environment, fallback, generation replicate and condition.
Document where streams are shared for pairing and where they intentionally differ.
Use stable derivation, not Python's salted hash, worker ID, file order or wall
clock. Revisit inclusion of raw candidate text in the fallback key: preserve it
only with an explicit rationale because it makes fallback randomness depend on
the particular invalid string. Version any change instead of silently rescoring.

Tests must exercise the actual wrapper path, not only the hash helper:

- the episode identity consumed by `_rng()` is present and correct at the first
  substituted action;
- identical episode/config/replicate reproduces the RNG stream;
- distinct identities derive distinct streams (not necessarily distinct single
  discrete actions, which may coincide by chance);
- worker ordering and resume do not change episode streams;
- missing identity fails, and injected legacy behavior makes the test fail.

Save field-level lineage and a compatibility/impact report. Use actual CPU
environment replays to evaluate the change, including the random null policy.
If retained model-versus-random-floor claims depend on the faulty stream, rerun
the affected paired conditions only after Gate Z passes, or qualify/withdraw
those claims with a precise live-run blocker. Do not automatically rerun all
unaffected models.

## 5. Gate D: investigate the zero-substitution discrepancy properly

The latest BabyAI summaries report **zero substitutions for Qwen3.5-9B in all
three conditions**, but progression 0.350 / 0.3375 / 0.34375. Equal initial worlds
do not establish equal model decisions. These differences cannot be attributed
to a fallback that was never executed.

Join episodes by verified identity. Trace the first divergence through initial
state/RNG, pre-action observation, rendered request/hash, serving/decoding
configuration, raw response, parsed action, execution and post-action state.
Record whether observed differences arise before any possible intervention.
Inspect generation ordering/batching and context reset; do not presume a cause.
Missing raw requests or runtime settings mean a specific unresolved uncertainty,
not proof of nondeterminism or proof of deterministic behavior.

Keep three claims separate:

1. Deterministic environment plus identical action tape reproduces a trajectory.
2. The null/expert policy produces the same outputs on a repeated seeded panel.
3. The live LLM system reproduces outputs and full trajectories.

A check of (1) or (2) does not establish (3). Correct statements that the entire
seeded model pipeline is deterministic solely because a null-policy run repeated.
If saved evidence cannot resolve (3), run a prospectively specified same-condition
replicate on verified free resources with serving order recorded. Distinguish
diagnostic cases selected because they diverged from any generalization sample.
Do not repeat until trajectories agree.

## 6. Gate E: complete real environment replay and pairing validation

Crafter has no expert bot, but it still has benchmark/random fallbacks and needs
the same unused-fallback invariant. Its lack of a planner is not a reason to
omit replay. Implement **actual Crafter** action-tape tests, from identical full
initial state and relevant RNG state, for valid-only actions, null/invalid actions,
reset, termination and deterministic fallback replay.

For BabyAI preserve the actual environment checks already completed and add a
positive tamper control that genuinely changes live state or the success verifier.
Confirm the validator catches the injected change. The fact that the hypothesized
old bug did not reproduce is a legitimate negative result; do not revive that
claim to make a negative control look successful.

Validate pairing on the **final analysis panels**, not just the earlier 40-world
pilot. Reconstructed mission text is not a unique identifier for a complete map.
Compare recorded full-state fingerprints where available, canonical task/seed,
environment/version and reset path, and distinguish verified state equality from
seed-based reconstruction evidence. Include relevant dynamic entities/RNG state
for stochastic environments; keep privileged diagnostics outside model input.

Expected-episode manifests must drive completeness checks. Reject duplicate
identities, silently overwritten generation replicates/conditions, corrupt JSON,
missing progression, incorrect task sets and missing/unexpected episodes.
Do not silently skip malformed files or convert missing data to observed zero
reward. Report failures and partials in denominators and analysis decisions.

Review `paired_analysis.py`: condition keys must include all experimental factors,
including generation replicate, thinking mode and expert variant, rather than
relying on path sorting. Report unmatched cases for every model-floor contrast,
not just within-model contrasts. Write regression fixtures for collisions and
incomplete data; make acceptance fail rather than publish a success-only panel.

For BabyAI's fixed five-task design, justify the uncertainty unit and weighting.
Use task-stratified paired world resampling when estimating a fixed equally
weighted task mixture, or explicitly justify another estimand. Include model and
fallback randomness where the design supports it. Multiplicity and exploratory
comparisons must be declared. "Interval includes zero" means no detected effect,
not equivalence or proof of no effect; equivalence requires a prospectively
justified margin and appropriate analysis.

## 7. Gate T: finish raw replay and semantic validation

The first-action replay does not cover repair replies or closed-loop state
transitions. Counting 2,730 repair requests or 92,160 logged steps is not replay.

Reparse saved repair requests/replies, reconstruct eligibility, requested/executed
actions, repair/fallback source, attempts and error taxonomy. Reconcile expected
versus actual requests, including missing or uncertain dispatches and failures.

Replay the relevant closed-loop episodes from verified initial inputs/configs,
action sequences, environment/noise RNG and state transitions. Independently
recalculate budgets, rewards, regret and aggregate metrics, with exact-oracle
checks on tiny hand-computable cases. Cover each failure mode and boundary.
Use full deterministic replay when feasible; if sampling is necessary because of
actual data availability or resource limits, declare selection and coverage before
inspection and do not imply complete replay. There is no artificial time cutoff.

Reject semantic tampering even after hashes are regenerated: executed actions,
source labels, losses, episode identity, missing records, and coordinated edits to
multiple derived columns. Validate against trusted raw journals/frozen inputs,
not only internal consistency between editable summaries. A nonzero error number
is not rejection: the validator must return a failure and prevent accepted assets
from being generated. Missing private evidence stays blocked; a synthetic fixture
cannot establish that an inaccessible real run passed.

## 8. Gate M: correct the actual theory, paper, and all evidence scope

Read `paper2/sec_method.tex` itself. Despite the last issue tracker saying it was
fixed, it still states that logs and an executable default suffice to identify
the oracle-based regret. State the necessary V*/Q* information or estimation
assumptions in the proposition and its guarantee. Separate accounting for the
source of executed actions from causal attribution and intrinsic model ability.

Remove unsupported bounds: a privileged expert comparator is not automatically
a mathematical upper bound, and rebuilding it each step does not prove it is a
lower bound for every stateful policy. State observed scores and information
permissions instead. Recheck that full-map access is not described elsewhere as
ordinary visible information. Keep the expert exception mixture explicit.

Audit the entire paper for old/new mixing:

- Nine-model historical public results, old noise controls and old compliance
  sweeps were not all rerun in the new two-model paired experiment. Separate
  their panels/settings and uncertainty. Either reproduce a necessary claim on
  valid new evidence or label/narrow/remove it; do not imply all nine were re-run.
- Some source text still says all models use 160 generated tokens, whereas the
  new public preregistration states 512. Verify actual jobs, report settings by
  experiment, and treat any changes as factors rather than matched replications.
- Reconcile expert floor 0.6125 with assertions about exactly three task families
  solved and the other two always failing. Generate per-task results from data.
- Do not equate model-versus-null comparisons with evidence of a fallback effect
  within that model's actual execution. Retain E1 fixed-output interventions as
  a separate evidence source; do not overclaim public causal effects.
- Never infer no inflation from a zero null-policy score, nor universal fairness
  from valid-only score invariance. No independent clinical/causal dose validation
  follows from an all-data-fitted atlas.

For every retained headline provide a claim-to-evidence row: estimand, exact run,
models, tasks, seeds, generation/parser/fallback settings, privileges, metric,
denominator, uncertainty, supporting output and limitations. Correct abstract,
intro, setup, propositions, results, tables, figures/captions, limitations and
appendix together. Remove stale asset references. Use conservative wording when
evidence is genuinely inconclusive; do not rewrite a negative result as success.

Regenerate all numbers/assets from validated inputs with a machine-readable
lineage and tests detecting stale values. Rebuild the PDF and inspect it page by
page with free local tools. Check captions against plotted series, task counts,
intervals, references, missing glyphs, overflows and stale historical claims.
Update README and handoff commands so corrected workflows are discoverable and
the old scorer cannot silently regenerate superseded conclusions.

## 9. Fresh experiment sequence and engineering handoff

Use CPU diagnosis and replay before new model calls. Fix the harness, freeze the
new experiment manifest, then run exactly the conditions needed to close an issue
or support a retained claim. Gate Z must pass for every potentially chargeable
operation. Existing study models/environments only; no paid fallback.

Choose new sample sizes/replicates from desired precision and task/world structure
before outcomes. Counterbalance serving order where useful. Retain failures,
timeouts, truncations and all attempts. Do not pool old and fixed harness versions
without an explicit versioned analysis. Never extend only because an interval is
unfavorable. Negative findings and narrower claims are valid completion outcomes.

Verify isolated locked installation and execution outside the repository working
directory. Replace hard-coded cluster paths in reusable verification scripts with
explicit configuration/CLI inputs. Keep restricted paths out of public-facing
reports. Verify missing inputs/revisions/permissions stop the affected step without
invented substitutes. Test actual commands shown in README, not just an equivalent
internal helper; distinguish same-machine acceptance from another-machine testing.

Maintain append-only ledgers with actual usage and failures. A field hardcoded
to zero in a CPU wrapper is not independently established billing information.
Correct stale status documents, including publication marked both resolved and
open, without editing historical reports in place: issue a current superseding
status linked to them.

## 10. Required delivery and honest completion

Deliver code, tests, resolved configs, input/provenance manifests, resource
records, all corrected summaries, independent metric/replay reports, experiment
designs and raw private traces, claim-to-evidence matrix, regenerated paper/PDF
and visual QA, README/handoff, `FINAL_REPORT.md`, `BLOCKERS.md`, `RESUME.md` and
SHA-256 manifests. Keep raw sensitive material in private staging, not GitHub or
the coding conversation. Preserve old evidence and record which results supersede
it; never overwrite it to hide contradictions or failures.

Every row in `ACCEPTANCE_MATRIX.md` must link to executed evidence, not merely
the name of a document. Include the rest of the prior prompt's requirements as
well as Gates Z/R/D/E/T/M above. Revisit dependencies after each fix; implement
and validate every feasible in-scope remedy instead of leaving it as future work.

Use `complete` only when all applicable gates pass. If a required gate depends on
missing raw logs, unverified free allocation or unavailable access after safe
alternatives, use `partial_with_blockers` and describe precisely what cannot be
claimed. Do not silently accept mandatory unresolved items or promise that every
scientific question is identifiable. A report artifact is not a passed test.

The final human-readable report must distinguish verified fixes, observed new
findings, retracted/narrowed claims, real raw replay coverage, remaining blockers,
free-cost evidence, actual resource use, and manuscript readiness. Do not assert
submission-readiness simply because the PDF builds. Technical readiness is not
authorization to submit a paper.

Publishing this prompt is authorized now. The receiving agent must use only an
independently applicable owner authorization for result commits/uploads; the
previous branch's publication approval is not automatically a blanket new one.
If unavailable, finish local delivery with a sanitized upload-ready allowlist and
mark publication pending without interrupting research. Never upload restricted
raw data, change repository visibility, force-push, or trigger paid hosted CI.

**Start with the acceptance matrix and Gate Z/R. Continue all independent work,
run necessary verified-free follow-ups, and finish the manuscript and validation.
Do not ask again for ordinary confirmation, and do not declare unfinished work done.**
