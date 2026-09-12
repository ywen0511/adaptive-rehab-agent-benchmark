# Representation pilot: owner-review draft

Version: `representation_pilot_draft_v1`, 2026-09-11.
Status: **DRAFT — documentation only; not approved for implementation or execution.**

The owner authorized preparing this first-step protocol. That does not authorize model
calls, credentials, spending, GPU use, new data exports, training or publication. No pilot
calls or pilot results exist. Numeric settings below are recommendations awaiting review,
not an executable configuration or a claim of preregistration. After approval, freeze an
execution version and its hashes before collecting new responses. Preserve this draft.

## 1. Decision this pilot should inform

Determine whether a small, controlled within-model interface study is worth pursuing
before investing in a larger rehabilitation-agent benchmark. Do not attempt to prove
that existing agents necessarily fail, or that this simulator supports clinical care.

The recommended contrast is **the same frozen LLM reading a serialized structured
observation versus controlled language carrying the same information**. Both are token
inputs. The structured condition is not a native numerical RL observation interface.
Any later native-vector RL versus LLM comparison is a comparison of agent systems, with
different learning, computation and prior knowledge, unless those confounds are resolved.

This draft narrows the next experiment, not the entire project's eventual scope. It
does not change M1, its reward, or the existing CPU scientific findings. It does not
approve the larger future matrix in [EVALUATION_PROTOCOL](EVALUATION_PROTOCOL.md).

## 2. Evidence motivating the design

The [expanded CPU report](../reports/night_20260911/FINAL_REPORT.md) examined 240 distinct
atlas patients across 20 tasks and 6,480 related allocation cases. Overall oracle-minus-
uniform median utility was approximately 0.001319, with a 95th percentile of 0.009450.
An exploratory ordinary balanced-front rule reduced median regret to approximately
0.00000813. These are simulated mean-outcome units, not clinically important changes.
Related budgets/horizons are not independent patients; the sample was equal-task coverage,
not population weighting. The all-data fitted atlas is not an independent clinical test.

The separate synthetic nine-candidate study found feedback benefits in some low-noise
conditions and little or adverse benefit in others. Better predictions did not always
yield better decisions. Its priors remain idealized and are not patient-trained priors.
Existing 384 language/vector materials passed software parity checks; no LLM was tested.

Consequences:

- Measure format compliance and action changes separately from utility changes.
- Use simple baselines and absolute headroom; a near-optimal result can reflect an easy
  allocation problem rather than sophisticated reasoning.
- Do not select difficult cases after inspecting a model's errors or privileged regret.
- Use synthetic inputs first as a proposed data-minimizing pilot, not as a substitute
  for validation on realistic language or independently estimated patient models.

## 3. Questions, hypotheses and limits

| Question | Proposed measurement | Interpretation boundary |
| --- | --- | --- |
| Does serialization change reliable action submission? | Paired first-response invalid/failure rate, L0 minus J0 | Same-model interface effect, not native RL versus LLM |
| Does it change useful decisions? | Privileged conditional action loss on fixed histories; paired closed-loop mean utility | Model-conditional decision quality, not treatment efficacy |
| Are wording/order/number-format changes consequential? | Alternate language versus L0, compared with repeated same-format calls | A diagnostic of template robustness, not validated clinical-language understanding |
| Does information loss interact with representation? | Matched rounding/missingness difference-in-differences | Cannot attribute missing information itself to prose |

There is no assumed direction of effect. A null-looking small sample is inconclusive,
not proof of equivalence. The experiment does not identify an agent's internal reasoning,
the general value of feedback, or Bayes-optimal behavior. Existing analytic and inference
diagnostics supply context, not answers that may be shown to the evaluated model.

## 4. Proposed data and selection, frozen before responses

Recommend a synthetic-only primary pilot using the already documented affine parameter
family in [NIGHT_PROTOCOL](NIGHT_PROTOCOL.md) and
[night_parameter_family.json](../configs/experiments/night_parameter_family.json).
Do not load atlas patient rows, manuscript text, real outcomes or patient identifiers
into the pilot request builder. Synthetic reuse is a proposed next-study choice, not
approval to send even these inputs to an external service.

