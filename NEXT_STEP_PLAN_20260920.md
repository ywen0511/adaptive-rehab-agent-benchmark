# Execute now: zero-cost evidence audit and scientific correction

Version: `audit24_v1_20260920`.
Repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark
Delivery branch: `zt_0917`.
Reviewed scientific baseline: `936e627225a040ea99b5d1d655642d848149a535`.
Primary evidence: `reports/harness_attr/harness_attr_20260916T034836Z/` and `paper2/`.

## 0. Instruction to the receiving coding agent

**Execute this plan when the owner sends you this file as the next task. Do not
respond with another proposed plan, request repeated confirmation, or stop after
one test batch.** Audit, implement the bounded corrections, analyze available
evidence, update the manuscript, and deliver the final report. The owner has asked
for autonomous execution with **zero additional monetary cost**.

This is a new, CPU-only correction phase, not a restart of the previous GPU study.
Aim to deliver within **24 elapsed hours**, sooner if finished. This document is
a work specification, not a claim that its scripts already exist. Implement and
test missing pieces before using them. Do not fabricate commands or results.

For this phase only, the current owner instruction supersedes historical
receiving-only / wait-for-confirmation wording for the CPU work listed here. It
does NOT override privacy rules, frozen scientific inputs, runtime security, or
the ban on additional charges. Do not change `configs/execution_policy.json` to
unlock live execution; no live model operation is needed in this phase.

### Authorized without another ordinary confirmation

- Read this repository and already authorized, accessible historical artifacts.
- Edit analysis code, focused tests, documentation, and `paper2/` in a new local
  work branch; preserve the reviewed commit and all historical evidence.
- Install free dependencies into an isolated environment, subject to the guards
  below; use locked dependencies where possible.
- Run bounded CPU reanalysis, saved-output replay, synthetic unit experiments,
  and public-environment checks with scripted/null clients, never a live LLM.
- Make ordinary implementation/statistical choices within this plan, documenting
  them before the corresponding analysis. Report results even if negative.

### Not authorized by this phase

- New GPU jobs, training, live LLM evaluation, hosted inference, paid API calls,
  paid storage, cloud rental, purchases, or subscription overages.
- Treating a Claude/ChatGPT coding subscription as permission for model API use.
  Use only the already available coding session; do not buy credits or start
  separately billed agents/services when a quota is exhausted.
- New environments or model sweeps, new clinical mechanisms, changes to M1 or
  the primary reward, split regeneration, or broader patient-data use.
- Account/repository permission changes, public releases, or credentials in logs.
- Sending patient-derived raw records, requests, trajectories, hidden plans,
  or parameters to an external coding assistant or to GitHub.
- New HF uploads or result pushes merely because this plan was published. Use
  only a separately established explicit publication authorization, if one
  covers the exact artifacts. Otherwise complete local delivery and report
  publication pending; do not interrupt the analysis to ask.

### Continue safely instead of repeatedly asking

For missing files/access, uncertain billing, unavailable software, or a failed
gate: log the affected step in `BLOCKERS.md`, mark it blocked, and continue every
independent authorized task. Never bypass a gate or spend money to make progress.
Stop an unsafe subprocess, not the whole project. Synthetic substitutes can test
software but must never masquerade as missing real evidence.

End with `complete`, `partial_with_blockers`, or `blocked_no_safe_work` as supported
by evidence. The deadline is a delivery bound, not a reason to wait, repeat work,
exceed budgets, or call incomplete work complete. User silence grants no extra
authority. Send brief progress updates without requiring replies, at phase
boundaries and during long work.

## 1. Read, isolate, and inventory

Read in order:

1. This file, `AGENTS.md`, and `docs/PRIVATE_RELEASE.md`.
2. `README.md` and all `docs/` as required by AGENTS before implementation edits.
3. The two `reports/followup24/*/FINAL_REPORT.md` files.
4. `reports/harness_attr/harness_attr_20260916T034836Z/DESIGN.md`, its amendments,
   `analysis_summary.json`, and related result inventories.
5. `harness_attr/score.py`, `paper.py`, `balrog_patch.py`, `balrog_score.py`,
   `noise_control.py`, relevant tests, and provenance/release code.
