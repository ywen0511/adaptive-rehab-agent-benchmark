# FINAL_REPORT — receiving offline acceptance

Run `receiving_acceptance_20260923T104330Z`, executed against `PROMPT_OFFLINE_ACCEPTANCE_20260923.md`.

**Overall: accepted with two material findings and one owner decision outstanding.** Not a blanket
PASS. Stage-D, main-study, fixed-history and public-panel results are reported separately below.

## 1. Code, environment and exact reproduction

| Item | Value |
| --- | --- |
| Worktree | `arb_receiving_acceptance`, local branch `receiving_acceptance_wt` |
| HEAD | `5bdfa03102cdd2c09770019b93caf30d7707868a` (`fix/local_closure_20260923`) |
| Required ancestor | `cd49b60892e700bf3a5b79226dbac4fc36bc6d46` — **verified present** |
| Platform | Linux 6.8.0 x86_64, GM Warren cluster |
| Locked audit env | Python 3.11.16, numpy 2.4.6, scipy 1.17.1, pandas 2.3.3, matplotlib 3.11.2, pytest 9.1.1 |
| Producing env (recovered by experiment) | Python 3.12.14, numpy 2.3.5 |
| `uv` | 0.12.18, installed into an isolated venv; system and Conda environments untouched |
| Execution policy sha256 | `cd9b5651be804a9a7dc4d8edf5ddad068735db8f4d8ca4ed65c153bcaa31b1d2` (unchanged, still fail-closed) |
| Panel manifest sha256 | `c1343c4333d662c6…` (see `MANIFEST.sha256`) |

```bash
uv sync --locked --all-groups --extra audit --extra hub
export ARB_REPO=<worktree> ARB_PUBLIC_PANEL_MANIFEST=<out>/panel_manifest.json
uv run --offline --locked --all-groups --extra audit --extra hub \
  python -m pytest tests followup24/tests harness_attr/tests evidence_audit/tests -q -rs
python -m evidence_audit.verify_atlas --atlas-run "$ATLAS" --run-dir "$FOLLOWUP" \
  --expected-manifest-sha256 1914837ece87bfe129613e0bfb2d073a3fdf284639550296d20cc1614acd7c09 \
  --out "$AUDIT_OUT/atlas.json"
python -m evidence_audit.closed_loop_validator --run-dir "$FOLLOWUP" --atlas-run "$ATLAS" --out "$AUDIT_OUT/stage_d.json"
python -m evidence_audit.harness_closed_validator --run-dir "$MAIN_RUN" --atlas-run "$ATLAS" --out "$AUDIT_OUT/main_closed.json"
python -m evidence_audit.endpoints_v2       --root "$PUBLIC_ROOT" --panel-manifest "$MAN" --out "$AUDIT_OUT/endpoints.json"
python -m evidence_audit.recompute_contrasts --root "$PUBLIC_ROOT" --panel-manifest "$MAN" --out "$AUDIT_OUT/uncertainty_sensitivity.json"
python -m evidence_audit.paper_assets       --root "$PUBLIC_ROOT" --panel-manifest "$MAN" \
  --out-macros "$AUDIT_OUT/macros.tex" --out-tables "$AUDIT_OUT/tables" --lineage "$AUDIT_OUT/lineage.json"
python -m evidence_audit.figures_paired     --root "$PUBLIC_ROOT" --panel-manifest "$MAN" --out "$AUDIT_OUT/floor_figure.pdf"
```

Evidence was **copied** into the acceptance workspace and every command ran against the copy. The
original run directories and atlas were never written to; this was verified after the fact.

## 2. Required inputs, provenance and missing access

| Required input | Status |
| --- | --- |
| Atlas `20260912T221315Z_atlas_build_1f070f` (privileged episodes, meta, manifest, provenance, summary) | **5/5 present** |
| Independently trusted ORIGINAL manifest digest | **found** — `outputs/runs/followup24_v1_20260914T041103Z/audit/inventory_files.json`, frozen **2026-09-14T23:00:17Z** |
| Atlas files matching that prior receipt | **5/5 byte-identical** |
| `followup24_v1_20260915T015604Z` release, selection, priors, Stage-D plan, both models' journals/steps/metrics | **10/10 present** |
| `harness_attr_20260916T034836Z` release, frozen plans, episodes, priors, `closed_episodes.restricted.csv`, fixed records | **8/8 present** |
| All nine planned models' journals and steps | **present** — 63 journals (7 conditions × 9), 45 step files (5 closed conditions × 9) |
| Public panel raw JSON and action tapes | **165 condition directories, all carrying tapes**; 33 consumed by the analysis, all present |
| Quarantined mistagged floor files | **still quarantined and excluded** |