Proposed 24 worlds: three truth/prior conditions x two noise scales x two initialization
conditions x two independent random tapes. These are synthetic simulation replicates,
not 24 patients sampled from a clinical population:

| Truth/prior condition | True alpha | Candidate support and weights |
| --- | --- | --- |
| In-support, matched support | 0.5 | Nine evenly spaced alpha values in [0, 1], uniform weights |
| Off-grid truth, skewed prior | 0.5625 | Same full support, positive weights proportional to exp(-4 alpha) |
| Out-of-support truth, skewed prior | 0.9375 | Nine evenly spaced alpha values in [0.25, 0.75], same weighting rule |

Cross each with noise scale 0.25 or 2 and initialization deterministic zero or stationary
OU. These cells intentionally bundle truth/support/weight differences: they are coverage
conditions, NOT an isolated causal estimate of prior mismatch. No extra truth values are
selected for favorable headroom. This small pilot does not span the full prior study.

Keep the existing synthetic horizon 12, dose unit 0.25, action units [0, 1, 2, 4], initial
budget 12 units and independent gaps from [1, 2, 7, 14] days with equal probability;
first-visit elapsed gap is zero. Zero dose is an explicit synthetic setting, not an
empirically validated recommendation. Preserve M1 exponents, noise convention, action
timing, Gaussian outcomes and primary reward mean(y); do not clip negative outcomes.
Use all completed history, padded to the fixed horizon, with no context truncation.

After approval, derive separate process/observation/initialization/schedule/render/order
seeds from SHA-256 of a frozen study seed and typed world/stream identifiers. Record the
derivation algorithm and actual seeds. Reserve distinct development world identifiers;
assert no collision with evaluation worlds or existing corpus provenance. New random
tapes provide prospective synthetic evaluation, not independent model-family validation.
The family and its earlier results have already been inspected.

Use the same 24 worlds for two stages, without selecting a subset by agent performance:

1. **Fixed-history probes:** generate histories with the uniform policy; take records
   immediately before zero-based visits 3 and 9 (48 records). Histories are identical
   across representation arms. No LLM action feeds into these probe histories.
2. **Closed-loop pilot:** start each world from visit zero separately for J0 and L0.
   Share exogenous random tapes and schedule across arms, not their endogenous histories.
   After different actions, their observations may legitimately diverge. Reset model
   conversation state between calls; explicitly provide the complete allowed history.

These stages reuse worlds and must not be pooled as independent samples. Existing 64
material records may help offline adapter development; they are inspected engineering
fixtures, not a fresh confirmatory set. Do not tune prompts on evaluation responses.

## 5. Interfaces and information permissions

Use `controlled_variants_v1` from
[language_variants.py](../src/rehab_benchmark/language_variants.py) for the proposed
materials. Its decoder is an offline audit tool, not a tool offered to the LLM.

| Arm | Agent-visible observation | Information |
| --- | --- | --- |
| J0 | JSON serialization of the canonical material's `vector` object: named numeric features, values and masks | Complete observable record |
| L0 | Canonical material's controlled `language.text` | Same record as J0 |
| L-label | `alternate_labels` language text | Same record |
| L-order | `shuffled_fields` language text, seeded order | Same record |
| L-number | `scientific_numbers` language text, round-trip precision | Same record |
| J-round / L-round | Matched `rounded_outcomes_1dp` views | Identically rounded past outcomes |
| J-missing / L-missing | Matched `missing_outcomes_half` views | Identically withheld past outcomes |

The last four arms are an optional separate stage, not part of the primary lossless
contrast. Masked vector zeros mean missing only when the explicit outcome mask is false;
they must never be interpreted as observed zero outcomes. Language uses explicit nulls.
Save both the assigned condition and the actual changed fields; no-effect rounding or
empty-history cases are not evidence about information removal. Never corrupt budgets,
action masks, task instructions or current timing in this pilot.

