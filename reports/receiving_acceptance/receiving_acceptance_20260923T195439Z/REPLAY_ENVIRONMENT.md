# REPLAY_ENVIRONMENT — a separate definition that reproduces the recorded evidence

Run `receiving_acceptance_20260923T195439Z`. The repository's root `uv.lock` is **preserved unchanged**
(`sha256 72a98d3b74df01349da1650b6a90a6c60d67d13c6ab722d539a751c067581409`, `git diff` empty).
This is an additional, separate definition, not a replacement lock.

## Definition

| Component | Value |
| --- | --- |
| Interpreter | **CPython 3.12.14**, uv-managed (`cpython-3.12.14-linux-x86_64-gnu`), Clang 22.1.3 |
| Dependencies | the repository's existing lock, `--all-groups --extra audit --extra hub` |
| Exported pin list | `replay_environment/requirements.replay.txt`, sha256 `f4b13887a65049e067c95f02ac2e9be2222c59c76fe430f9608164056acd7f18` (155 lines) |
| Threading | `OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1` |
| Supervisor | `evidence_audit.local_check`, 600 s and 2 GiB per check |

```bash
uv run --offline --locked --python-preference only-managed --python 3.12 \
    --all-groups --extra audit --extra hub python -m evidence_audit.<tool> ...
```

The single difference from the repository default is the **interpreter minor version**. The default
resolves 3.11 because `pyproject.toml` declares `requires-python = ">=3.10,<3.13"`; on 3.11 the
recorded state hashes cannot reproduce, for the reason established in `REPLAY_ROOT_CAUSE.md`.

## Replay results under this definition

Exact `canonical_hash` identity retained throughout. No tolerance was relaxed, no state rounded, and
no recorded hash was substituted for a reconstructed one.

| Check | Receipt | Result |
| --- | --- | --- |
| Atlas verification incl. independent anchor and selection lineage | `atlas_312.json` | **pass** |
| Stage-D closed loop, both models, default full scope | `stage_d_312.json` | **pass** — 2048/2048 states **per model**, 0 replay mismatches, metric join 128/128 |
| Nine-model main closed loop | `main_closed_312.json` | **pass** |
| Fixed histories, all nine planned models | `fixed_history_acceptance.json` | **pass** — 768 first attempts per model, 64 fixed records, 82,944 exported metric rows, 1,296 summary groups, 0 unscheduled or uncertain dispatches |

Failing receipts from the 3.11 environment are retained alongside, not discarded:
`checks/*.log` and `resources.jsonl` carry both outcomes.

## What this does and does not establish

**Does:** the recorded closed-loop and fixed-history evidence replays **exactly** in a documented,
isolated, reconstructable environment, on a different interpreter build from the producer's
(uv-managed Clang 3.12.14 vs conda GCC 3.12.14). Exact replay is therefore portable across builds,
not tied to one machine's private installation.

**Does not:** establish that live model calls regenerate the same responses; authenticate the atlas
beyond bytes since the 2026-09-14 receipt; or certify any statistical coverage claim. It also does
not prove the producer's original container, which was never recorded — this is a reconstruction
that demonstrably reproduces, not the recovered original.
