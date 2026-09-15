# Test report (Stage C/D continuation)

`followup24/tests/` suite results, all without skips:

| Run | Interpreter | Result |
| --- | --- | --- |
| `0004_tests_all` | CPython 3.11.16 `.venv` | 36 passed (before amendment 01) |
| `0006_tests_all_py312_gpuenv` | CPython 3.12.14 `envs/rehab_gpu` (GPU worker interpreter) | 36 passed (before amendment 01) |
| `0010_tests_amend01_v1` | CPython 3.11.16 | **39 passed** |
| `0012_tests_amend01_py312` | CPython 3.12.14 | **39 passed** |

The earlier run `0000_tests_cd_v1` failed on an owner API name (`language_track_a`); it was fixed and rerun.
Ledger: `outputs/runs/followup24_cd_offline_dev/CPU_LEDGER.jsonl`.

New tests in `test_stage_cd.py` (13; the other 23 are the Stage A/B tests):

- **Journal:**
  - reserve-before-dispatch;
  - saved replies reused without a backend call;
  - resume request mismatch refused;
  - attempt and token limits;
  - crash after the dispatched marker leaves the call uncertain, blocking all later dispatches;
  - changed identity refused;
  - over-reservation usage stops future calls.
- **Interface:**
  - both views carry identical feasible lists and system prompts;
  - the constrained enum equals the feasible list;
  - the audit rejects a runner-only episode key and a hidden parameter value;
  - the direct agent cannot receive tool output;
  - no `candidate_keys` in any request.
- **Error categories:** empty, invalid JSON, missing field, units instead of normalized dose, other off-grid value,
  code-fence-wrapped valid action, service error.
- **Launch guard:**
  - releases complete evidence;
  - denies an unknown stage, a non-allowlisted model, Stage D without a Stage C receipt, an exhausted attempt budget
    and an excessive walltime;
  - denies an unauthorized host, multiple GPUs, a shared GPU, no LSF allocation, excluded gc213 GPU 1 and a runtime
    mismatch;
  - denies a self-attested confirmation, missing continuation authority, a changed request plan, a changed manifest,
    a changed receipt and a changed plan file.
- **Stage C, end to end with a fake backend:**
  - dev gate;
  - 512 first attempts, repairs only after invalid first attempts, repeats;
  - resume makes zero new calls;
  - replay passes;
  - a tampered saved reply is detected.
- **Stage C crash:** a crash in the middle of a batch leaves the call uncertain; resume stops.
- **Stage D, end to end with a fake backend:**
  - refused before the Stage C receipt exists;
  - crash after the durable reply commit, before actions were applied: resume applied the saved replies with no new
    calls (exactly 2,048 backend calls in total);
  - baselines, scoring and replay pass;
  - a tampered step outcome makes scoring fail.

Added with amendment 01 (3 tests):

- `test_amendment_is_additive_ledger_pinned_and_license_gated`:
  - Llama is refused before the amendment exists;
  - an unrecorded amendment file is refused;
  - after recording, Llama is released;
  - Llama `stage_cx` is refused without its own dev gate, and Llama Stage D without its own Stage C receipt;
  - a license record showing mismatched hashes is refused;
  - a modified amendment is refused;
  - restoring the recorded bytes releases again.
- `test_no_list_arm_scores_repair_versus_fallback_on_common_failures`:
  - no request contains the feasible list;
  - the arm is refused before the model's dev gate exists;
  - repairs occur only after invalid first replies;
  - repair − fallback rows have n > 0;
  - list-effect contrasts are present;
  - resume makes zero new calls;
  - replay passes.
- `test_second_model_stage_c_d_and_per_model_receipts`: a second model's Stage C and Stage D, gated by per-model
  receipts; Stage D is refused for a model without its own passed Stage C receipt.
