# Local offline completion report

Base: `zt_0924`, `a58aa55e11014cb8cb30b33d92a9e3e5daf5d112`.
Local branch: `fix/offline_acceptance_20260924`. Status: **local implementation and
synthetic verification complete; original-data acceptance and publication incomplete**.
No commit, push, HF upload, new model call, GPU use or paid service occurred this phase.

## Completed locally

1. **Fixed-history validator.** New `evidence_audit.fixed_history_validator` checks
   the frozen denominator/model scope, exact uniform-history reconstruction,
   permitted first and conditional repair requests, journal model/plan binding,
   prior exclusions, tool outputs, known token usage, response/fallback accounting
   and independent convolution/DP losses. It compares every fixed-record CSV field
   and optionally the complete fixed summary and historical ranking-recovery CSV.
   Missing, extra, uncertain, inapplicable-repair and semantically changed evidence
   is refused. Undefined conditional means remain undefined, never zero-filled.
2. **Public asset hardening.** The main path was already strict; the receiving
   report's broader claim was incorrect for the committed source. Removed the
   remaining private instrumentation reader; counters now come from the validated
   panel and absent counters fail. Secondary pairings require exact identities,
   never silent intersections. Added explicit historical uncertainty-method lineage
   without changing the estimator or choosing a new scientific estimand.
3. **Missing-Git portability.** Numerical artifact generation no longer throws
   `FileNotFoundError` when Git is absent. Missing/timed-out provenance stays
   explicitly unknown and conservatively dirty; source hashes are retained.
4. **Environment inventory and delivery.** Added a credential-free/no-GPU environment
   snapshot/comparison tool and reusable same-machine copied-checkout check. The
   code-only packaging allowlist now includes root-level handoff prompts, subject
   to the same path/size/credential-pattern checks.
5. **Scientific/documentation corrections.** Separate [errata](ERRATA.md) records
   the loader, coverage-table, CI-width/conservatism, point-formatting, per-model
   count and environment-attribution issues. Historical reports remain untouched.
6. **Manuscript revision package and actionable prompt.**
   [MANUSCRIPT_REVISION.md](MANUSCRIPT_REVISION.md) supplies replacement language
   and a full claim/asset reconciliation checklist. The new root
   [receiving prompt](../../PROMPT_REAL_EVIDENCE_FINISH_20260924.md) assigns only
   existing-evidence CPU verification and manuscript reconciliation when the owner
   forwards it. README/AGENTS/docs route to the current status, not old live queues.

## Additional substantive finding

The historical critical-default-loss calculation uses a common scalar fallback
loss, whereas actual fallback loss depends on **each model's invalid subset**.
Equal valid rates therefore do not guarantee invariant observed rankings. A new
two-record synthetic counterexample tests that fact. Repair conditions add another
component. This is a mathematical/source-code finding, not a claim that any actual
historical pair is misranked.

The new validator reports exploratory reversals calculated from actual reconstructed
executed losses across defaults, including a numerical-near-tie diagnostic. It does
not approve a new primary endpoint, call enum decoding counterfactual ground truth,
or treat related pairs/conditions as independent patients. See errata and manuscript
instructions before interpreting `rank_inversion.csv`.

## Verification actually performed

