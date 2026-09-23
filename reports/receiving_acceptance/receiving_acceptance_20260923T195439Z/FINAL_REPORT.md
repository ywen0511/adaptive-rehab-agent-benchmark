# FINAL_REPORT — real-evidence acceptance and manuscript reconciliation

Run `receiving_acceptance_20260923T195439Z`, executing `PROMPT_REAL_EVIDENCE_FINISH_20260924.md`.

Worktree `arb_real_evidence_finish`, branch `real_evidence_finish_wt`, HEAD
`cbfa8ab5f99b019da9bbd6e9944e75873457befc` on `fix/offline_acceptance_20260924`; required base
`a58aa55` (`zt_0924`) verified as an ancestor. No commit, push, merge, PR or transfer.
Zero GPU jobs, zero model calls, zero monetary cost.

**Headline: exact replay now passes.** The evidence was recovered, authenticated against an
independent prior anchor, and replayed with exact state identity in a documented isolated
environment — Stage D, the nine-model main closed loop, and the fixed-history panel for all nine
planned models. The previously unexplained drift is identified: it is CPython's `sum()`, not NumPy.

## 1. Verdicts, separately

| Surface | Verdict | Basis |
| --- | --- | --- |
| Atlas | **authenticated (bytes since 2026-09-14) + verified** | 5/5 files match frozen digest `1914837e…`; `verify_atlas` pass incl. selection and request-plan lineage |
| Stage D (two models) | **pass** | 2048 states, 2048 actions, 2048 source labels, 2048 dose mappings **per model**; 0 replay mismatches; metric join 128/128 |
| Nine-model closed loop | **pass** | 9 models × 5 conditions, 5,760 exported metric rows, 275 s |
| Fixed histories (nine models) | **pass** | 768 first attempts per model, 64 fixed records, 82,944 exported metric rows, 1,296 summary groups, 0 unscheduled/uncertain dispatches |
| Aggregate / ranking surfaces | **pass** | `aggregate_acceptance --scope all` |
| Corrected selection / flips | **reproduced byte-identically (6/6)** | same-generator reproduction, not independent acceptance |
| Public panel | **pass** | strict frozen-design manifest, 33 conditions |
| Manuscript consistency | **revised, internal draft** | see §5; not submission-ready |


## 1b. Tests

| Configuration | Result |
| --- | --- |
| Locked deps, CPython 3.12, **without** evidence linked | 505 passed, 53 skipped, 0 failed |
| Locked deps, CPython 3.12, **with real evidence and the reviewed manifest** | **537 passed, 19 skipped, 2 failed** |

Linking the real evidence converted 34 skips into real-data passes. The **2 failures are the
finding, not breakage**: `test_generated_assets` reports that committed `babyai_paired.tex` and
`macros_paired.tex` differ from a fresh generation — the repository's own check independently
confirming the seven stale bounds in §3. `test_untampered_run_passes`, which failed in the previous
run's locked environment, now **passes**.

All 19 remaining skips are genuine unavailability and are disclosed in full: BALROG not importable
(1), restricted supplemental inputs not hydrated (1), restricted input payloads not hydrated (1),
frozen reference code not hydrated (1), night evidence absent from a code-only checkout (1),
historical GM study code path not supplied (1), pilot-offline integration fixtures (3), network
audit installed by `scripts/pilot_offline.py` (1), and the remainder of the same families. **None
is counted as a pass anywhere in this report.**

Outside-working-directory import and replay from `cwd=/tmp` with the documented `PYTHONPATH`:
**pass** for `fixed_history_validator`, `aggregate_acceptance`, `public_panel` and
`rehab_benchmark.environment`.
## 2. Environments, hashes and replay

Two environments were snapshotted with their own interpreters: `producer_environment.json`
(CPython 3.12.14, conda, 218 distributions) and `locked_environment.json` (CPython 3.11.16,
uv-managed, 43). They differ in **190 of 218** distributions, which is why the earlier report's
single-cause attribution was unjustified.

A **separate** reproducibility environment was defined — the repository lock plus a pinned
CPython 3.12 — and the root `uv.lock` is unchanged (`git diff` empty, sha256
`72a98d3b74df0134…`). Definition and pin list: `REPLAY_ENVIRONMENT.md`,
`replay_environment/requirements.replay.txt` (sha256 `f4b13887a650…`).

Under that environment every replay passes with exact `canonical_hash` identity. Failing receipts
from the 3.11 environment are retained beside the passing ones; nothing was rounded, no tolerance
moved, no recorded hash substituted for a reconstructed one.

**Root cause, controlled** (`REPLAY_ROOT_CAUSE.md`): the determinant is the CPython minor version,
not NumPy. Holding the dependency set fixed and varying only the interpreter flips the outcome;
holding the interpreter fixed and varying NumPy across 2.3.5 / 2.4.6 / 2.5.3, two bundled OpenBLAS
builds and two SIMD baselines changes nothing. `math.exp` and `**` are bit-identical across both
interpreters. The mechanism is CPython 3.12's compensated builtin `sum()`, reached at
`src/rehab_benchmark/environment.py:170` where `elapsed_days = float(sum(e.gaps[: visit + 1]))`
feeds every state hash. The exact ULP diagnostic gives **{1: 276}** — every difference exactly one
ULP. `requires-python = ">=3.10,<3.13"` lets the default resolution pick 3.11, so a correct
unmodified checkout fails; pinning 3.12 fixes it.

## 3. Discrepancies, fixes, preserved failures

