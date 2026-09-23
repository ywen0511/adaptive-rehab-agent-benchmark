# Receiving-agent prompt: recover existing evidence and complete offline acceptance

## Your assignment

Execute this prompt when the owner directs you to read it. Do not merely summarize
it or return another plan. Complete the permitted checks, preserve evidence, and
return an acceptance report. You do not need repeated confirmation for ordinary
offline implementation details. If one check is blocked, complete the independent
checks and report the exact blocker; never fabricate a pass.

This is an existing-evidence recovery and CPU-only acceptance task, NOT permission
to rerun the model study. It supersedes older execution queues in `prompt.md`,
`NEXT_STEP_PLAN*.md`, and earlier research-completion prompts for this assignment.
Repository privacy, immutable inputs and execution-policy gates remain mandatory.

Repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark

Receiving branch: `fix/local_closure_20260923`

Required audit-code ancestor: `cd49b60892e700bf3a5b79226dbac4fc36bc6d46`

This prompt was added AFTER that audit commit. Fetch the branch tip, retain this
prompt, verify that the required commit is an ancestor, and record the actual HEAD.
Do not reset to the ancestor and thereby lose this prompt. Preserve any existing
local modifications; use a separate worktree/local branch if necessary. Do not
overwrite or merge into `main`, `zt_0923`, or the owner's handoff branch.

## Read before execution

1. [Local audit handoff](docs/LOCAL_AUDIT_HANDOFF_20260923.md).
2. [AGENTS.md](AGENTS.md) and [README.md](README.md).
3. [Local completion report](reports/local_review_20260923/FINAL_REPORT.md).
4. [Statistical audit](reports/local_review_20260923/STATISTICAL_AUDIT.md).
5. [Private release](docs/PRIVATE_RELEASE.md) and
   [zero-cost handoff](docs/ZERO_COST_HANDOFF.md).

Follow the repository's additional required reading before modifying implementation
code. Historical audit-phase no-push statements describe the earlier local work;
the owner's permission to publish that handoff does NOT authorize you to upload
new results. This prompt permits the receiving offline checks below only.

## Non-negotiable boundaries

- ZERO additional monetary cost. No paid APIs, paid compute/storage, credit purchase,
  subscriptions, overage, hosted CI or paid fallback. If billing is uncertain,
  stop the affected operation and identify the uncertainty.
- No real-model generation, GPU jobs, training or new model evaluation, even if
  hardware or a subscription is available. Ordinary coding-agent assistance is not
  permission to invoke an evaluated agent on the research inputs.
- No commits, pushes, merges, HF uploads, PRs, permission changes or public release
  without separate owner approval. Save this task's results locally first.
- Never transmit restricted episodes, patient identifiers, privileged parameters,
  raw research prompts/replies or credentials to the coding service/chat. Process
  restricted artifacts with local scripts and report sanitized summaries only.
- Original runs, atlas, frozen reference files/manifests and selections are read-only.
  Copy when needed. Do not overwrite old results, repair logs in place, reset old
  ledgers, or replace missing data with synthetic records.
- Do not change the reward, clinical mechanisms, splits, data uses, final estimand
  or scientific claims to make a validation pass. Record decisions for the owner.
- Free dependencies may be installed only into an isolated environment. Do not
  alter system/Conda environments or globally unlock execution policies.
- Use bounded, single-process CPU checks and single-thread numerical libraries.
  Follow the documented supervisor (600 seconds and 2 GiB per check). Do not
  bypass a cap or split a failing job to conceal its workload. If necessary,
  report the required resources and continue unaffected checks. There is no
  requirement to keep running for an arbitrary number of hours.

## 1. Establish a new acceptance workspace

Record HEAD, platform, Python, dependency versions, working-directory layout and
the current execution-policy hash. Check that the branch includes the required
audit-code ancestor. Do not blindly run cluster-specific historical shell scripts.

Create a unique run ID such as `receiving_acceptance_<UTC timestamp>` and two NEW
directories under the checkout:

- `outputs/receiving_acceptance/<run_id>/`: restricted inventories, replay outputs,
  raw diagnostics, intermediate tables and logs needing access control.
- `reports/receiving_acceptance/<run_id>/`: sanitized plan, configuration, resource
  usage, acceptance summary, issue list, file hashes and final owner-facing report.

Do not reuse `reports/local_review_20260923/` for new outputs. Those are historical
audit artifacts, not your output directory. Local storage is staging, not remote
delivery. Identify which files would eventually belong in private GitHub versus
private HF, but do not transfer them under this prompt.

Save a plan before inspecting scientific outcomes. Distinguish planned checks from
later exploratory analyses. Record every command, input revision/hash, result and
failure. Test success on synthetic fixtures is software evidence only.

## 2. Inventory and authenticate existing evidence

Locate the files already produced on your machine/cluster. The exact required
artifacts and known run names are in the local handoff. At minimum recover:

- Original atlas `20260912T221315Z_atlas_build_1f070f`, privileged episode file,
  metadata, manifest, provenance and an independently trusted ORIGINAL manifest
  digest from a previously frozen receipt.
- `followup24_v1_20260915T015604Z`: release, selection, priors, Stage-D frozen plan,
  BOTH models' raw journals, step trajectories and exported episode metrics.
- `harness_attr_20260916T034836Z`: original release, frozen plans, selected episodes,
  priors, ALL planned-model journals and steps, and `closed_episodes.restricted.csv`.
  Also inventory fixed-history raw records/journals and aggregate results needed
  for the separate ranking/table audit.