All arms receive the identical shared task description, units, field dictionary for BOTH
formats, M1 equations, permitted candidate prior and gap distribution, initialization
convention, reward and action constraint explanation. This shared prior is explicit task
knowledge, NOT the current world's true parameter vector. Recommend no demonstrations,
retrieval, tools, external memory, hidden scratchpad export or per-arm prompt tuning.
Providing the equations/prior reduces one source of unequal task knowledge; it does not
guarantee that an LLM can implement the classical planner.

Ordinary inputs include only task code, current visit/horizon, current and elapsed gap,
dose unit, initial/remaining budget, allowed action units, feasibility flags, completed
history and padding/missingness masks. No actual future gaps, latent state, truth alpha,
fitted patient parameters, source IDs, seeds, oracle plans or best-action annotations.
Candidate constants may coincide with truth in the in-support cell; identifying which
candidate is true is forbidden. The prior belongs to the declared task, not a truth leak.

**Never pass the outer material object to a policy.** It contains the original canonical
record, transformed record and provenance; that would undo information loss. Audit the
exact serialized request, not merely the selected nested object before prompt assembly.

Same model/revision, shared instructions, action schema, decoding settings, output limit,
tool restrictions and history coverage across arms. JSON gets no parser/planner tool
unless a separately approved tool condition gives equivalent access to both arms.
Natural token-length differences are part of the interface treatment: measure them, do
not truncate one arm to force identical token counts. Reject oversized requests before
execution; revise the protocol before collecting evaluation responses if necessary.

## 6. Actions, failures and comparison policies

Require the same strict action object in every arm: `{"normalized_dose": <number>}`.
No rationale is required. Retain the existing parser's finite/grid/budget checks and
minimum-feasible fallback, reserving future minimum doses. Reject booleans, nonfinite
values, duplicated keys and off-grid outputs according to the existing contract; do not
round a model's invalid choice into a valid one. Any grammar-constrained generation is
a distinct intervention requiring approval, not a quiet fix to one arm.

Disable SDK automatic retries and semantic repair calls for the proposed pilot. A timeout,
empty/refused/malformed response or transport error consumes one attempt and uses the
same fallback in either arm. Save the original response/error, parse decision, requested
action when available, executed action, and reason. Do not retain authorization headers,
tokens or credentials. Five consecutive transport failures stop new calls and mark the
run interrupted, without discarding the failures already observed.

Offline comparators: uniform and balanced-front, plus fixed-prior and posterior-updating
unknown-schedule planners on the complete-information cells. Both inference planners
receive the same declared candidate family/noise/schedule distribution as the LLM; only
mixture-weight updating differs. Their model-specific computation differs from an
unaided LLM: these are performance references, not representation-effect controls.
The current approximate planners ignore future information value and are not Bayes
optimal. Do not claim existing planners support rounded/missing observations correctly;
those observation likelihoods would require a separately specified implementation.

The exact discrete oracle receives true parameters and the full future schedule solely
in a trusted scoring path. It receives no future noise/outcomes. It is a privileged upper
bound under the frozen additive-noise reward, not a fair unknown-information competitor.

## 7. Endpoints and analysis plan

### Stage P: fixed-history probes

Primary endpoint: difference in first-attempt invalid-or-failed action rate, L0 minus
J0, using the first call for each arm and all 48 scheduled records. Report each failure
category and raw numerator/denominator. Requests prevented by a run-level stop are
`not_attempted`, not successful/invalid responses; an incomplete run cannot claim the
full planned estimate. Also report attempted-call operational rates separately.

Secondary: feasible action disagreement, normalized dose differences, and the loss of
each executed action followed by an optimal continuation relative to the best feasible
action and continuation from that same state/budget. Compute this privileged conditional
loss analytically with the true parameters/schedule; scale it by the full episode horizon.
Past rewards cancel. This scores a single choice, not the actual future LLM policy.
Tie-aware optimal-action checks must admit all actions within a fixed numerical tolerance
(proposed 1e-10 outcome units); exact agreement with one arbitrary oracle tie-break is
not an accuracy definition. Report raw requests and fallback-inclusive loss separately.

