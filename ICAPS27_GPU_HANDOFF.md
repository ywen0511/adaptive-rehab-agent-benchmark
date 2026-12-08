# Run the ICAPS 2027 budgeted replanning study

Start here on the machine with eight already-allocated GPUs. Work from branch `results/icaps27-budgeted-replanning` in `ywen0511/adaptive-rehab-agent-benchmark`. Finish the rehabilitation-domain experiments, validate the evidence, update the paper, and deliver all study results and checkpoints to this GitHub repository. Use local inference and existing compute. Exclude paid APIs, new cloud allocations and hosted CI. The Git base for the experiment is `6738cbd865385d26ed6039547c82bd013566fb95`. Record your actual starting and producing commits.

## Read these first

| File or directory | What it supplies |
|---|---|
| `paper/main.tex`, `paper/supplement.tex` and their PDFs | Current manuscript and full experimental specification. Search both for captions, “projected”, “scenario”, and “illustrative”. P means an assumed value. M denotes previously measured evidence. |
| `reports/icaps27_cpu_pilot/{development_opportunity.csv,pilot_receipt.json}`, `icaps27/cpu_pilot.py`, `icaps27/test_pilot.py` | New measured CPU development pilot, validated finite-intervention evaluator and executable independent tiny-case test. |
| `reports/followup24/followup24_v1_20260915T015604Z/` | Historical Stage C fixed histories and Stage D closed loop. Read the integrity files, paired contrasts, closed-loop CSVs and resource report. Stage D used 32 patients; Stage C used 64 states from 16 other patients. Some CPU rows recur in per-model copies. |
| `gm_fullstudy_zt_0913/study_code/fullstudy/atlas_build.py`, `src/rehab_benchmark/{environment,planning}.py`, `followup24/{permissions,audit_evidence}.py` | Atlas construction, deterministic split identities, simulator, ordinary priors, trusted scoring and truth-access checks. |
| `followup24/{backend,stage_c,stage_d,interface,journal,live_release}.py` | Existing local GPU transport, prompts, trajectory replay, parsing, durable request journal and pinned models. Stage D's uniform fallback differs from the new design. Its legacy runner and release are for the historical experiment. |
| `reference/adaptive_visit_ssm/BUNDLE_MANIFEST.json`, `reports/evidence_closure/closure_20260923T014046Z/ATLAS_VERIFY.json` | Trusted input manifest, bundle layout, restricted atlas hashes and original cluster locations. Code, receipts and aggregate CSVs live on GitHub. The cluster data paths in historical receipts describe the producing machine. |

## What is known before this run

Question: with at most a few extra calls during 16 visits, can observable state identify useful times to reconsider the current dose, and who should review it? Rewards and all gains below use **0.001 repetitions per second**. Positive gain means the policy improved on the paired base. An oracle sees patient parameters and the future schedule; an ordinary reviewer only sees information available before acting. Keep the scope model-conditional.

The measured historical full-horizon planner had mean regret 0.055. The main paper's projected H=3 two-call values (free ceiling 0.350, deeper-reviewer ceiling 0.310 and state-based gain 0.270) are placeholders. **The new development pilot does not support these magnitudes.** It rebuilt 9,703 calibrated simulator episodes, selected one validation episode per patient for 32 patients in hash order, excluded all 32 patients from the planner prior, and enumerated all 120 pairs of review visits per case and base depth. It used the historical simulator grid built from temporal-training doses across patients. No model was queried.

| Base lookahead | Base regret | Best two arbitrary changes | Best two deeper-planner changes | Two random deeper reviews, exact mean |
|---:|---:|---:|---:|---:|
| 1 | 0.26556 | 0.15731 | 0.08424 | 0.00943 |
| 3 | 0.06803 | 0.06803 | ~0 | ~0 |
| 5 | 0.06803 | 0.06803 | ~0 | ~0 |

At depth three, none of the 32 patients showed deeper-reviewer opportunity above a numerical tolerance of 1e-12 reps/s. At depth one, seven did. The unrestricted oracle and the ordinary eight-visit planner answer different questions. A zero reviewer ceiling constrains every timing rule using that reviewer. It does **not** constrain an LLM to choose the same doses. Preserve the H=3 primary comparison, report H=1 and H=5 as planned, and retain zero or negative results. Do not tune a test split, base horizon or reviewer to recreate a projected figure. The pilot is exploratory and is excluded from the new test set. The learned trigger, new GPU panels, paired holdout and runtime figures are still outstanding.

## Restore and run the local checks

From the repository root on Linux:

