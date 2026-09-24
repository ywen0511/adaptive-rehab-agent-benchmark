# FINAL_REPORT — finish offline evidence delivery (zt_0925 continuation)

Run `finalize_zt0925_20260924T010256Z`, executing `PROMPT_FINALIZE_DELIVERY_ZT0925.md`.
Worktree `arb_finalize_zt0925`, branch `finalize_zt0925_wt`, HEAD
`551d7da7a353f016b05092fbf752c777315b9aa4` on `fix/replay_handoff_zt0925`; required base
`f056431` (`zt_0925`) verified as an ancestor.

**No commit, push, merge, PR, upload or permission change. Zero GPU, zero model calls, zero paid
services.** Local preparation is **not** remote delivery.

## 1. Pinned replay profile

Established exactly as documented, into this checkout only.

| Item | Value |
| --- | --- |
| Interpreter | CPython **3.12.14**, uv-managed, installed to `.bootstrap_local/python` |
| Environment | `.venv-replay312` from the **unchanged** root `uv.lock` |
| Preflight | `outputs/replay312_preflight_01/entry_receipt.json` — `preflight_pass_not_empirical_acceptance` |
| General package support | `>=3.10,<3.13` unchanged; root `.python-version` (3.11) unchanged |
| OS / arch | Linux 6.8.0 x86_64 |
| Threading | one thread per numerical library |

Lock-byte binding is recorded, and is **not** claimed to prove that every installed package equals
a platform-specific lock resolution. A passing preflight is not replay.

## 2. Inputs and provenance

| Check | Result |
| --- | --- |
| Restricted artifacts recorded by `zt_0925` | **25/25 match**, 0 mismatch, 0 missing |
| Original atlas vs the independently frozen 2026-09-14 digest | **5/5 match** |

Receipt: `INPUT_PROVENANCE.restricted.json`. The atlas claim remains **bytes since that receipt**,
not authentication of the generating process. No artifact was missing, so no blocker arises here.

## 3. Strict validators re-run on those inputs

All under the pinned profile, each with a machine-readable receipt and a supervised resource row.

| Route | Verdict | Time | Receipt |
| --- | --- | ---: | --- |
| `preflight` | pass | — | `replay312_preflight_01/entry_receipt.json` |
| `fixed` (nine planned models + summary + ranking recovery) | **tool_pass** | 10.8 s | `replay312_fixed_01/acceptance.json` |
| `closed` (nine-model main closed loop) | **tool_pass** | 206.4 s | `replay312_closed_01/acceptance.json` |
| `aggregate` (`--scope all`) | **tool_pass** | 259 s | `replay312_aggregate_01/aggregate/acceptance.json` |
| `assets` | **tool_pass** | 5.4 s | `replay312_assets_01/candidate_assets/candidate_receipt.json` |

The launcher's five routes do **not** cover every historical route. Stage-D, corrected-selection
and corrected-flip acceptance come from `zt_0925` receipts, which this run verified by hash
(§2) rather than re-derived; coverage of one route is not acceptance of another.

## 4. The original manifest and its two mismatches

Preserved unchanged; exit code 1 reported, not hidden. **24 match, 2 mismatch, 0 missing.** The two
are `PRIVACY_CLASSIFICATION.json` and `RESOURCE_SUMMARY.json`, traced from the bytes to a
write-order defect in the previous run's `finalize.py`: the manifest header reads
`2026-09-23T21:55:42Z` while `RESOURCE_SUMMARY.json` stamps itself `21:56:37Z`, 55 seconds
later. Detail in `MANIFEST_AUDIT.md`. No replacement hash is offered as authentication.

## 5. Assets, boundaries and the new manuscript

Detail in `ASSETS_AND_BOUNDARIES.md`.

- Seven boundaries saved **unrounded** from the generator's lineage. `CraftQwenRandomHi` is
  0.09250710227272727, which correctly renders as 0.093; the historical 0.092 is the wrong
  three-decimal rendering. No estimator was changed and no number was copied from prose.
- Candidate assets are **identical** to the inherited draft's assets, and an independent
  regeneration against the integrated `paper_v2` is **identical** again (5/5 files both ways).