L-label/L-order/L-number comparisons are secondary diagnostics. Repeat J0 and L0 once
per record to estimate within-format instability. Use only the first calls for the primary
contrast, not whichever response looks better. A fixed seed/temperature cannot establish
provider determinism; preserve returned model metadata and timing/order.

### Stage C: closed-loop pilot, only if separately released

Primary endpoint: paired episode mean utility difference `utility_L0 - utility_J0` over
the 24 worlds. Report both utilities, regrets to the paired oracle, baseline gaps, budget
use, action sequences and per-arm fallback/error rates. Since additive noise cancels in
paired allocation differences, independently reconstruct action-dependent expected
utility; do not repeatedly simulate identical allocations to estimate this difference.

Show absolute oracle-minus-uniform and oracle-minus-balanced-front headroom alongside
performance. Differences between two nonoracle policies may have either sign; an
oracle-minus-policy regret below negative numerical tolerance is a validation failure.
Do not divide by
near-zero headroom. If normalized scores are included, show numerator, denominator and
count with denominator <=1e-10 excluded from that ratio, never from raw summaries.

### Optional information-loss stage

On the same fixed histories compare matched rounding and missingness arms against their
own complete-information reference. Report `(L-loss - L0) - (J-loss - J0)` for each metric
with its sign defined. This is an interaction, not a pure representation effect of losing
information. Do not add masked closed-loop inference experiments within this draft.

### Uncertainty and multiplicity

The cluster is one synthetic world/random-tape realization, preserving its two probe
visits, arms and repeats together. Use paired, stratified resampling within the 12 design
cells (two worlds per cell), 2,000 seeded bootstrap draws, equal cell weights. Report all
world-level values and the severe small-sample limitation; intervals are descriptive,
conditional on these chosen synthetic truths, not population or patient intervals.
Do not pool steps, variants or repeated calls as independent subjects. Do not interpret
secondary contrasts or many subgroups as confirmatory discoveries. No power calculation
or population-equivalence claim is justified by this pilot size.

## 8. Proposed stages and hard call budget

| Stage | Planned attempts | Release condition |
| --- | ---: | --- |
| Development formatting checks | 4 separate development records x 2 formats = 8 | Owner approves provider, export and caps; offline gates pass |
| P: primary and expression probes | 48 records x 5 arms = 240 | Freeze prompts after development; no evaluation-driven tuning |
| P: repeated canonical calls | 48 records x 2 arms = 96 | Same approved P batch; no selective repetition |
| C: closed-loop J0/L0 | 24 worlds x 12 visits x 2 arms = 576 | Review P report and obtain owner release |
| Optional matched information loss | 48 records x 4 arms = 192 | Separate owner release; masking gates pass |

Initial development + P ceiling: **344 attempts**. With C: **920**. With the optional
stage: **1,112 total**, including failures; no uncounted retries, warm-ups or model
selection sweeps. These are upper bounds, not a requirement to consume them. Running
only the initial stage does not authorize the remainder. Use one model version, no
training, one in-flight request, and randomized seeded order within paired probe records
and closed-loop world pairs. Record chronological request order for drift diagnostics.

Proposed per-attempt ceilings: 4,096 input tokens and 512 total billable generated tokens
where the provider exposes an enforceable limit including any reasoning tokens. A
provider without an enforceable all-generation bound needs a revised cap design before
use. Full optional ceiling is 4,554,752 input and 569,344 generated tokens; actual prompts
must be measured offline after model selection. These limits may be too small for the
shared prior/history: if so, stop and revise before evaluation, never silently truncate.

