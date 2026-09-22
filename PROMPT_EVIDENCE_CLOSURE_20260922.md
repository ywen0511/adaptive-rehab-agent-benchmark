# Execute all remaining work: evidence closure, necessary experiments, and final manuscript

Version: `evidence_closure_v1` (2026-09-22).
Repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark
Delivery branch: `zt_0922`.
Reviewed results commit: `07925588814354bc0ec3f69c08b245ba76ab195b`.
Reviewed run: `reports/research_validation/validation_20260921T232827Z/`.

## 1. Owner instruction: execute, verify, and finish

The owner asks you to complete **all feasible outstanding work in the existing
study**, including implementation, scientific checks, recovery of authorized
inputs, raw replay, statistics, necessary verified-free experiments, all affected
analyses, the entire manuscript, and reproducible delivery. Do not return another
plan as the deliverable. Do not stop after one test suite or a report update while
an authorized, useful corrective action remains. Do not ask for repeated ordinary
confirmation. Preserve prior work and build on it; do not restart the project.

This is the current execution prompt. It takes precedence over older task routing
and carries forward **every unfinished requirement** of
`PROMPT_FINAL_VALIDATION_20260921.md` and `PROMPT_RESEARCH_COMPLETION.md`, including
their referenced scientific, engineering, and manuscript obligations. Verify prior
completion using evidence instead of repeating completed experiments. A status
label, document, test count, or clean PDF build is not independent acceptance.

There is **no arbitrary 24-hour deadline, cumulative CPU/GPU-time cap, model-call
or token cap, episode cap, or fixed per-job duration** for this task. Real hardware,
scheduler, account and platform limits still apply. Use precision-based designs,
resource supervision, checkpoint/resume and explained no-progress safeguards.
Do not conduct pointless sweeps, retry unchanged failures indefinitely, extend a
study until significance appears, bypass quotas, or purchase more session credits.

**Zero additional monetary charges is mandatory throughout.** No paid APIs,
cloud rental, paid inference/storage, subscriptions/upgrades, overage, or paid CI.
Use only existing included coding access and verified no-charge compute. An
available GPU or API key is not proof of free use. The coding assistant is not the
evaluated research model; do not send restricted patient data, simulator records
or private prompts to an external coding/model service.

Scope remains the existing M1 rehabilitation / harness-attribution study, existing
study models, and BabyAI/Crafter. No new clinical mechanism, primary reward change,
new data use, frozen split modification, unrelated model/environment search, or
training to manufacture a result. No public release, repository visibility change,
paper submission, account permission change, or credential collection. Original
adaptive sources and frozen references/manifests remain immutable; copy permitted
materials into a separately versioned supplement with provenance when necessary.

Proceed through all independent safe work if one branch is blocked. Record genuine
missing evidence, access, cost uncertainty or scientific decisions in a consolidated
blocker list; do not interpret silence as authorization. Save `RESUME.md` before a
session ends and continue from it when the platform permits, without buying access.
Unidentifiable historical facts must remain unidentifiable, not invented.

## 2. First establish the complete evidence and obligation inventory

Read this prompt, `AGENTS.md`, README, both predecessor prompts, the required
`docs/`, the reviewed run's current status and all gate/acceptance/blocker reports,
and the relevant previous completion, harness-attribution and followup reports.
Read applicable source, tests, runtime configuration and the whole `paper2/`
manuscript tree before implementing changes. Reconcile conflicting historical
instructions by scope and date; do not treat an old receiving-only task as current.

Record executing Git commit, dirty state, dependency locks, platform, resource
availability and actual input revisions/hashes. Inspect newer commits, if any,
before acting; never overwrite another person's work or force-reset the checkout.
Create a new local work branch descending from the delivered branch. Preserve
historical reports, failed runs and reviewed manuscript versions.

Create a fresh `closure_<UTC timestamp>` with:

- Small, sanitized reports: `reports/evidence_closure/<run_id>/`.
- Restricted/raw staging: `outputs/evidence_closure/<run_id>/`, excluded from Git
  before any data is written. An output directory is not permission to disclose.
- Production code, tests and documentation in the existing architecture.

