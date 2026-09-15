# CHANGELOG: Stage C/D continuation (append-only; times UTC)

- 2026-09-15T01:40Z: The operator authorized Stages C/D on up to 4 GPUs. An automated safety check blocked the first
  attempt to record that authority. No work around it was attempted; offline work continued.
- 01:45–01:55Z: Implemented the interface, batch journal, backends, launch guard (`live_release.py`), Stage C and
  Stage D runners, and fake-backend tests. The first test run failed on a representation-name error, which was fixed.
  36/36 tests passed under CPython 3.11 and 3.12.
- 01:50Z: **Scope decision before any call.** Llama-3.1-8B was omitted: the local snapshot lacks license files, and
  the plan forbids downloading. One-model scope.
- 01:56:25Z: Froze selection, priors, records, request plans, the model manifest (SHA-256 matches the earlier GM
  manifest), runtime pins and `release.json`. The Stage D plan was frozen at the same time, before any Stage C
  response.
- 01:58:52Z: After the operator replied "go", the authority was recorded in `LEDGER.jsonl` with both operator
  messages verbatim.
- 01:59–02:02Z: Stage C GPU job 7199034 on gc214 GPU 1. Launch guard passed; dev formatting gate passed 8/8; 528
  attempts; exit code 0.
- 02:02:38Z: Stage C scoring. Integrity passed (512/512 first attempts, no uncertain calls, replay passed).
- 02:03–02:07Z: Stage D GPU job 7199057 on gc214 GPU 1. Launch guard required and found the passed Stage C receipt;
  2,048 attempts; exit code 0.
- 02:03:56Z: Stage D CPU baselines. 02:07:30Z: Stage D scoring; integrity passed.
- Resource deviation found in the GPU monitor: Stage D peak device memory was 65,693 MiB = 80.2% of 81,920 MiB. The vLLM cap was 0.80; CUDA context overhead pushed it 157 MiB above the plan's 80% VRAM bound.
- Noted during analysis, not changed: the feasible lists shown to the model contain binary floating-point
  artifacts (e.g. 0.15000000000000002). This follows v1's feasible-list repair text. Constrained outputs render
  enum values with 17 significant digits (e.g. 0.40000000000000002). All parse as valid grid doses.
- 2026-09-15T03:58Z: The operator asked to finish the second model and repair-versus-fallback, and pasted several
  credentials in chat. **None of the pasted credentials was used or stored. The operator was advised to rotate them.**
  Azure-hosted models were not used (paid, external, restricted data).
- 04:02Z: Llama-3.1-8B-Instruct license, access and hashes verified with the host's existing Hugging Face login
  (`model_license.py`). The account has gated access; license `llama3.1`; LICENSE and USE_POLICY texts saved; all 12
  local files match the hub SHA-256 or blob ids at revision 0e9e39f2; no weights downloaded.
- 04:03–04:09Z: Code extended and tested (39/39 tests under CPython 3.11 and 3.12):
  - ledger-pinned additive release amendments;
  - the Llama allowlist entry, gated on a recorded license verification;
  - per-model integrity receipts;
  - the `stage_cx` no-list arm with repair-versus-fallback scoring.
  Qwen C/D evidence and its scoring outputs are unchanged; the job snapshots keep the exact code used for them.
- 04:09:21Z: **Exploratory amendment 01 frozen after the Qwen C/D responses and scores were seen.** It adds Llama
  and `stage_cx` (768 planned IDs per model). Its SHA-256 `e8c64a56…` was recorded in `LEDGER.jsonl` at 04:09:29Z.
- 04:10–04:12Z: Jobs 7200135 (Llama Stage C) and 7200137 (Qwen `stage_cx`) ran concurrently on gc214 GPUs 1/0;
  exit code 0. Scored at 04:13Z; both integrity gates passed.
- 04:14–04:17Z: Jobs 7200186 (Llama Stage D) and 7200189 (Llama `stage_cx`) ran concurrently on gc214 GPUs 1/0;
  exit code 0. Scored at 04:18Z; both integrity gates passed.
- 04:19Z: Combined report tables written. Qwen's first-report receipt copies were renamed `*_first_report_copy.json`
  and per-model receipt copies added.
- Deviation: GPU memory peaks were 80.2–80.4% on all jobs except Qwen Stage C (78.2%), from CUDA context overhead above
  vLLM's 0.80 cap.