Provider/model/revision, monetary cap, rate limits, request timeout, batch wall-time cap
and approved input-export route are **unset**. No estimated price is asserted. An unset
field is a hard stop, even if a service is advertised as free. The runner must reserve
the maximum possible cost before each call and reject calls exceeding either the token,
attempt or monetary balance. Any unmeterable charge path requires a new design/approval.
Do not read credentials during offline preflight. No GPU or remote job is necessary for
protocol drafting; this document selects no hosting platform.

Any later CPU preparation uses a newly approved ledger, one compute process, single-thread
numerical libraries, <=2 GiB total memory, <=10 minutes per experiment and a proposed
<=10-minute aggregate preparation/replay allowance. Do not reset or reuse the completed
night goal's ledger as fresh authorization. No execution budget is granted by this draft.

## 9. Continue / revise / pause rules for owner review

Suggested screening tolerances, to be approved before responses: 5 percentage points
for invalid/failure rate and 0.005 mean-outcome units for utility or horizon-scaled action
loss. They are engineering/scientific screening choices, not clinical thresholds or
data-derived power claims. Report effects continuously, even below these thresholds.

- **Stop for integrity:** any hidden-information leak, unequal observable information
  in a purported parity arm, corrupted inputs, missing cost controls, unreconstructable
  response/action/metric, or unauthorized export. Preserve partial results as failed.
- **Revise before further calls:** development formatting fails, or more than 5% of
  attempted P calls in either canonical arm fail/are invalid. Diagnose schema/transport
  versus decision behavior. Evaluation-informed prompt changes create a new exploratory
  version, not a repaired confirmatory result; C remains locked.
- **Evidence favoring an interface study:** paired format effects exceed a proposed
  screening tolerance, have a consistent direction across worlds and are not adequately
  explained by same-format repeat variability or outages. This motivates replication;
  it does not establish a general LLM limitation. Owner review is still required for C.
- **Evidence weakening a decision-performance study:** canonical arms and simple policies
  are close to oracle and representation differences are smaller than the tolerance.
  If the 95% interval lies within the utility tolerance AND the 90th percentile of
  oracle-minus-balanced-front headroom is <=0.005, recommend pausing a larger M1 utility
  benchmark for this setting. Do not claim statistical equivalence or universal ease.
- **Inconclusive:** uncertainty overlaps meaningful effects in both directions, transport
  failures dominate, or action changes have almost no utility consequences. Deliver that
  finding without automatic expansion. The owner may choose a justified replication.

Do not change the direct-effect term, reward, budget/grid after seeing responses to
produce larger gaps. New physiology, clinical-note collection, empirical prior refitting
or a different scientific endpoint requires a separate protocol and owner decision.

## 10. Implementation status and acceptance queue — not done yet

Existing components: CPU M1 environment, strict actions/fallback, paired noise tapes,
classical policies, analytic oracle, language material rendering/decoding and CPU replay.
Current material schemas are not transparently accepted by existing production policies.
There is no verified pilot LLM adapter, cost ledger, serialized-request privacy gate,
probe runner, API-response replay adapter or executable config for this draft.

After implementation is separately authorized, the next agent must:

1. Read README, AGENTS and all docs; add a distinct pilot artifact type without altering
   frozen references, manifests or old run validators. Freeze code/config/template/input
   hashes and declare any uncommitted state truthfully.
2. Build offline fixtures and a request whitelist; independently decode J0/L0 to equal
   canonical records, and loss arms to equal transformed records. Audit entire requests
   for provenance originals, hidden truth/schedules and unintended answer hints.
3. Use fake responses to test valid actions, ties, malformed/duplicate keys, refusals,
   timeouts, missing usage, budget exhaustion, interruption and zero-attempt runs. Verify
   no SDK retries and no network access in offline mode. Counterfeit rehashed metrics
   must fail semantic validation, not merely pass checksum verification.
4. Validate fixed-history scoring against exhaustive tiny action continuations; verify
   noise cancellation and closed-loop policy/noise separation. Rerun metric reconstruction
   from saved executed actions, independent of summary files.
5. Reconstruct policy inputs, parsing/fallback and environmental trajectories from saved
   responses without new model calls. This is artifact replay, not a claim that a service
   can regenerate identical responses. Current CPU replay alone does not cover this.
