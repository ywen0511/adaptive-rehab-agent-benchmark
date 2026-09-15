# followup24 reports index (branch `zt_0915`)

This folder holds the reports produced by executing the owner plan `NEXT_STEP_PLAN.md` (`followup24_v1`) and its
operator-authorized Stage C/D continuation. The code is in `../../followup24/`.

| Run | Content | Start here |
| --- | --- | --- |
| `followup24_v1_20260914T041103Z` | Stage A evidence audit; Stage B permission fixes, tests and CPU feedback diagnostic | `FINAL_REPORT.md` |
| `followup24_v1_20260915T015604Z` | Stage C/D on Qwen3-8B and Llama-3.1-8B-Instruct; exploratory repair-versus-fallback arm (amendment 01) | `FINAL_REPORT.md` |

Restricted evidence stays on the GM filer under `outputs/runs/<run_id>/` (gitignored) and is not in this branch:

- per-episode plans and priors;
- raw requests and replies (SQLite journals);
- trajectories and scored records;
- model manifests;
- job snapshots.

Nothing was uploaded to Hugging Face. The reports contain aggregates only and were scanned for episode/patient
keys and credential patterns before commit.

## Ledger copies

The repository's delivery allowlist permits only `.py .md .json .yaml .yml .txt .csv .log` under `reports/`. Each
append-only JSONL ledger is therefore committed as a byte-identical `<name>.jsonl.log` copy; the originals stay on
the filer.

| Ledger (filer original) | SHA-256 (identical copy) |
| --- | --- |
| `followup24_v1_20260914T041103Z/CPU_LEDGER.jsonl` | `d011b248df62a673bd0c609ac8a83b2b0c4cf6b9dc8efef20cdddb72c08aad07` |
| `followup24_v1_20260914T041103Z/LEDGER.jsonl` | `243c3724df237264d962c6ca8a584e2ef1b130b984e05f301e76f4492b965229` |
| `followup24_v1_20260915T015604Z/CPU_LEDGER.jsonl` | `2edb37a2de910f06a428fb682ce83b8a48abe07fcd3830898cbe90180b7ef4b7` |
| `followup24_v1_20260915T015604Z/GPU_LEDGER.jsonl` | `fc1162c41af316793927336b7dd1d12ee1e5ee378d1d9898b9fea348bdb4270d` |
| `followup24_v1_20260915T015604Z/LEDGER.jsonl` | `55d63cf8b1fddbf6199c0656b990e744377e76aed5cbe438f1d7644dbb658e9a` |