Save `PLAN.md`, `ACCEPTANCE_MATRIX.md`, `ISSUE_TRACKER.md`, `RESUME.md`,
`INPUT_INVENTORY.json`, `resolved_config.json`, `RESOURCE_LEDGER.jsonl`,
`CHANGELOG.md`, `BLOCKERS.md`, and a current-status index. Extract a requirement
row for **every outstanding obligation in all three prompts**. Each row must link
to its origin, implementation, expected evidence, actual command/output, coverage,
dependencies, acceptance test, and honest status. Preserve already-passed evidence
with exact revisions; reopen it only when a dependency changed or coverage was false.

The inventory must distinguish fixed-history first replies, repair replies, old
two-model `followup24/stage_d`, nine-model `harness_attr` closed loops, old public
panels, and corrected two-model public re-measurements. These are not interchangeable.
Map **every retained manuscript panel** to its actual raw source and verifier.
Do not use a successful check of 4,096 old steps to validate a different study.

Initial plan and fresh-run designs must be frozen before inspecting new outcomes.
Existing-data analyses are retrospective. Date and label later additions as
exploratory; do not backdate preregistration or rewrite the initial plan.

## 3. Reuse applicable zero-charge authority; enforce it at execution

The reviewed run records allocation-specific account-holder confirmation in
`NO_CHARGE_AUTHORITY.md` and grants Gate Z. Read its exact scope and the release
receipts. If that evidence still applies to the actual account, hosts, queues and
operation, reuse it with attribution; do not manufacture a renewed blocker or ask
the same question simply because a new run directory exists. A changed allocation
or service needs applicable evidence before dispatch. A confirmation is evidence
of its stated scope, not independently observed billing; unknown actual cost stays
unknown rather than becoming a self-recorded zero.

Use tested phase-scoped release gates. Keep global locks intact. Verify actual
job allocation, local endpoint, model/runtime revisions, input permissions and
no-charge evidence at execution, not merely submission. Preserve rejection tests
for absent policies, missing/inapplicable authority, non-local endpoints, mismatched
models/hosts and prohibited paid routes. Never modify billing or acquire credentials.

Before each batch record scientific purpose, expected workload, memory/VRAM/disk
and allocation needs; afterward log actual use, attempts and failures. Supervise
descendants, prevent thread/concurrency explosions, reserve sufficient disk, and
checkpoint safely. Safety controls are not arbitrary research stopping deadlines.
Install only free dependencies in isolated environments. No hosted CI dispatch.

## 4. Recover the real closed-loop evidence before declaring it unavailable

The reported blocker is missing `episodes.privileged.json` and
`episode_meta.parquet` for atlas run `followup24_v1_20260914T041103Z`. The actual
loader is `followup24/audit_evidence.py::load_atlas`; trace it and all consumers.
Absence under one `outputs/` directory is not proof of absence everywhere.

Search only already-authorized project locations, linked run manifests/source
snapshots, staging and archives, and the exact private HF repositories/revisions
identified by verified project receipts. Use configured access through official
tools; do not display secrets. Document paths examined and results without exposing
patient material. Do not scan unrelated accounts or private directories. Retrieval
and reconstruction for the same already-approved research purpose are in scope;
new data permissions or uses are not.

For remote inputs, start with `configs/remotes.json` and immutable receipts, not
an unpinned branch head. The existing organization routes are
`adaptive-rehab-research/adaptive-rehab-inputs` and
`adaptive-rehab-research/adaptive-rehab-runs`. Confirm which historical artifacts
they actually contain; do not assume the initial delivery includes later cluster
runs. Record missing revisions/access precisely and continue unaffected work.

If exact files are found, verify their existing hashes, schemas, provenance,
episode keys, selection and lineage to the scored run. If reconstruction is
possible from verified frozen inputs, saved selection, source revision, resolved
configuration and seeds, implement a separate reproducible reconstruction. Never
modify the original selection or regenerate frozen splits. Save new provenance
and hashes; distinguish byte-identical recovery from semantic reconstruction and
state what independent anchors establish equivalence to the original episodes.
Newly generated hashes alone do not prove historical identity. Do not infer hidden
parameters by fitting the very scores being validated or substitute synthetic cases.

If identity cannot be established, keep original closed-loop metrics explicitly
unverified. If necessary for a retained claim and feasible at zero extra cost,
perform a clearly versioned prospective replacement experiment with recoverable
inputs and complete journals; it establishes new evidence, not validation of the
lost run. Otherwise remove/narrow the unsupported claim and retain the blocker.