6. Check installation and offline fixtures from an unrelated working directory and
   isolated environment. Preserve the existing limitation: same-machine macOS checks
   are not a Linux/other-computer or authenticated remote-download validation.
7. Produce a signed-off offline gate report and owner-approved execution config before
   enabling any model adapter. Passing tests alone does not supply missing authority.

## 11. Outputs, provenance and handoff

This draft is stored in `docs/REPRESENTATION_PILOT_PROTOCOL.md`. It creates no run folder.
Future authorized execution must use a NEW `outputs/runs/<unique_pilot_id>/` directory,
never overwrite a night run. Proposed pilot bundle (not current implemented schema):

- `protocol.snapshot.md`, approval record without secrets, resolved config, template
  files, code/dependency/platform versions and input/source hashes;
- privileged world plan and random tapes, separate from policy-visible requests;
- record/condition selection manifest, original canonical and transformed records,
  render seeds and exact changes, in runner-only artifacts;
- append-only request/response JSONL with full non-secret prompts, provider/model
  revision, sampling parameters, ordering, timestamps, token/cost accounting, failures,
  raw/parsed/executed actions and fallback reasons;
- full closed-loop trajectories when C is run; per-probe scores for P rather than
  fictitious closed-loop trajectories; all scheduled/not-attempted identifiers;
- per-world metrics, paired contrasts, bootstrap seed/draw specification, resource ledger,
  semantic replay/validation report, deviations, and an English human-readable report;
- a final manifest with SHA-256 and sizes, completion/failure status and remote revisions
  explicitly null while unpublished. Use JSON/JSONL/Parquet as appropriate; plain txt logs
  supplement structured evidence, not replace it. No trained checkpoints are expected.

Missing required synthetic family/specification or mismatched hashes is a hard stop;
do not replace it with fabricated constants. Atlas/private-input work additionally stops
when payloads/access or a trusted immutable 40-character input revision are missing.
An explicitly synthetic-only manifest may declare atlas `not_used`; it must not claim
full input hydration. Never fall back to a mutable `main` revision.

Future destinations remain those in [REMOTE_STORAGE](REMOTE_STORAGE.md): private GitHub
`ywen0511/adaptive-rehab-agent-benchmark` for reviewed code/configs/docs/small summaries;
HF dataset `ywen0511/adaptive-rehab-inputs` for frozen inputs; HF dataset
`ywen0511/adaptive-rehab-runs` for complete run bundles; HF model
`ywen0511/adaptive-rehab-models` only for later authorized learned checkpoints. This
draft uploads nothing, grants no credential access and does not complete remote delivery.
Use `complete_local_unpublished` only after local validation, never remote `complete`.

Historical receipts in `reports/night_20260911/` describe their original snapshots.
This new document and README navigation are later documentation changes; do not update
old hashes to imply they were part of the earlier tested release. Frozen scientific
inputs, code and historical experimental results remain unchanged by this drafting task.

## 12. Owner decisions before the next phase

1. Approve or reject the narrower same-LLM serialized-interface question and the proposed
   synthetic-only, 24-world design. Recommended: approve this small scope, not a claim of
   native-vector RL parity or clinical-language realism.
2. Separately authorize offline adapter implementation and its CPU verification budget.
   This can precede provider credentials or any model calls.
3. Before calls, select one exact model/deployment and approve the input-export boundary,
   enforceable token/cost/time caps and development/P batch (maximum 344 attempts).
   All remain unset; drafting approval does not authorize spending or external processing.
4. Approve screening tolerances, then review P evidence before releasing C (576 additional
   attempts). Information-loss probes (192) and every larger expansion are separate choices.

Recommended immediate next action: owner review of this draft, followed by an explicitly
authorized **offline-only adapter/preflight implementation**. Do not jump directly to
GPU, live calls or uploading the repository. A completed protocol draft is not a completed
pilot, remotely delivered benchmark or completed rehabilitation research project.