- **Seven macro values** differ between committed and regenerated assets (`ASSET_RECONCILIATION.md`).
  All are CI bounds of descriptive per-condition means. **Six are committed-wider, one
  (`\CraftQwenRandomHi`, 0.092 → 0.093) is committed-narrower**, so the earlier "uniformly more
  conservative" statement is withdrawn. No point estimate and none of the four headline contrasts
  is affected.
- **Interval widths** (`UNCERTAINTY_WIDTHS.md`) with explicit denominators: the largest spread is
  **+7.2% relative to the historical width** and **+13.4% relative to the smallest width of the
  same contrast** (both crafter/Llama-3.1-8B, crossed-run). The earlier "at most 7% across all
  methods" was wrong because it silently used one denominator.
- **Point estimates** agree across methods to ~1e-17, i.e. floating-point noise. They are **not**
  bit-identical, and the earlier claim of identity at four decimals was a display artefact.
- **Duplicate invocation**: one condition directory holds two BALROG invocations. The canonical one
  was chosen by a **score-blind** rule fixed in `PLAN.md` before any score was read (latest
  timestamp). Both originals are preserved; only the acceptance copy is disambiguated. Their score
  agreement was computed afterwards and is recorded as an observation, never as the reason.
- **Fixes**: none needed in the validators — they passed on authentic artifacts. The only code
  change carried from the previous run is the `test_cross_check.py` argument fix. No check was
  weakened.
- **Preserved failures**: 3.11-environment logs and receipts are kept in `checks/` and
  `resources.jsonl`.

## 4. What survives, what is narrowed, what is undecided

**Survives.** The four floor contrasts reproduce exactly and keep their sign and approximate
magnitude under all three interval constructions. The closed-loop, main-study and fixed-history
panels now have real-evidence acceptance receipts. The corrected selection and flip analyses
reproduce byte-identically against `completion_20260921T035501Z` (6/6 files).

**Narrowed.** No two-run method certifies coverage over a population of runs; the historical
bootstrap remains uncertified and the crossed-run construction is exploratory. BabyAI intervals
condition on a single observed floor realisation. Enum-constrained decoding is a changed system and
a reference condition, not counterfactual ground truth. Conditional-on-valid means select different
subsets across models. The historical rank statistic is tau-a-like, not the corrected tau-b.

**Undecided, for the owner.** The primary estimand; whether to tighten `requires-python` to 3.12;
manuscript availability wording (S2); and whether the critical-loss arithmetic should remain in the
paper as a labelled hypothetical.

**Still pending, needing new evidence.** The cause of live-pipeline nondeterminism (P5) — the raw
requests and batch composition were never saved — and external literature verification (S1).

## 5. Manuscript

New working copy at `outputs/receiving_acceptance/receiving_acceptance_20260923T195439Z/paper_draft/`; `paper2/` untouched.
Revisions applied from `MANUSCRIPT_REVISION.md` and the claim map: the evidence-status paragraph
now reports authenticated, replayed artifacts and the interpreter-bound reproduction; Stage-D and
nine-model panels are stated as separate bodies of evidence; per-model denominators are explicit;
enum is labelled a reference condition; null-policy repeatability is barred from implying run
variance; and limitations gain the simulator-scope and fixed-history-attribution paragraphs.

Build: **40 pages, 0 errors, 0 undefined references, 2 overfull boxes**, sha256
`0073480bff8148ff…`. `manuscript_inventory` reports `structural_status: pass`,
`empirical_acceptance: not_performed`, `pdf_layout: not_inspected` — structural indexing only.
**This is an internal draft, not submission-ready.**

Claim-by-claim resolution: `CLAIM_TO_EVIDENCE.md`.

## 6. Local versus remote, and destinations

Everything is local. **No commit, push, merge, PR, HF transfer or public release occurred.**
`main`, `zt_0923`, `zt_0924` and `fix/offline_acceptance_20260924` are untouched; work sits on the
local branch `real_evidence_finish_wt` in a separate worktree.

| Class | Location | Proposed destination, after separate authorization |
| --- | --- | --- |
| Sanitized reports | `reports/receiving_acceptance/receiving_acceptance_20260923T195439Z/` | private GitHub `ywen0511/adaptive-rehab-agent-benchmark` |
| Restricted raw evidence, traces, draft | `outputs/receiving_acceptance/receiving_acceptance_20260923T195439Z/` (gitignored) | private HF `adaptive-rehab-research/adaptive-rehab-runs` |
| Frozen inputs | the original atlas and run directories | private HF `adaptive-rehab-research/adaptive-rehab-inputs` |

`aggregate_all/baseline_trace.restricted.jsonl` and the 2.1 GB evidence copy are **restricted** and
must not reach GitHub or chat. Hashes: `MANIFEST.sha256`; classification:
`PRIVACY_CLASSIFICATION.json`.

## 7. Next steps — proposed, NOT executed

1. **From existing artifacts:** decide the `requires-python` pin; record the producing interpreter
   in run provenance, where it is still absent; refresh the seven stale committed bounds from the
   regenerated full-precision values; resolve the S2 availability wording.
2. **Needs new evidence and separate authorization:** an instrumented run to attribute live-pipeline
   nondeterminism; independent run replication for any calibrated coverage claim; external source
   verification for S1.
3. **Needs authorization before any transfer:** publication of this bundle.

No clinical validity, causal dose effect, universal model failure, new real-LLM result or
publication readiness follows from this acceptance.