Deliver `CLOSED_LOOP_INPUT_RECOVERY.md` and machine-readable source/coverage records.
Exhaust safe in-scope alternatives before calling recovery impossible.

## 5. Implement and execute genuine closed-loop validation

Audit `evidence_audit/gate_t_closed_loop.py`. At the reviewed commit it checks
some parsing, source labels, budget arithmetic and token/fallback aggregates, but
does not reconstruct environment dynamics or oracle metrics. Its dose check only
requires nonnegative integer units and nonzero units for a positive request; it
does not establish the requested-dose/executed-dose mapping. Missing source labels
can pass, and the main loop can pass with no matching input files. Verify these
observations against the executing revision, then repair the actual workflow.

Implement a strict validator that:

1. Derives required models, conditions, episode/step identities and horizon from
   a trusted experiment manifest, not filename guesses or a hardcoded horizon.
   Rejects absent/empty files, duplicates, gaps, unexpected rows, incomplete metric
   joins, missing required fields and partial panels. Account for legitimate
   termination and failure explicitly; missing data is not an observed zero.
2. Re-parses raw requests/replies and repair attempts using the exact versioned
   interface contract, then independently checks finite values, units, permitted
   grid, bounds, available budget, and failure/error precedence. Derives exact
   executed action and source from the interface/fallback policy and recorded RNG.
   Does not infer validity merely from successful JSON parsing or trust a saved
   validity label. Check zero, negatives, booleans, NaN/Inf, off-grid values,
   rounding boundaries, over-budget requests, exceptions and missing outputs.
3. Reconstructs initial state, action/observation timing, schedule information,
   noise streams and transitions from verified inputs. Recomputes expected utility,
   realized outcomes/reward where applicable, exact-oracle regret and all reported
   per-episode and aggregate metrics. Distinguishes expected from realized quantities.
4. Checks V*/Q* independently on hand-computable cases and exhaustive tiny action
   sequences. Confirms resource constraints, terminal values and telescoping
   assumptions. The same scoring function called twice is not independent evidence.
5. Reconciles raw requests, actual attempts, repairs, fallback sources, failures,
   retries/uncertain dispatch, original denominators and aggregate exports. Requires
   exact complete joins, not merely at least one matching row. Checks every retained
   closed-loop panel; reports coverage separately by study/model/condition.
6. Fails closed at the command-line and asset-generation boundary on corruption.
   Tamper tests must modify action/source/budget/outcome/identity, including
   coordinated internally consistent edits and regenerated hashes, and compare
   against trusted raw journals plus frozen inputs. A warning with exit code zero
   is not rejection. Test empty inputs and partial-but-nonempty joins explicitly.

Preserve the validated fixed-history/repair work, but check its coverage and any
dependencies changed by fixes. Reuse it when valid; do not rerun model requests
merely to recount 6,912 first replies and 2,730 repairs. The two-model enum-constrained
closed-loop panel with no fallback cannot validate fallback failure paths. Exercise
those with appropriate real artifacts where available and discriminating fixtures;
fixtures prove implementation behavior, not unavailable historical results.

Use complete CPU replay where inputs permit. If actual constraints require a
sample, define selection before viewing validation outcomes, cover all relevant
conditions/failures, and do not label it complete replay. Save tolerances and
field-level mismatch reports, independent recomputed metrics, trusted input hashes,
execution logs and coverage. Any mismatch must lead to diagnosis, repair, dependent
reanalysis and manuscript changes, not merely another discrepancy table.

## 6. Unify public-panel validation and correct the uncertainty analysis

### 6.1 Fail-closed identity and completeness on every production path

Audit `evidence_audit/endpoints_v2.py` as well as `paired_analysis.py` and the
manuscript asset path. At the reviewed commit the endpoint loader silently skips
malformed/missing-progression records and overwrites duplicate identities; the
endpoint count guard precedes an unchecked intersection of world sets. Equal
counts do not prove correct pairing. Another stricter validator does not protect
this path unless it is actually enforced before analysis and publication.