```bash
git switch results/icaps27-budgeted-replanning
git rev-parse HEAD
uv sync --locked
export REHAB_REPO="$PWD"
export PYTHONPATH=".:src:gm_fullstudy_zt_0913/study_code"
# Use existing read-only reference payloads mounted at the three repository reference paths.
uv run python scripts/verify_bundle.py
uv run python -m pytest -q icaps27/test_pilot.py
uv run python -m icaps27.cpu_pilot --out outputs/runs/icaps27-dev-replay/summary --restricted outputs/runs/icaps27-dev-replay/private
```

Use the cluster’s existing authorized data mount and shared model snapshots. Check that the three reference bundles and both model snapshots are readable before allocating GPUs. Record missing paths if a mount is unavailable. The main bundle has 624 files and 961,668,502 bytes. Compare the replay's ordered case digest with the committed receipt, numeric means with the CSV (tolerance 1e-8 in scaled units) and use its private patient keys for exclusion. The simulator data and clinical source records remain on their authorized private storage. Record exact Python, NumPy, pandas/pyarrow, torch, vLLM, driver, model and tokenizer revisions. Use a separate GPU environment compatible with the node's drivers. Preserve its lock or explicit package versions. Inspect the historical model manifests and the current GPU backend sampling settings before freezing the new run.

## Build the new run in this order

The pilot and local checksum command below are executable today. The merged eight-GPU study driver **still needs implementation**. Implement it on this branch as a separate entry point using the modules above. Commit the tested driver, configs, output schema and exact invocation. Do not invoke the September full-study supervisor with unchanged settings. It schedules different experiments. Preserve historical evidence and policies.

1. **Freeze the population and ordinary interface.** Use the existing patient, task and time identities. Recover the historical Stage C/D patient lists from the restricted plans on the producing machine or a verified private archive. Hash-check the source atlas. Reserve a result-blind, patient-disjoint test panel targeting 32 distinct patients and save the sampled IDs and exclusion ledger before opening scores. Exclude both historical panels and the 32 pilot patients from the new test. Choose cases by a documented fixed ordering, one episode per patient; record counts eligible and excluded. Match every policy on initial episode, budget, seed and tape. Keep prior fitting, timing development and test patients disjoint across tasks. Refit the ordinary dose grid, gap law and prior using training patients only as specified in the paper. Record the mapping from the historical simulator grid to the new grid, including legal dose units and rounding of the budget. Preserve a distinct fixed historical comparison. If available cases cannot support the promised split, document actual overlap and reduce or relabel the panel before scoring. Never claim a fresh panel using the pilot or a previously inspected patient. Retain protected split manifests and all seeds.
2. **Run the CPU experiment first.** Use the pilot's bounded planner and exact finite-intervention DP. Match ordinary full-depth DP, brute-force a tiny case, check monotonicity and ceilings, and replay an optimal witness for each case. Save per-case base regret and free and reviewer-specific ceilings at H=1,3,5 and K=1,2,4, plus K=0 and 16 endpoint tests. Score terminal uniform allocations over *all* remaining visits. Export the top-two legal action gap, not only the argmax. For opportunity concentration, compute quantiles including zero cases, time of oracle changes, budget after the early visits and forced-action rates. Keep all cases. Run the holdout after settings are frozen.
3. **Fit the timing rules on development patients.** Implement the five-fold grouped fit, feature weights, ridge penalty and threshold grid, tie rules and forced-call convention in the supplement. Fit the fixed calendar by evaluating all 16, 120 or 1,820 schedules for the respective K. Precompute per-case schedule returns; use only in-fold patients for selection. Fit the intake calendar on nearest development patients. Compare the state rule, fixed, intake and uniform-random calendars with the same eight-visit reviewer. Cache recurrent planner tables. At H=3/K=2 include visit-only, omit-margin, mask-last-gap and optional-unused-calls controls. Log actual calls and quota-forced calls. Random scheduling can be integrated exactly for classical review. For GPU deployment freeze the random calendar draws in advance and share them across reviewers. Record the number of draws, average draws within patient, and report uncertainty.
4. **Freeze GPU requests before querying.** Pin Qwen/Qwen3-8B at `b968826d9c46dd6066d109eabc6255188de91218` and meta-llama/Llama-3.1-8B-Instruct at `0e9e39f249a16976918f6564b8830bc894c89659`. Use existing authorized model snapshots and licenses. Version the exact JSON/English templates, action schema, decoding parameters, chat template and token caps. Keep facts identical across views. Record raw first answer, parser status, recommendation, repairs if any, final action and source. In the new main experiment, invalid output executes the *base proposal*. Confirmations and failures consume a call. Ordinary prompts must omit hidden parameters, future visits, oracle scores, case identity and split labels. Guard non-finite outputs and validate the legal grid at every step.
5. **Common-state reviewer panel.** Freeze histories selected on the H=3 base path using the learned trigger. Using the same states, evaluate deeper planning and both LLMs. Cross JSON/English with proposal shown/omitted. Compute signed Q* difference, better/tied/worse, gross recovery and gross damage over all eligible opportunities and per departure, with counts. Cross-tabulate improvements by both reviewers, only one or neither. For the controlled advice panel, pair optimal, visibly poor and hindsight-poor proposals within eligible histories. Certify visible dominance using only information available at the time under a declared uncertainty set. Balance dose magnitude, action position and severity; record exclusions and denominators. Use the same unaided answer for identical history, model, view and decoding seed. Report counts, full corrections and damage on optimal advice. Keep hypothetical oracle corrections separate from actual model choices.
6. **Paired closed-loop deployment.** Primary H=3/K=2: evaluate base only, random/fixed/intake/state with the deeper planner, and random/fixed/state with each LLM in the primary structured view. Add always-review for all three and full standalone planning. Use English closed-loop as a separately labeled interface sensitivity where run; distinguish it from the common-state panel. Every policy acts on its own evolving history after the first changed dose. Include confirmations, invalid outputs and losses. Record latency for the complete policy including trigger, cache creation, tokenization, synchronization, fallback and scoring boundaries; exclude offline privileged scoring from deployment time. State precisely whether reusable tables are warmed or rebuilt. Measure single-episode median and upper tail, cold start, and separate batched throughput, with repeated trials and hardware/memory details. If compute is tight, schedule primary paired runs first and mark incomplete auxiliary cells as pending.
7. **Analysis and manuscript.** Average tapes/tasks within patient before estimating paired policy differences. Use one patient bootstrap index set across matched arms (e.g., 10,000 draws with fixed reported seed); report absolute means, paired intervals and sample sizes. Use a ratio of panel means for recovered opportunity; mark undefined near zero and give the tolerance. Choose the trace by the predeclared rule in the supplement. Plot doses and calls, remaining budget and cumulative return, including delayed effects. Check every curve endpoint against its ledger. Replace each P value in abstract, figures, both TeX files and conclusions with the measured estimate or explicit unavailable status. Replace the plotting scripts' literal scenario arrays with measured tables. Keep constructed examples labeled. Recompile both PDFs and verify that the main paper has at most eight pages of main content. Match every claim to a file, field, unit, population and producing command. A small or null reviewer ceiling is a scientific result. It should change the interpretation.