| Check | Result and boundary |
| --- | --- |
| Isolated locked install | Cached free packages; managed Python 3.11.16, NumPy 2.4.6; root lock unchanged |
| Initial new targeted tests | 37 passed; one earlier invocation failed because the test-staging parent did not exist; failure preserved |
| Intermediate full suite | 481 passed, 53 skipped, zero failed |
| Final full suite | **482 passed, 53 skipped, zero failed** (`checks/full_suite_final.log`) |
| Fixed synthetic evidence | 3 synthetic models, 2 histories, 3 conditions, 2 agents, 2 views; 864 exported counterfactual rows and 432 summary cells reconciled |
| Invalid/failure/repair cases | Fenced JSON, unclosed reasoning, service error, failed repair, successful repair and zero-valid groups included |
| Semantic refusal | Missing/extra/uncertain calls, altered requests/priors/tool/history, rehashed false plans, unknown usage, changed/NA/dropped/duplicated metrics and summaries rejected |
| Synthetic public assets | 33 declared conditions / 4,800 records; endpoints, sensitivity, figure and manuscript assets generated; duplicate identities rejected before output |
| Copied-checkout portability | 716 files copied, separate locked venv, unrelated cwd, 76 targeted tests passed; detailed receipt under `outputs/local_completion_20260924/portable_v1/` |
| Missing Git, actual subprocess | One synthetic episode, seven policies, two views, eight visits: 112 transitions generated and replayed with Git absent from PATH |
| Missing input / unlocked revision | Expected refusal verified by exit status AND error reason, not counted as accidental failures |
| Lint and formatting | Active `src/tests/scripts` plus changed/new audit modules checked; `git diff --check` passed |

The copied-checkout check preceded the final expansion of synthetic error variants;
the final main-checkout suite includes those additions. The numerical validator code
and its observed-reversal diagnostic were already present in the copy. No claim of
Linux, original producing-environment or authenticated remote acceptance is made.

The 53 skips are listed in the final log: restricted inputs/reference payloads,
historical evidence, BALROG/historical study code and separately supervised pilot
checks. These are NOT passes. The old producer-side 3 empirical failures have NOT
been resolved by skipping those inputs on this Mac.

## Evidence preservation, resource use and provenance

The new report directory records the pre-implementation plan, every supervised
command/exit/resource receipt, environment inventory, failures and final integrity
manifest. `FINAL_VERIFICATION.json` lists changed/new-file hashes and checks all
Git-tracked historical reports, paper files, reference manifests, root lock and
execution/remotes configs against the base commit. Its self-generated hashes are
integrity records, not independent original-data authentication.

Substantive checks used one compute process and one thread per numerical library,
<=600 seconds per command and sampled process-tree RSS <=2 GiB. Actual durations
and peaks are in `checks/resources.jsonl` and summarized in the final receipt. The
monitor is cooperative sampling, not a kernel memory sandbox. No large training or
new empirical model evaluation was attempted.

Initial setup selected a Conda **base interpreter** for a new project-local venv;
before tests this newly created venv was replaced with a managed Python 3.11.16 venv.
The existing Conda/system environments were never modified. `sysctl hw.memsize`
was sandbox-denied; Python reported 32 GiB physical memory, disk about 585 GiB free.

## Explicitly not completed here

- Original atlas authentication and real fixed-history/Stage-D/nine-model replay.
  Original raw artifacts remain on the producing machine/private staging.
- Reconstruction and acceptance of an isolated historical numerical environment.
  Version inventories alone are not a lock; exact state hashing remains unchanged.
- Full empirical aggregate/rank/parser/default-only acceptance. Optional summary and
  ranking-recovery coverage is not the entire paper's rank-claim surface.
- Refreshing the seven empirical bounds or generating a newly validated paper/PDF.
  Rounded report values are insufficient to regenerate authentic assets. Historical
  manuscript/PDF files are preserved; the new revision package is not submission-ready.
- Choosing a primary statistical estimand, obtaining more independent runs, or
  diagnosing live model nondeterminism from raw requests never preserved.
- Publishing any of this phase's changes or delivering later raw runs to HF.

## Recommendation and next step

Do **not** start another GPU/model experiment to resolve these engineering issues.
The highest-value next task is the new receiving prompt: exact-environment and
raw-evidence checks on the producing machine, remaining ranking/aggregate checks,
then complete manuscript regeneration/review. These tasks require no new model
tokens or paid services. Owner decisions are still needed for a changed estimand,
new live evidence collection and publication, not for ordinary offline bug fixes.

This phase completes the locally feasible implementation package, **not the research**.
Review the changes before any new private-branch push; older publication permission
is not treated as automatic authorization for this phase.