6. `paper2/main.tex`, `sec_method.tex`, `sec_limitations.tex`, `sec_intro.tex`,
   and table/figure sources supporting the claims being revised.

Record Git status, executing and baseline commits, dependency locks, platform,
Python, available RAM/disk, and working-tree diff. Do not reset a dirty checkout
or overwrite another person's branch. Start a local branch named
`audit_20260920_<UTC timestamp>` from the delivered `zt_0917` commit. If it has
advanced, record the difference and preserve intervening changes.

Use one run ID: `audit_20260920_<YYYYMMDDTHHMMSSZ>`.

- Small, publication-reviewed material: `reports/evidence_audit/<run_id>/`.
- Restricted/raw staging: `outputs/evidence_audit/<run_id>/`, excluded from Git.
- Never overwrite `reports/followup24/` or `reports/harness_attr/` evidence.
- Record the exact manuscript base revision before changing current `paper2/`.

Create `PLAN.md`, `resolved_config.json`, `INPUT_INVENTORY.json`,
`RESOURCE_LEDGER.jsonl`, `BLOCKERS.md`, and `CHANGELOG.md` first. Inventory inputs
by role, source, revision, size, SHA-256, sensitivity, and actual availability.
Local machine paths belong only in restricted staging; shareable reports use
artifact IDs and repository-relative paths. Never dump environment variables.

The baseline was already examined to formulate this plan: **these analyses are
retrospective**, not prospective independent validation. Additional analyses
suggested by findings need timestamped exploratory amendments. Do not rewrite
the original plan after seeing results.

## 2. Zero-cost and resource gates

Use existing no-charge local/institutional CPU resources only. If CPU allocation
or network/storage charges cannot be established as zero, do not submit that
operation. A new allocation/download is not required to finish theory/code work.

Hard limits shared across subprocesses, retries, and sessions:

| Resource | Limit |
| --- | --- |
| Delivery deadline | 24 elapsed hours from phase start |
| Experimental/reanalysis/test job wall time | 4 cumulative hours |
| One compute job | 20 minutes; terminate on timeout |
| Compute concurrency | 1 job; numerical libraries 1 thread |
| Memory | default 2 GiB; at most min(8 GiB, 25% available RAM at preflight) |
| New raw/result disk use | 2 GiB; stream large historical artifacts |
| Cluster-bootstrap replicates | 2,000 primary; reduce before analysis if timed pilot projects over budget |
| New real-model calls / tokens / GPU hours | 0 / 0 / 0 |
| Additional monetary spend | 0 |