## Use the eight GPUs and resume cleanly

Use four single-GPU replicas per model if both fit independently on the available hardware. Assign GPUs 0–3 to Qwen and 4–7 to Llama; adapt the number of replicas for actual memory. Partition **whole episodes** within each model by a stable hash of the episode ID. Keep each trajectory sequential and batch independent episodes at the same visit. Fixed-history panels can batch by comparable prompt length. Give each worker a distinct output directory, journal, CUDA device and request namespace. Keep the CPU planner and oracle off the GPU. Time latency separately on an idle device. Keep configuration, model, decoding seed and request ID fixed across retries. Never treat a repeated response as another observation.

Smoke-test one episode per model through all 16 visits, replay a deliberately interrupted worker, and compare the resumed ledger to an uninterrupted run. Before the full run, time one complete shard; multiply per-arm work by remaining unique opportunities and divide by measured throughput, accounting for sequential visits and batching. Record ETA and headroom on disk. The prior 1–2 day GPU window is a scheduling allowance, not a throughput measurement. Stage D's earlier single-GPU jobs took 249 s for Qwen and 186 s for Llama under its own batching and prompt mix.

Use durable per-request transactions. Save raw reply before scoring, journal status, executed action and RNG state. Write atomic checkpoints after committed batches. For a closed-loop restart reconstruct the environment from the initial tape and accepted prefix; verify the first resumed observation. For preemption, flush and requeue only missing IDs. During seal, reject duplicate/conflicting keys, missing arms, incomplete trajectories, mixed model revisions and missing outcomes. Keep unsuccessful attempts and their reasons separate from committed requests.

## Low-disk execution and GitHub delivery

Use the existing shared input data and model snapshots in place. Eight workers can read the same two model snapshots. This study runs inference, so save the upstream model identifiers, exact revisions and tokenizer configuration once. There are no newly trained LLM weights to export. The learned timing rule is small: save its coefficients, feature scaling, threshold and selected calendars.