Use a shared validated panel contract, with independently checked estimators.
Require exact expected identity sets, including task, world/seed, environment
version, condition, generation replicate and other experimental factors. Check
actual initial-state fingerprints where retained; state when only seed-based
reconstruction is possible. Reject equal-sized wrong sets, duplicates, missing
or extra replicates, non-finite values, corrupt records and missing action tapes
when claiming action-sequence reproducibility. Preserve failure denominators.
Incomplete mandatory endpoints must produce nonzero acceptance status and block
accepted assets. Add adversarial fixtures and run them through actual CLI paths.

Independently recompute every retained point estimate and count from the validated
panel. Resolve disagreement between implementations; agreement between two copies
of the same untested logic does not establish correctness. Keep historical and
corrected seeds, harness versions and generation settings separate.

### 6.2 Match intervals to the declared estimand and dependence

The new model panels have two same-world runs. In `endpoints_v2.py::paired`, the
point estimate averages both runs, while each bootstrap world draws one model
replicate; the floor enters as one value per world. Audit what distribution this
actually estimates instead of assuming the interval is correct or incorrect.

Specify whether the target is the mean of the observed two runs, expected system
performance over world/generation/environment randomness, or prediction for a
single future run. Identify world, task, patient, generation, whole-run/batch and
floor/environment variation. A matched initial world is not a guarantee of matched
subsequent stochastic transitions. Preserve the fixed task-mixture weighting.

Implement a justified paired/stratified/hierarchical procedure for that target.
Do not pseudo-replicate repeated worlds or resample correlated complete-run effects
as independent per-world effects without justification. Test against exact small
examples and synthetic data with known structure and expected uncertainty; use
coverage/sensitivity simulations where informative. State the limitations of two
replicates and which uncertainty sources existing logs cannot identify.

Compare defensible analyses on saved data, with explicitly retrospective labels.
Report estimates, intervals, world/replicate counts, missingness and task strata,
not only detected/not-detected flags. Handle multiplicity and primary versus
exploratory comparisons explicitly. An interval crossing zero is not equivalence.
Do not choose the analysis because it preserves a desired result.

Crafter is known to vary even with the same seed/action tape. Check sensitivity
to stochastic baseline/floor variation; a single floor realization does not itself
prove a false interval, but cannot identify every within-world variance component.
If existing evidence cannot sustain the retained claim at the stated precision,
predefine and run necessary additional floor/model replications using verified-free
resources. CPU-only floor replication should precede unnecessary GPU calls.

Deliver `PUBLIC_PANEL_INTEGRITY.md`, `STATISTICAL_SPECIFICATION.md`, corrected
machine-readable endpoints, sensitivity results and cross-implementation checks.

## 7. Resolve reproducibility scope without an endless root-cause search

Separate deterministic M1 replay, public-environment action-tape replay, fallback
RNG reproducibility, and live LLM pipeline variability. The reviewed Crafter result
shows initial-state agreement but later divergence under identical action tapes;
do not claim exact seeded trajectory reproducibility for that environment.

Use available traces to locate divergence relative to observation, request, raw
reply, parser, action and transition. For new runs save the actual rendered request,
raw reply, decoding/model/tokenizer revisions, generation identity, scheduling and
batch metadata available through the runtime, plus pre/post-state diagnostic hashes
in private evaluator logs. Test that instrumentation really emits those fields;
episode start times alone are not raw-request or batch provenance.

Investigate actionable implementation defects and repair them. Do not silently
change Crafter dynamics to force determinism; any environment patch must be a
separate versioned diagnostic, not mixed with benchmark evidence. When the exact
historical serving cause is unidentifiable, document what is missing, quantify
prospective variability relevant to the claims, and remove unsupported mechanism
claims. Explaining that limitation can close a narrowly scoped reproducibility
claim; it does not recover lost evidence or excuse fixable logging defects.

Zero-substitution conditions cannot identify an effect of executing fallback.
Keep saved-output interventions, model-versus-null comparisons, and live changes
between fallback configurations distinct. If testing fallback effects, distinguish
pre-intervention serving variation from actual substitutions, and do not select
only favorable failure cases after observing outcomes.

## 8. Run every necessary follow-up, not an automatic full rerun

Make an impact matrix for **all retained experiments**, including nine-model
historical panels, noise/compliance controls, representation contrasts, repair and
closed-loop studies. For each affected claim choose: validated reuse, saved-data
reanalysis, necessary fresh experiment, or explicit withdrawal/narrowing for a
documented evidential reason. Do not automatically rerun all models; do not use a
two-model rerun to endorse nine. Do not remove a feasible required validation merely
to declare completion faster.