**Nothing required was missing. No access request is outstanding.**

On the anchor: it is a receipt from a different phase, frozen nine days before this audit, for a
different purpose. It authenticates the atlas **bytes since 2026-09-14**. It does not authenticate
the atlas against its generating process, nor exclude modification between the 09-12 build and the
09-14 receipt. The atlas is therefore recorded as **integrity-verified against an independent prior
anchor**, which is stronger than a self-made hash and weaker than end-to-end provenance.

## 3. Tests

| Configuration | Result |
| --- | --- |
| Code-only worktree, no evidence linked | 441 passed, 53 skipped, 0 failed |
| With real evidence and the reviewed manifest | ****475 passed, 3 failed, 19 skipped** — every failure is a finding, not incidental breakage: `test_untampered_run_passes` (F1) and two `test_generated_assets` cases (F2)** |
| Node without `git` on PATH | 17 failures — see finding F3 |

Resource use is in `RESOURCE_SUMMARY.json`; every check ran single-process, one numerical thread,
under the documented 600 s / 2 GiB supervisor, and **no cap was exceeded or bypassed**.

Skips are genuine unavailability (BALROG not importable here, restricted supplemental inputs not
hydrated, frozen reference code not hydrated, historical GM study code path not supplied) and are
**not counted as passes** anywhere in this report.

## 4. Acceptance, reported separately

### 4.1 Stage-D closed loop (two models) — **conditionally accepted**

| | Locked `uv` env | Producing conda env |
| --- | --- | --- |
| Identity completeness | 2048/2048, 0 dup, 0 missing, 0 unexpected | same |
| States verified | 1600 | **2048** |
| Actions / source labels / dose mappings re-derived | 1600 each | **2048 each** |
| Replay mismatches | 44 | **0** |
| Metric join | 84/128, 1 field mismatch | **128/128, 0** |
| Oracle DP vs brute force | PASS (3 cases) | PASS (3 cases) |
| Verdict | **fail** | **pass** |

Accepted **in the producing environment only**. See finding F1.

### 4.2 Main study, nine models — **accepted (first real-evidence validation)**

`harness_closed_validator` verdict **pass** under the producing environment: 9 planned models,
5 closed conditions (`nolist_free_uniform`, `list_enum_uniform`, `nolist_free_minimum`,
`nolist_free_random`, `nolist_free_balanced`), **5,760 exported episode metric rows** reconciled.
Under the locked environment it fails with `state or component identity mismatch` — same cause as
F1. Its own stated limitation is carried forward: not a fixed-history audit, not aggregate table or
rank verification, not atlas authentication.

### 4.3 Fixed-history rankings — **not accepted; not attempted**

Inventoried only (63 journals include `fixed` and `dev` conditions; `fixed_records.restricted.csv`
present). **No validator exists for this arm.** The Stage-D and main-study passes say nothing about
it. This remains the largest uncovered claim surface.

### 4.4 Public panels — **accepted**

Strict manifest validation passed: **33 conditions, 4,800 records**, every expected world identity
derived from the frozen BALROG task configuration and the versioned `episode_seed` function, exact
identity match, action tapes required and present. No zeros were substituted and no identity set
was silently intersected.

| Contrast | Point | 95% CI | Worlds | Floor reps |
| --- | ---: | --- | ---: | ---: |
| BabyAI, Qwen3.5-9B − expert floor | −0.2563 | [−0.3063, −0.2031] | 160 | 1 |
| BabyAI, Llama-3.1-8B − expert floor | −0.2438 | [−0.2938, −0.1938] | 160 | 1 |
| Crafter, Qwen3.5-9B − random-valid floor | −0.0230 | [−0.0368, −0.0089] | 128 | 5 |
| Crafter, Llama-3.1-8B − random-valid floor | +0.0723 | [+0.0566, +0.0900] | 128 | 5 |

All four reproduce the committed values exactly.

## 5. Discrepancies, patches and reruns

See `CLAIM_RECONCILIATION.md` and `REPLAY_PORTABILITY.md`.

- **7 committed macro values and `babyai_paired.tex` do not reproduce.** All are CI bounds of
  descriptive per-condition means, differing by 0.001–0.007; the committed intervals are uniformly
  the wider. No point estimate and none of the four headline contrasts is affected. Regeneration is
  identical under both interpreters, so these are **stale committed assets**, not numerical drift.
  The repository's own `test_generated_assets.py` independently flags them.