Give each worker its own small active shard on scratch. Write raw replies once, using compression for text logs. Journal request IDs, RNG state and committed steps so the worker can resume. Reduce each finished shard immediately into paired returns, action-source counts, timings, the signed action-value differences used in the paper and the frozen display trace. Preserve pairing across policies and visits using run-scoped case identifiers. Keep the source identity mapping in the input environment. Validate those outputs before moving to the next shard. Keep one consistent resume snapshot per active shard; record whether previous shards can be replayed using their recorded versions and seeds. Measure bytes produced in the smoke test, multiply by the number of simultaneous shards, and cap concurrency if scratch space is insufficient. Never silently omit completed requests to save disk space.

Deliver the complete experiment to `ywen0511/adaptive-rehab-agent-benchmark`. Use the branch for files readers need to inspect and a Release for the full run artifacts.

| Destination | Deliverables |
|---|---|
| Branch, under `reports/runs/<run-id>/` | Final report, all main and supplementary result tables, paired estimates and intervals, numerators, denominators and units, numerical data behind each figure, timing and failure summaries, resolved configs, software and model revisions, test output, run commands, hashes and checkpoint restore instructions. Include the code, manuscript, figures and both PDFs. |
| GitHub Release tagged with the same run ID | Compressed per-episode and per-step result ledgers across all conditions, simulated trajectories, model replies and parsed/executed actions, fallback sources, oracle diagnostics, bootstrap and latency outputs, prompts/templates, sanitized job and resume logs, split/fold assignments under run-scoped IDs, and all study-produced checkpoints. Include fitted trigger coefficients, scaling, thresholds, calendars, any learned weights/adapters, RNG state and durable progress journals needed to resume. |

Use run-scoped identifiers throughout the exports. Check both the contents of archives and free-text logs for credentials, original patient identifiers and source clinical records. Keep upstream data and base weights reproducible through their versions, hashes and restore instructions. For any field subject to source-data restrictions, include the permitted derived evidence and record the exact omission in the inventory. Restore-test checkpoints before sealing. Reconcile the file inventory against every experimental condition, including unsuccessful arms. Store large outputs in compressed shards with per-file hashes and a restore order. This lets the verifier stream the assets without creating another local copy.

From the repository root, stage the branch deliverables in a clean `reports/runs/$RUN_ID/` directory. Use a unique ID. Add a relative link to the final report in this handoff and the expected Release URL in that report. Store checksums next to the results:

```bash
set -eu
REPORT="reports/runs/$RUN_ID"
# RELEASE_ASSETS holds the Release files in a single directory. Use simple portable filenames.
# List every intended asset explicitly in RELEASE_FILES, one basename per line.
# Create the checksum file outside the asset directory, then include it in the Git report.
REPORT_ABS=$(cd "$REPORT" && pwd)
(cd "$RELEASE_ASSETS" && while IFS= read -r f; do sha256sum -- "$f" || exit 1; done < "$REPORT_ABS/RELEASE_FILES") > "$REPORT/RELEASE_SHA256SUMS"
python -m icaps27.deliver "$REPORT" --write
python -m icaps27.deliver "$REPORT" --verify
git add -- "$REPORT" ICAPS27_GPU_HANDOFF.md
# Stage the producing code, paper and figures by explicit reviewed path too.
git diff --cached --stat
git commit -m "Deliver verified ICAPS replanning results for $RUN_ID"
git push origin HEAD:refs/heads/results/icaps27-budgeted-replanning
test "$(git rev-parse HEAD)" = "$(git ls-remote --heads origin refs/heads/results/icaps27-budgeted-replanning | cut -f1)"
```

After the push, run the Release step in the same dependent final job. Provide the runner with GitHub write access to this repository. Set `RUN_ID` and `RELEASE_ASSETS` in its environment:

```bash
export RUN_ID RELEASE_ASSETS
git fetch origin "refs/heads/results/icaps27-budgeted-replanning:refs/remotes/origin/results/icaps27-budgeted-replanning"
bash icaps27/publish_release.sh
```

The helper attaches the files listed in the committed checksum manifest to a draft, streams each asset back to verify its SHA-256 and publishes the Release. Retries reuse matching assets. The report should link to `https://github.com/ywen0511/adaptive-rehab-agent-benchmark/releases/tag/<run-id>` and list the producing commit and restore command. Verify the branch manifest again from a clean checkout. The held-out GPU study and its first results Release are complete: see the [final report for icaps27-20261208-gc216](reports/runs/icaps27-20261208-gc216/FINAL_REPORT.md) and the Release https://github.com/ywen0511/adaptive-rehab-agent-benchmark/releases/tag/icaps27-20261208-gc216.
