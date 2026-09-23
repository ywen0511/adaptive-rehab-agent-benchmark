# Manuscript revision package (no empirical regeneration claimed)

These are evidence-bound replacements and a required revision checklist, not a new
submission-ready paper. Preserve `paper2/`, its old PDF and the prior audit PDF as
historical sources. Build the next complete manuscript in a NEW report/run directory
only after original-data checks. All empirical numbers must come from accepted
regeneration, not transcribing rounded values from a report.

## Ready-to-use language

### Reproducibility

> Offline replay and live model regeneration are distinct. The receiving audit
> reports exact closed-loop replay in the producing numerical environment, but
> not in the repository's default locked environment. Last-bit differences in
> reconstructed floating-point records change their exact JSON-based state hashes.
> No identity tolerance was loosened during acceptance. Environment reconstruction
> and portable exact replay remain separate requirements; these findings do not
> establish that live model calls regenerate the same responses.

Replace this only after documented clean-environment replay actually passes. Do not
attribute the drift solely to NumPy unless Python/build/other factors are controlled.

### Uncertainty

> The reported model–floor contrast directions persist across the three evaluated
> interval constructions on these observed runs and worlds. This sensitivity is
> not a calibration test. Two model runs do not establish nominal coverage for
> a population of future runs, and BabyAI intervals condition on its observed floor
> realization. Any broader replication claim requires additional independent evidence.

The final choice of a primary estimand is still an owner decision. Until then preserve
historical estimates as reproduction results and label conditional/crossed-run methods
as sensitivity analyses. Align captions, abstract, results, limitations, tables and
figures; do not display different interval scopes under one undifferentiated "95% CI".

### Fixed-history attribution

> At fixed histories, the executed score decomposes into valid model actions,
> successful repair actions and fallback actions, with each component averaged
> over the states on which that source actually executed. The mean loss on valid
> model outputs is conditional on validity; its state subset can differ across
> models. Invariance to a post-hoc fallback substitution does not establish unbiased
> intrinsic model ability or recover an unobserved action on an invalid response.

### Ranking comparisons

> We compare rankings across explicitly named harness conditions. Enum-constrained
> decoding changes the evaluated system and is a reference condition, not verified
> counterfactual ground truth for unconstrained generation. Models without valid
> first responses have undefined conditional-on-valid scores and are reported
> explicitly rather than assigned zero or silently treated as fully covered.

The historical critical-default-loss calculation assumes a common scalar fallback
loss. It must not be interpreted as an observed reachability test when invalid subsets
differ, or used unchanged for repaired conditions. Use observed default-induced
reversals from accepted records; keep any common-constant calculation labeled a
hypothetical diagnostic under its assumptions. See the synthetic counterexample in
`evidence_audit/tests/test_fixed_history_validator.py`.

### Scope

> Rehabilitation results are conditional on a descriptive M1 simulator. They do
> not establish causal dose effects, independent patient validation, realistic
> clinical-language performance or safe automated treatment. Structured JSON and
> controlled English comparisons are not native-vector RL versus language-model
> comparisons. Public-environment findings do not by themselves identify a
> representation effect in the rehabilitation task.

## Required artifact-by-artifact work on the producing machine

1. Atlas verification with the prior trusted manifest digest; preserve its weaker
   byte-since-receipt claim, not end-to-end original-generation authentication.
2. Both Stage-D models and all nine main-study models: fresh success/failure JSON,
   exact commands, environment inventory and source hashes; disclose environment scope.
3. Fixed histories: run the new validator on original journals/CSV. Reconcile every
   conditional repair and failure, optional summary and ranking-recovery tables.
4. Other claim surfaces: independently reconcile parser sensitivity, closed-loop
   aggregate/ranking tables and default-only rollouts. Do not assume the fixed
   validator covers these. Remove/defer unverifiable claims instead of marking passed.
5. Public panel: full trusted manifest, record identities and required tapes; duplicate
   invocations only in a separately documented quarantine copy. Never choose by score.
6. Regenerate macros, all relevant tables and figures into the new directory. Compare
   full-precision values and file hashes; explain every change. The old seven-bound
   mismatch cannot be corrected safely by copying rounded report values.
7. Mark first-run versus replicate-pooled descriptive summaries explicitly. Avoid
   inferring general run variance from reproducibility of a deterministic floor.
8. Trace each numerical statement (abstract through supplement) to source artifact,
   selection scope, method, sample unit and acceptance receipt. Report exclusions,
   skipped tests and incomplete claims. Compile and visually inspect the new PDF.

Do not submit, publish publicly, upload data or start new model/GPU calls under this
revision package. If an unresolved scientific choice prevents final publication wording,
use an internal-draft marker and report the choice rather than approving it silently.