- **Two software patches, both scoped, neither weakening a check:**
  1. `evidence_audit/tests/test_cross_check.py` invoked `paper_assets.py` without
     `--panel-manifest`, which that module now requires, so all 10 real-data cross-check tests
     errored out and the test that pins the two analysis paths together could not run at all.
     Passing the argument makes them run: **10 passed**.
  2. Added `evidence_audit/tests/test_replay_portability.py`, a synthetic regression pinning the
     exact-hash behaviour behind F1.
- **My own two errors, corrected and recorded:** a YAML parser that did not strip an inline comment
  polluted the Crafter task string and produced 128 wrong expected seeds (caught by the strict
  identity check, which is what it is for); and an inventory table that mis-paired journal and step
  condition names and printed "NO" where coverage was complete.
- **No original artifact was modified, no tolerance loosened, no identity check bypassed.**

## 6. Statistical sensitivity

Full detail in `STATISTICAL_RECONCILIATION.md`. Point estimates are identical under all three
interval constructions; widths move by at most 7%; **all four contrasts exclude zero under all
three**, including the crossed-run construction that preserves shared-run dependence.

- **Supported:** the direction and approximate magnitude of all four floor contrasts, on the
  observed runs and worlds, under every justified construction tried.
- **Weakened:** any claim that a specific interval has nominal coverage over a population of runs.
  With two model runs no method here is calibrated — the historical algorithm least of all
  (29.4% synthetic coverage under a shared run effect), but crossed-run too (81.9%).
- **Undecidable from this evidence:** general run-level significance; the cause of live-pipeline
  nondeterminism; anything about the fixed-history rankings.

The local audit's objection is methodologically right and, on these panels, changes no substantive
conclusion. I did not change the estimand.

## 7. Prioritized issues

| # | Issue | State |
| --- | --- | --- |
| F1 | Closed-loop state replay reproduces only in the producing environment; 1 ULP (max rel. diff 2.189e-16) flips the exact `canonical_hash`. 276/2048 hashes differ under the locked env | **awaiting owner decision** |
| F2 | 7 committed macros + `babyai_paired.tex` stale vs regeneration | **complete** (diagnosed, quantified, not overwritten) |
| F3 | Test suite has an undeclared dependency on the `git` executable; 17 raw `FileNotFoundError` failures on a machine without it | **failed / open** — portability defect, not fixed |
| F4 | `paper_assets.py` uses a private permissive loader that silently overwrites duplicate world identities; `test_cross_check.py` pins the estimator but not the loader | **awaiting owner decision** (generator feeds the manuscript) |
| F5 | One condition directory held two BALROG invocations (320 records where the design expects 160) | **complete** — verified identical 160/160, quarantined in the acceptance copy only |
| F6 | `test_cross_check.py` could not run on real data | **complete** — fixed, 10 passed |
| F7 | Fixed-history ranking arm has no validator | **blocked** — needs new code, out of scope here |
| F8 | Cause of live-pipeline nondeterminism | **blocked** — raw requests and batch composition were never saved |

No skipped essential gate is marked complete.

## 8. Outputs, hashes and privacy

Hashes in `MANIFEST.sha256`; classification in `PRIVACY_CLASSIFICATION.json`.

- Sanitized, report-only: `reports/receiving_acceptance/receiving_acceptance_20260923T104330Z/` — proposed destination
  private GitHub `ywen0511/adaptive-rehab-agent-benchmark`.
- Restricted: `outputs/receiving_acceptance/receiving_acceptance_20260923T104330Z/` — the 2.1 GB evidence copy, restricted
  inventory, drift dumps, quarantined invocation, regenerated candidate assets. Proposed
  destination private HF `adaptive-rehab-research/adaptive-rehab-runs` and `-inputs`. Gitignored
  before any data was written.

**No new remote delivery occurred.** No commit, push, merge, PR, HF upload, permission change or
public release. `main`, `zt_0923` and `fix/local_closure_20260923` are untouched; work sits on a
local branch in a separate worktree. Zero GPU jobs, zero model calls, zero monetary cost.

## 9. Proposed next steps — NOT executed

1. **From existing artifacts only:** decide F1; route `paper_assets` through the strict loader and
   regenerate (F4); refresh the 7 stale macros (F2); declare the `git` dependency or remove it
   (F3); write a fixed-history validator and run it on the retained journals (F7).
2. **Needs new evidence and separate authorization:** a fresh instrumented run to attribute the
   live-pipeline nondeterminism (F8); independent run replication for a calibrated interval claim.
3. **Needs owner authorization before any transfer:** publication of this report bundle.

No clinical validity, universal model failure, new real-LLM result or publication readiness follows
from this acceptance.