- **New manuscript version**: `outputs/receiving_acceptance/finalize_zt0925_20260924T010256Z/paper_v2/`.
  `paper2/` and the input draft are preserved untouched.
- Build: **39 pages, 0 errors, 0 overfull boxes, 0 undefined references.** The two reported
  overfull boxes (`harness_survey`, `published_rates`) are resolved by **layout only** —
  each tabular wrapped in `\resizebox`, no cell content altered.
- Every page inspected mechanically: no empty page, no unrendered macro or placeholder, no `??`
  reference, consistent page size. Three `Float too large` warnings remain (`rank_stability`,
  `balrog_models`, `balrog_sweep`); all their rows were confirmed present in the PDF text, so
  no content is lost. Receipt: `PDF_PAGE_INSPECTION.json`.
- **The two historical failures stay visible.** `test_generated_assets` still fails against
  `paper2/`; that is a property of the historical paper and was not resolved by editing old
  artifacts or excluding tests. It is reported separately from the new manuscript.

This is an **internal draft**, not submission-ready.

## 6. Manuscript reconciliation

Added to the new version, beyond the previous run's edits:

- **Atlas is fitted on all available data** — every simulated quantity is conditional on that
  fitted model; byte authentication says nothing about how the parameters were obtained.
- **Exact replay is bound to a pinned interpreter** — reproduces under 3.12, not 3.11, because of
  compensated `sum`; a property of the verification procedure, not of the results.
- **Crafter replay limitation** — set-iteration-order dependence means Crafter trajectories are
  reproducible only within the retained records, not by re-execution.
- Uncertainty remains **conditional**, not a general run-population statement; two runs certify no
  coverage. Cost language already refused to infer free GPU access and is unchanged.

## 7. Checks

| Suite | Result |
| --- | --- |
| Synthetic only, no evidence linked | **520 passed, 53 skipped, 0 failed** |
| Real data linked, reviewed manifest | **552 passed, 19 skipped, 2 failed** |

The 2 failures are the historical `paper2/` asset tests above. Refusal, tamper and portability
checks: **6 of 6 behaved correctly** — missing input, malformed input and semantic tamper all
refused; CPython 3.11 refused on authentic data; 3.12 accepted; out-of-working-directory accepted.
One earlier attempt of the wrong-interpreter check was invalid because the interpreter I supplied
was not actually 3.11; that failure and its correction are recorded in `CHECKS.md`.

## 8. Delivery inventory

`DELIVERY_INVENTORY.json`, `MANIFEST.sha256` (written **after** every other report file, so the
zt_0925 self-reference defect cannot recur), `RESOURCE_AND_COST.json`.

| Class | Proposed destination, after separate authorization |
| --- | --- |
| Code, English instructions, sanitized receipts | private GitHub `ywen0511/adaptive-rehab-agent-benchmark` |
| Raw inputs, traces, empirical receipts, restricted new manuscript | private HF `adaptive-rehab-research/adaptive-rehab-runs` |
| Frozen inputs | private HF `adaptive-rehab-research/adaptive-rehab-inputs` |

**Cost:** no paid API, paid compute or hosted CI was used here. That is **not** proof of zero
historical cluster cost; the historical record remains `unknown` because no genuine accounting
evidence resolves it.

## 9. Remaining limitations and blockers

1. **Upload authority** — no transfer is authorized; until pinned remote hashes exist, another
   computer cannot independently accept the complete study.
2. **Live-pipeline nondeterminism** — raw requests and batch composition were never saved; needs a
   new instrumented run under a separate approved plan.
3. **Population-level uncertainty** — two model runs; no method here is certified.
4. **Atlas provenance** — authenticated only as bytes since 2026-09-14.
5. **`requires-python`** — still `>=3.10,<3.13`, so a default install resolves an interpreter on
   which exact replay fails. Tightening it is proposed, not applied.
6. Three oversized floats remain as layout warnings with no content loss.

Completion here means verified offline evidence, a reconciled new manuscript and an honest
inventory. It does **not** mean the research is complete.