- Corrected BabyAI/Crafter raw JSON records and action CSV tapes for every reported
  condition and replicate, original job/seed configurations, initial-state identity
  evidence, model/runtime revisions and provenance. Preserve quarantine exclusions.

Produce a restricted full inventory and a sanitized completeness summary. A current
self-manifest alone is not original provenance; a fresh hash cannot authenticate
the historical parameter values. If an original anchor is unavailable, record
that limitation and do not label the atlas authenticated.

The configured September 12 HF snapshots do not contain all these later artifacts.
Do not mistake initial delivery success for delivery of the later studies. Use
local producer files first. If private access is missing, report the exact resource
and access needed; do not ask for credentials in chat, make anything public, or
switch to a different dataset/revision as a workaround.

## 3. Install and test the offline environment

From the checkout root, use the locked CPU dependencies with the `audit` extra:

```bash
uv sync --locked --all-groups --extra audit --extra hub
```

Run the documented bounded tests, including `tests`, `followup24/tests`,
`harness_attr/tests`, and `evidence_audit/tests`. Preserve pass/fail/skip counts and
each skip reason. Hydrate/verify frozen reference payloads only through the
authorized pinned-input path if those checks require them. Never count unavailable
private-data or BALROG tests as passed. Check imports/replay from a non-project
working directory using the documented module path.

Linux/cluster acceptance here is new evidence; the preparing agent tested only a
copied directory and a fresh environment on the same Mac.

## 4. Execute real-artifact replay and metric reconciliation

Use the exact module commands in `docs/LOCAL_AUDIT_HANDOFF_20260923.md`, with locally
resolved verified paths and outputs under YOUR new acceptance directory:

1. `evidence_audit.verify_atlas`: self-integrity plus the independent original
   manifest anchor and selection lineage.
2. `evidence_audit.closed_loop_validator`: complete two-model Stage-D scope.
3. `evidence_audit.harness_closed_validator`: complete MAIN-study planned-model,
   five-condition, agent/view and episode scope.

Do not narrow model lists to hide absent or failing conditions. Report coverage
by model, condition, agent/view, episode and step; raw request/reply agreement;
fallback/taxonomy/token/budget checks; reconstructed outcomes; and exported metric
agreement. Preserve all failures and their denominators.

The two-model Stage-D pass does NOT validate the nine-model main study. The main
closed-loop pass does NOT validate fixed-history rankings, original input
authenticity, or the final aggregate tables automatically. Reconcile aggregate
tables against accepted episode-level results separately and mark uncovered claims.

If a validator has a reproducible software defect, preserve its failing input
reference, add a minimal synthetic regression, and make a scoped local fix after
the required repository reading. Do not alter original artifacts, bypass an
information/identity check, loosen a tolerance just to pass, or hide the initial
failure. Report the local patch and rerun the affected regression and acceptance.

## 5. Validate public panels and investigate uncertainty

Construct the expected-world manifest from the ORIGINAL frozen design and
versioned seed function, not from whatever successful files are present. Record
the derivation and source hashes; nonempty `design_source` text is not proof of
authenticity. Include all consumed conditions and required replicates. Require
action tapes for action-sequence claims.

Run the strict public endpoints and uncertainty sensitivity tools. Use the shared
manifest across endpoints, macro generation and figures. Never substitute zeros
for missing scores or silently intersect incomplete identity sets.

Report absolute contrasts and the differences between:

- the historical bootstrap, reproduced for comparison but not calibration-certified;
- conditional world-cluster intervals;
- exploratory crossed-run sensitivity with very limited model-run replication.

Use exactly matched accepted inputs for each comparison. Distinguish a change in
point estimate from a change in interval construction. Do not infer real-study
coverage from the synthetic diagnostic. Do not declare general run-level
significance or change the final scientific estimand without the owner's decision.

Generate candidate assets into the NEW output directory only. The historical
tables and revised figure use different uncertainty scopes; simply compiling them
together does not resolve that discrepancy. Provide a claim-by-claim reconciliation
and identify which manuscript statements would survive each justified analysis.
Do not overwrite the committed historical tables, PDF or local audit report.

## 6. Finish the acceptance report, not a new GPU study

Write `reports/receiving_acceptance/<run_id>/FINAL_REPORT.md` in English, with:

1. Actual code/environment versions and exact reproduction commands.
2. Required-input availability, provenance status and missing-access list.
3. Tests passed/failed/skipped, with reasons and resource use.
4. Separate Stage-D, main-study, fixed-history and public-panel acceptance results;
   exact coverage and remaining exclusions, not a blanket PASS.
5. Metric/table/figure discrepancies, software patches and outcomes of reruns.
6. Statistical sensitivity and which claims are supported, weakened or undecidable.
7. A prioritized issue list: complete, failed, blocked by data/access, or awaiting
   the owner's scientific decision. Never mark a skipped essential gate complete.
8. Paths and hashes for local outputs, privacy classification and proposed future
   private storage destinations. Explicitly state that no new remote delivery occurred.
9. A proposed next-step plan distinguishing work possible from existing artifacts
   from work needing new evidence or authorization. Do NOT execute that future plan.

Return a short sanitized summary to the owner and the report's local path. Do not
paste restricted records into chat. If publication is needed for the preparing
agent to inspect results, request narrow approval for the specific sanitized
report/private artifact bundle; the prior handoff push does not authorize it.

Completion means all feasible authorized offline checks are done and the remaining
barriers are precisely evidenced. Missing indispensable data may leave scientific
acceptance incomplete; do not keep rerunning identical checks or invent results.
No clinical validation, universal model failure, new real-LLM result or final
publication readiness follows merely from a successful receiving check.