CPU checks, recoverable evidence and correct instrumentation come first. For each
fresh experiment freeze purpose, hypothesis, model/condition selection, identity
manifest, sample size/precision rationale, replications, serving order, metrics,
failure treatment and stopping rule before new outcomes. Keep exploratory work
separate. Use the existing study models/environments and a valid no-charge release.
Matched replication requires matched actual generation settings; changes to token
budget, thinking mode, quantization, prompt, parser or fallback are declared factors.
Preserve all attempts, truncations, errors and partials. Never rerun until favorable.

Retain the original representation question where supported: same model, same
canonical available information, compatible action interface and paired episodes.
Audit hidden/future-information leakage, controlled-language parity and matched
vector information-loss controls. Different agents/interfaces support a system
comparison, not an isolated representation effect. Synthetic/template language is
not validated real clinical language. Carry forward the M1 headroom and prior/
feedback limitations; do not add mechanisms to make the task appear difficult.

Complete any outstanding earlier statistical, rank/tie, unequal-cluster bootstrap,
repair-accounting, oracle, information-permission and safety obligations identified
by the requirement inventory. A new prompt does not erase these older obligations.

## 9. Revise and verify the entire paper against final accepted evidence

Update abstract, introduction, related work, methods, propositions/proofs,
experiments, results, discussion, limitations, appendix, tables, figures, captions
and supplementary material. Confirm novelty/citation claims against accessible
primary sources when needed; do not invent references or pay for access.

For every retained claim record exact evidence, estimand, models, tasks, inputs,
patient/world/replicate unit, information permissions, generation/parser/fallback
settings, denominator, uncertainty, verification scope and limitations. Distinguish:

- Executed-action source accounting from causal attribution and intrinsic ability.
- Valid-only scores from unconditional performance and selected common-valid subsets.
- Exact oracle regret from quantities requiring unavailable V*/Q* or inputs.
- Privileged expert comparators from unproved mathematical upper/lower bounds.
- Simulation and all-data-fitted atlas findings from independent patient or clinical
  treatment validation. Do not claim autonomous clinical safety or efficacy.
- Original historical evidence, corrected retrospective analysis and new prospective
  measurements. Do not imply nine models share a two-model corrected protocol.

Withdraw or narrow unsupported claims throughout the actual paper, not only in a
limitations paragraph. If results are negative or too weak, report that faithfully.
Do not make universal claims that agents fail, that benchmarks are inflated, or
that a metric recovers inherent model ability. Do not treat absence of output
truncation as proof of invariance to every generation-budget choice.

Recompute all affected figures, tables and macros from validated inputs. Provide
machine-readable lineage; detect stale data, wrong floor size, unmatched identities,
wrong versions and manually copied numbers. Ensure current generation cannot
silently use retired estimators. Build the full PDF with a free toolchain, inspect
every rendered page, and record visual QA, warnings, citations/references, captions,
readability and numeric consistency. Keep prior reviewed versions recoverable.

Deliver `CLAIM_TO_EVIDENCE.md`, `CLAIM_DISPOSITION.md`, `MANUSCRIPT_CHANGELOG.md`,
asset lineage, source/PDF, build logs and visual QA. A polished PDF is not evidence
that unresolved scientific gates passed. Do not submit to a journal or preprint.

## 10. Finish engineering acceptance and the receiving-agent handoff

Verify locked isolated installation and documented commands from a clean code-only
checkout and a non-project working directory. Hydrate exact private inputs, verify
hashes, replay a small distributable fixture, then verify the real evidence through
the documented path. Test missing/corrupt inputs, absent/unlocked revisions, absent
permissions, incomplete artifacts and rejection propagation through asset builds.
Do not use accessible caches to hide broken download instructions. Distinguish
same-host clean-directory acceptance from an actual different-machine/OS test.

Update README, AGENTS/CLAUDE routing, runtime instructions and current-status links
so old CPU-only/onboarding text cannot masquerade as the current scientific state.
Keep historical receipts intact and explicitly superseded. Document exact input
sources, permissions, commands, configuration, output schema/locations, artifact
validation, resume/replay, known platform limits and authorization boundaries.

