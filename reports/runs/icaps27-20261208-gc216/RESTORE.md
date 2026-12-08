# Restoring and re-using the checkpoints

The study trains no model weights. Its checkpoints are the frozen timing settings, the RNG/draw state and the
durable request journals.

1. **Inputs.** Check out this commit and run `uv sync --locked`. Fetch the pinned private inputs
   (`scripts/fetch_inputs.py`, `configs/remotes.json`, revision `ba9e1b0b`) and run `scripts/verify_bundle.py`.
2. **Population.** `python -m icaps27.cpu_study freeze --run <new run dir>` rebuilds roles, grids, priors and cases
   deterministically. Compare `split_manifest.json` digests (`test_key_digest`, `prior_digest`) with `results/split_manifest.json`.
3. **Trigger and calendar checkpoint.** Copy Release asset `icaps27-20261208-gc216-trigger-checkpoint.json` to
   `<run>/summary/frozen_settings.json` and write its SHA-256 to `frozen_settings.sha256.json`.
   `icaps27.cpu_study.Frozen` loads the coefficients, feature means and scales, and threshold for each
   (depth, quota) and ablation. Then run `cpu_study test` and `cpu_study plan`.
   Restore test performed before sealing (`results/restore_test.json`): the checkpoint reproduced all 288 frozen
   state-rule decision sequences. Re-scoring every exported closed-loop trajectory (768 episodes) reproduced
   the episode ledger to 1e-9.
4. **RNG state.** The `rng-state.json.gz` asset holds:
   - the random-calendar draws per patient
   - the fixed calendar
   - the bootstrap seed and draw count
   - the decoding seed
   - the role-hash namespace
   Environment seeds are recomputed from the restricted keys by the rule given there.
5. **Resuming a GPU worker.** Re-run the same `icaps27.gpu_worker run` command with the same run directory, model,
   shard and shard count. The journal refuses a changed identity, plan or limit. Saved replies are reused without a
   backend call. Trajectories are replayed from the initial tape, and every record hash and outcome is checked before
   the first new request. An uncertain dispatch (reserved, no reply) stops the worker for manual review; it is never
   silently retried. The smoke test showed that an interrupted-and-resumed ledger is identical to an uninterrupted one.
   The public `reviewer-journals.jsonl.gz` keeps every reply, request SHA-256 and legal-dose list. The full SQLite
   journals embed filled prompts and stay on the producing filer
   (`outputs/runs/icaps27-20261208-gc216/gpu/<model>/shard*/journal.sqlite`).
6. **Models.** Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218 and
   meta-llama/Llama-3.1-8B-Instruct@0e9e39f249a16976918f6564b8830bc894c89659. The per-file SHA-256 manifests are in
   `configs-and-templates.json.gz`, and `VLLMBackend` refuses any snapshot that differs.