Set `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, and
`NUMEXPR_NUM_THREADS` to 1. Enforce memory with OS/scheduler limits or a supervisor
that samples aggregate child RSS and terminates on breach. Reserve time budget
before launch, charge actual elapsed time afterward, and retain crash entries.
Do not reset ledgers or split work to evade limits. Never launch the old
`harness_attr/ops/submit_*.sh` queues.

Time a small representative pilot, project total work, and record the chosen
sample/replicate count before full analysis. Preserve free RAM/disk for others.
Code review/documentation need not consume the compute budget but cannot extend
the delivery deadline. Use local tests, not hosted CI.

Inspect old drivers/imports before use: they must not start servers, jobs,
uploads, or large allocations. Disable compute-job network where feasible.
Install missing free dependencies in isolation only; no global/Conda changes,
new model weights, or GPU drivers.

## 3. Phase A: claim-to-evidence and mathematical audit

Produce `CLAIM_AUDIT.md`: each claim, manuscript location, supporting artifact/code,
assumptions, analysis unit, verification status, correction, and final status
(supported / qualified / unsupported / not checked). Treat the following as
review hypotheses to verify, not predetermined verdicts.

### A1. Separate the estimands

For fixed states/requests without repair, define explicitly:

- `v`: probability that the first model action is valid.
- `L(s,a) = V*(s) - Q*(s,a)`; state includes time/remaining horizon.
- `valid_only_regret = E[L(model action) | valid]` (legacy MAS).
- `fallback_on_invalid_regret = E[L(default action) | invalid]`.
- Unconditional contributions `E[1_valid L(model action)]` and
  `E[1_invalid L(default action)]`; their sum is measured per-decision regret.
- `default_all_states_regret = E[L(default action)]` on the fixed panel.
- `null_agent_episode_return`: return of a complete default-only rollout.

These fallback quantities are NOT interchangeable. Default-only rollouts visit
another distribution. A zero null-agent return does not prove fallback never
helps a model on its failure states. Define signs, units and weighting explicitly.

At `v=0` or `v=1`, report undefined conditional means as null/NA with counts;
calculate unconditional contributions by sums, not `0 * NaN`. A fully invalid
model must not receive an invented perfect MAS or an ordinary MAS rank.
For repair, distinguish first validity, repaired choices, terminal fallback,
attempts, and decisions; use mutually exclusive executed-action source categories.
Do not apply a two-source first-action identity to a three-source repair process.

Computing `L` requires exact/estimated action values, not just generic logs and
an executable default. State oracle access/approximation assumptions. Keep
privileged E1 evaluation separate from ordinary-agent information. Public
environment rewards alone do not supply exact MAS.

Check stochastic-MDP telescoping: optimal action gaps sum to expected regret
under the appropriate assumptions, not generally each realized return difference.
A sampled TD residual is not automatically a nonnegative action gap. Correct the
expectation/martingale statement or restrict the claim to the applicable E1 model.

### A2. Selection and ranking interpretation

Valid-only scores condition on potentially different states for different models.
Report coverage and build a hand-checkable synthetic counterexample: a model valid
only on easy cases can obtain a favorable conditional score without superior
full-panel performance. Do not infer missing actions or intrinsic ability from MAS.

Fixed-output invariance to fallback is an implementation check, not proof of
unbiasedness or fair rankings. Closed-loop state distributions change with fallback.
Remove unsupported causal/universal claims instead of inventing an unidentified
correction.

Constrained/list-assisted output is another interface, not ground truth for the
original unconstrained policy. Rename ranking recovery to cross-interface rank
agreement unless stronger identification assumptions are actually established.
Retain old numbers in the audit trail rather than erasing them.

## 4. Phase B: correct and recompute E1 analyses

Reuse saved requests/replies and provenance-verified oracle outputs; no new model
calls. Aggregate CSVs support some descriptive checks but cannot reconstruct
patient-level intervals, conditional means or complete trajectories. State the
available evidence level for each analysis.

### B1. Actual fallback-dependent rank changes

Verify the current `rank_inversion.csv` computation: the affine formula requires
failure-state default losses, but its range currently uses all-state default means.
Do not silently substitute one for the other.

Primary replacement: within a fixed condition/protocol/agent/view, hold the state
panel and model outputs fixed and score each **actual implemented default**.
Without repair compute directly:

`R_i(d) = mean(valid_i * L_i + (1-valid_i) * L_default_d)`.

For each model pair/default pair save paired score differences, counts, ties,
and sign changes. Also report unique model pairs with a flip within a condition,
denominator definitions, and condition-instance counts. Overlapping pair/condition
rows are not independent replications. Declare numerical tie tolerance (default
1e-10 raw loss; sensitivity 1e-8 and 1e-6).

The common-constant-loss formula may remain an idealized illustration, not proof
that one admissible policy realizes the threshold on both failure-state subsets.
Retire the **37%** headline unless a correct new analysis supports its own clearly
defined proportion; never silently substitute a new denominator for the old one.

### B2. Coverage-aware diagnostics and uncertainty

- Report validity, absolute loss/effects, patients, records, actual model calls,
  and counterfactual reuse counts separately. The fixed panel is 64 records from
  16 patients; the closed-loop panel is 32 patients, not thousands of independent
  patients because there are thousands of reused scores.
- Use paired patient-cluster bootstrap for E1, seed 20260920, preserving every
  patient's visits/models/interfaces/defaults together in each resample.
- Report pairwise common-valid comparisons with coverage; also the all-model
  common-valid subset if nonempty. These remain conditional diagnostics.
- Use a documented tie-aware ranking statistic such as Kendall tau-b. Bootstrap
  paired differences between agreement statistics, preserving model alignment;
  report ties, undefined replicates, effective model count and intervals.
  A point change from about 0.11 to 0.18 is not an established improvement.
- Separate descriptive sign flips from uncertainty-qualified flips. Report
  multiplicity/exploratory status, not only favorable intervals.
- Report absolute effects before ratios. Flag tiny denominators; use NA for zero
  denominators, never an unreported epsilon.
- Never bootstrap aggregate means as if their rows were patients. If cluster
  IDs/outcomes are absent, intervals are not estimable from that evidence.

### B3. Source accounting, replay, and integrity

Verify no-repair and repair identities from raw per-record components including
endpoint validity. Preserve request, raw output, parse, requested/executed action,
source, repair attempts, failure taxonomy, exceptions and fallback. Missing/failed
records stay in completion/failure denominators; do not silently drop cells.

Independently recompute selected metrics without calling the production scorer.
Replay selected episodes, observed failure categories and boundaries where inputs
exist. Stream all logs if the pilot projection fits the budget; record selection
and coverage otherwise. Aggregate files cannot establish raw replay success.

Retain all-data-atlas and model-conditional simulation limitations. This phase
does not establish independent-patient clinical validation or universal lack of
feedback value. Review the prior feedback finding; rerun its CPU analysis only
if a concrete bug changes its interpretation and the shared budget permits.

## 5. Phase C: public-environment integrity without model calls

### C1. Diagnose the zero-substitution discrepancy

Inspect Crafter Qwen3.5-9B conditions with zero invalid actions but progression
around 0.073 versus 0.032. Trace saved episode seeds, initial states, environment
versions, observation/prompt hashes, model/tokenizer revisions, generation settings,
raw responses, parsed/executed actions, run order, truncation and termination.

Identify the first divergence; distinguish initialization, model output, parser,
environment and scoring causes. Temperature zero does not guarantee identical
outputs. If evidence is incomplete, list missing fields and leave cause unresolved;
do not assume serving nondeterminism merely because it is plausible.

Replay a scripted valid-action tape with identical environment seeds under
different fallback configurations. An unused fallback must not change the trace.
This is an engineering invariant, not a new model-performance measurement. Saved
real actions may be used as tapes; do not pretend the model would choose those
actions after its observations diverge.

### C2. Expert and null-policy controls

Audit `balrog_patch.py`: environment deep copies, verifier mutation, `vis_mask`
overrides, exceptions, and fallback RNG seeding. Identify global/hidden information
available to the expert but not the ordinary model; label it a privileged control.
Distinguish original BALROG defaults from experimentally replaced expert/random
defaults. A strong null-policy baseline alone does not prove fallback improved
that model's run.

Check null-agent episode identities, supported tasks, caps and seed pairing. Add
tests for no-substitution equality, null-client logging, expert side-effect
isolation, preserved exceptions, deterministic seeds including episode identity,
and action-tape semantic replay. Do not retroactively relabel old runs after a fix.

Start with at most 10 episodes per available public environment and 100 scripted
steps per episode, inside the shared budget. No large missing engine downloads,
new ALFWorld experiments or live-model reruns. Missing dependencies must not block
E1, theory, or documentation. Synthetic substitutes test software only.

## 6. Phase D: tests, manuscript, and engineering handoff

Add focused regressions before or alongside fixes:

1. Conditional versus unconditional fallback losses differ on a constructed panel.
2. Two-/three-source identities, `v=0`, `v=1`, missing output and failed repairs.
3. Common-loss rank thresholds can disagree with actual failure-state scoring;
   actual-default rank flips match hand-computed examples.
4. Selection-bias counterexample, common-valid coverage, NA and tie handling.
5. Seeded cluster pairing; repeated records do not inflate independent clusters.
6. Valid-action tapes cannot depend on an unused fallback.
7. Action/source/loss tampering is rejected even after file hashes are recomputed.
8. Resource/no-live-route guards reject oversize, timeout and forbidden operations.

Run relevant existing tests and the focused suite in isolation. Do not weaken a
scientific assertion to match a bug. Fix it or record an unresolved failure. Record
skips; do not run unrelated heavyweight tests merely to increase counts.

Correct scoring/generators narrowly; retain backward readability or version the
schema. Do not silently redefine historical columns. Regenerate corrected assets
into new staging before replacing current manuscript assets. Preserve old reports.

Revise abstract, introduction, theory, results and limitations consistently:

- Frame the contribution as action-source auditing and evidence of specified
  harness effects, not universal estimation of intrinsic model ability.
- Separate fixed-output rescoring from closed-loop interventions, synthetically
  forced invalidity from natural failures, and exact E1 oracle diagnostics from
  public-environment return comparisons.
- Distinguish parse compliance from substantive decision quality; state sample
  sizes, privilege asymmetries, selection bias and unresolved variation clearly.
- Do not claim all benchmarks are inflated or all agents fail. Qualify novelty
  assertions unless checked against sources; no invented or paid-access citations.

Compile locally if a free toolchain is available; otherwise report compilation
unverified and check macros/references/assets as far as possible. Never upload
restricted supplements to a cloud editor. Update README with report pointers and
exact tested commands; do not advertise illustrative commands as implemented.

Provide one tested CPU-only reproduce/replay entry point with inputs, preflight,
budgets and outputs documented. Test from outside the repository working directory.
Supply a tiny synthetic/public fixture usable without private inputs and label
its outputs software validation, not research findings.

## 7. Artifacts and completion criteria

The small report directory must contain:

| Artifact | Content |
| --- | --- |
| `PLAN.md`, `CHANGELOG.md` | Frozen phase choices; timestamped exploratory amendments |
| `resolved_config.json`, `RESOURCE_LEDGER.jsonl` | Limits, seeds, usage/failures; explicit zero model calls/GPU |
| `INPUT_INVENTORY.json` | Sources, revisions, hashes, availability, restricted-artifact references |
| `CLAIM_AUDIT.md` | Old claim -> evidence -> corrected claim/status |
| `METRIC_SPEC.md` | Formulas, denominators, weighting, action sources, missingness and NA |
| `rank_flip_observed.csv` | Actual-default contrasts and denominator/uncertainty definitions |
| `selection_and_rank_agreement.csv` | Coverage, comparisons, uncertainty or missing-data status |
| `PUBLIC_ENV_AUDIT.md` | Divergence trace, privilege audit, replay limitations |
| `TEST_REPORT.md`, `REPLAY_REPORT.md` | Commands, outcomes, coverage, skips/failures and independent checks |
| `BLOCKERS.md`, `FINAL_REPORT.md` | Unresolved items, supported conclusions, recommendation, delivery status |
| `MANIFEST.sha256` | Deliverable hashes excluding the manifest itself |

If analysis is blocked, write a status artifact, not an empty file resembling a
successful result. Raw patient/episode diagnostics, requests and sensitive
provenance stay in private staging. CSV format does not make data safe to commit.

The readable final report must answer:

1. Which headlines survived, changed, were withdrawn or remain unverifiable?
   Include old/new numbers, units and denominators.
2. Does actual-default paired analysis support rank reversals?
3. What does valid-only regret measure, and what can it not identify?
4. What explains, or prevents explaining, zero-substitution score differences?
5. What can be independently reproduced with currently available artifacts?
6. Is a narrower paper defensible? What single future experiment would add most
   value? Propose it; do not run a new unauthorized follow-up.
7. What changed, failed or remained blocked? What resources were used?
8. What stayed local, was already remote, or was newly published under a separate
   applicable authorization?

Completion requires the claim audit, available-data reanalysis, tested corrections,
manuscript consistency and local handoff, or precise blockers against each unmet
criterion. Passing synthetic tests does not validate missing historical logs.
Do not call the whole research finished or submission-ready merely because this
phase is complete. Do not require an owner reply to assemble the final deliverable.

## 8. Final publication boundary

Prepare a reviewable diff and sanitized allowlist of code/docs/aggregate artifacts.
Do not use `git add .` or include raw staging. Record base revision, working branch,
file hashes and exact replay instructions.

The present task authorizes the preparing agent to publish **this plan** to the
existing private GitHub repository. It does not itself authorize the receiving
agent to upload new raw data, HF bundles or result commits. If an independently
applicable owner instruction authorizes specific result publication, verify its
scope, private destination, zero-cost limits, sensitivity and manifests first.
Never force-push, overwrite historical results or trigger hosted CI. Otherwise
deliver locally and mark remote publication pending; do not stall authorized work
or repeatedly ask for that permission midway.

**Start now with inventory and Phase A. Continue all safe, independent phases,
then deliver the report. No additional ordinary confirmation is required.**