Small sanitized code/config/test/report/manuscript artifacts belong in GitHub;
large or restricted raw journals, trajectories, reconstructions and input supplements
belong in approved private HF storage when publication is authorized. Local disk is
execution/staging, not verified remote delivery. No new checkpoint is needed unless
one actually exists; do not create or upload dummy models or cached third-party weights.
Preserve failures and history. Produce a sanitized allowlist, file sizes and hashes.

This owner request authorizes publishing **this prompt and routing updates** now.
For the receiving agent's result commits/pushes/HF uploads, check independently
applicable owner authorization already on record; do not treat a past single-run
approval as blanket future authority. If applicable, publish only to its approved
private destinations and new versioned paths, with no force-push, destructive
overwrite, automatic paid CI or visibility change. Verify immutable remote commits
by retrieval and hash checks. If not authorized or unavailable, finish all local
research and upload-ready packaging, record publication pending, and consolidate
that request only after other work. Do not fabricate upload receipts or silently
leave the only durable copy on an ephemeral worker while claiming delivery complete.

## 11. Required final acceptance and report

Before ending, follow every issue through implementation, test, actual execution,
dependent reanalysis, paper update and reproducible packaging. Confirm these gates:

| Gate | Required evidence |
| --- | --- |
| A — obligation inventory | All requirements from this and predecessor prompts mapped; no silently dropped item |
| B — inputs and coverage | Trusted lineage/recovery or explicitly unverified historical claims; all retained panels enumerated |
| C — closed-loop correctness | Strict action/state/metric replay and semantic rejection, with honest study-specific coverage |
| D — public inference | Exact manifest pairing, failures included, justified uncertainty and independent recomputation |
| E — needed experiments | Correctly instrumented, prospectively specified, verified-free follow-ups completed or concrete blocker |
| F — scientific scope | Representation, oracle, fallback and generalization claims match information and evidence |
| G — manuscript | Whole-paper reconciliation, generated assets, compiled PDF and page-by-page QA |
| H — engineering | Clean-environment documented workflow, negative paths, replay and provenance checks |
| I — delivery | Complete versioned package, privacy scan, manifest, status and verified remote receipts only where authorized |

Report requirement statuses as `verified`, `implemented_unverified`, `blocked`,
`not_identifiable_from_preserved_evidence`, or `withdrawn_claim` with rationale.
Withdrawal corrects claim scope; it does not turn missing raw evidence or a broken
validator into a passed validation. Do not label a feasible unfinished fix as a
scientific choice. No failed core implementation gate may be waived by prose.

Use overall `complete` only when all applicable required work is verified. If a
mandatory gate remains unmet after safe alternatives and every independent task
is finished, use `partial_with_blockers`; do not wait forever for unavailable
evidence. Separately state whether the **retained narrower manuscript** is
technically ready, requires author scientific judgment, or is not ready. Original
unverified claims stay visible in the disposition record even if removed from
that manuscript. Author acceptance/publication is not yours to declare.

Required final artifacts include the plans/amendments, complete acceptance matrix,
input and run provenance, resolved configs, code/dependency versions, raw private
records, recovery/replay/tamper reports, corrected metrics/statistics, experiment
and resource ledgers, all failures, claim mapping/disposition, paper source/PDF/QA,
installation/reproduction logs, handoff commands, SHA-256 manifests,
`FINAL_REPORT.md`, `STATUS_CURRENT.md`, `BLOCKERS.md`, and `RESUME.md`.

The final human-readable report must explain:

1. What actually changed, ran and passed, and exactly which real data it covers.
2. Which results survived, changed, disappeared or remain uncertain.
3. What the work still does not prove, including clinical and causal limitations.
4. Any remaining blocker, alternatives attempted, its consequence and the smallest
   external decision/access needed; distinguish it from ordinary unfinished work.
5. Actual resource use and the source/scope of zero-charge authority.
6. Manuscript readiness and the evidence supporting that assessment.
7. Exact local paths and authorized remote commits/revisions, or explicit pending
   publication; the minimal commands another authorized machine needs to reproduce.

**Begin now. Finish the inventory, recover and validate real evidence, repair every
feasible defect, execute necessary no-charge follow-ups, revise the whole paper and
verify the handoff. Continue without ordinary confirmation. Do not stop at another
plan, do not expand beyond authorization, and do not call missing evidence complete.**
