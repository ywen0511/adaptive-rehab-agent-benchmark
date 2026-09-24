# FINAL_REPORT — existing-evidence delivery and manuscript acceptance

Run `artifact_zt0926_20260924T034420Z`, executing `PROMPT_ARTIFACT_FINISH_ZT0926.md`.
Worktree `arb_artifact_zt0926`, branch `artifact_zt0926_wt`, HEAD
`d86c1ca638a8d81c7d5079982f6ddc5ac7752104` on `fix/artifact_acceptance_zt0926`; base
`4cb3b315` (`zt_0926`) verified as an ancestor.

Free local CPU only: **zero GPU, zero model calls, zero paid services**. The task prompt itself
authorises no commit, push or transfer.

## 1. Artifact inventory and producer provenance

Detail in `INVENTORY_AND_PROVENANCE.md`.

- **All 18 restricted references resolve** to real files or trees: 18 present, 0 missing. Two are
  virtual environments (`.venv-inspect`, `.venv-wrong311`) and are **excluded from delivery** —
  exactly the entries the gap review flagged.
- **Old manifest preserved**: 24 match / 2 mismatch / 0 missing, exit 1. Today's hashes are not
  relabelled as original authentication.
- **The write-order explanation is now independently traced, not merely reported.** The old
  finalizer is retained (`old_finalize_zt0925.py`, sha256 `72de5641a8b2…`) and its source shows
  the manifest written at line 50 while the two mismatching files are written at lines 69 and 71.
- **Producer provenance recovered** from immutable git evidence, not from today's checkout:
  commit `551d7da7a353f016b05092fbf752c777315b9aa4`, branch `finalize_zt0925_wt`, dirty true,
  producing code equal to git tree `2f906d2d…` with no tracked change outside `reports/`. The
  original fields were empty because that node had no `git` executable. The packaging checkout is
  recorded separately and does not fill historical fields.

## 2. Minimal evidence inventory — one precise blocker

Four build attempts failed and are all preserved; the fourth is the real one:

**`JSON control file exceeds 8 MiB`** — the genuine `aggregate_acceptance.json` is 9,785,830
bytes because it carries a SHA-256 for every panel input. A labelled diagnostic with only that role
swapped succeeds (52 files, 0 excluded, `local_inventory_not_semantic_acceptance`), proving the
size ceiling is the sole obstruction.

**I did not split, truncate or strip the receipt to fit.** That would evade a stated limit and
silently reduce evidence. This needs an owner decision: a larger control-file ceiling for role
receipts, or a separately scoped delivery for the aggregate receipt.

Bundle **validation** is separately blocked: no owner-approved transfer record exists, so no trusted
manifest digest exists. The validate path was exercised only as a labelled self-consistency
diagnostic (`listed_bytes_verified_not_semantic_acceptance`) using the manifest's own hash, which
is explicitly **not** trusted validation.

## 3. Five-asset gate

| Target | Result |
| --- | --- |
| `paper_v2` | **tool_pass** |
| `paper_v3` (new version created here) | **tool_pass** |
| `paper2/` negative control | **rejected, exit 1** |

Success is `paired_assets_pass_not_full_manuscript_acceptance` — the five paired assets, nothing
more. `paper2/` was never edited.

## 4. Claim review

`CLAIM_MAP.md`. All-data-fitted-atlas conditionality, retained-record-only Crafter replay, the
pinned numerical environment, two-run conditional intervals and unknown historical cluster cost are
each stated in `paper_v3`. Fixed, closed, aggregate and atlas routes were **re-run** here; Stage D
and the corrected selection/flip routes were **carried forward and hash-checked only**, and are
reported as such rather than as reruns.

## 5. Manuscript and rendered-page review

`PDF_VISUAL_REVIEW.md`. New version `paper_v3`; `paper_v2` and `paper2/` preserved.

| Item | Value |
| --- | --- |
| Pages | 39 |
| Build | 0 errors, **0 overfull boxes**, 0 undefined references, **0 `Float too large` warnings** |
| `main.tex` sha256 | `436b34f0f8d8edf1ac189d4d61803c21100dca8d35e066f826bc243e1e65edad` |
| **`main.pdf` sha256** | **`c1fefef24d2cc9bd37ff31d89ce8db4060ab894c600fae12a9accc58f8165ec7`** |
| Renderer | PyMuPDF 1.28.2 at 110 dpi; all 39 pages rasterised |

The three oversized floats (`rank_stability`, `balrog_models`, `balrog_sweep`) are resolved by
**layout only** — smaller face, tighter rows and columns — with no cell, column spec or rule
altered. Mechanical measurement over all 39 pages found no margin overflow, no empty page, no
unrendered macro and no unresolved reference.

**Unresolved visual finding: Figure 1 on page 14.** Nine converging series have direct labels drawn
on top of one another at the right edge, producing an illegible ~4.7 pt block. Nothing is missing
or wrong, but the figure is unreadable there. I did not fix it: the figure comes from a plotting
script outside the five assets this gate covers, so changing it would alter an asset whose
generator is not under review. Text extraction could never have found this — it is the reason
rendered-page review is required.

## 6. Suites, reported separately

| Suite | Result |
| --- | --- |
| Historical suite, real inputs, unchanged | **579 passed, 19 skipped, 2 failed** |
| New-paper gate (`paper-check`) | **tool_pass** on `paper_v3` |

The two failures are the historical `paper2` asset tests. They were **not** skipped, xfailed or
resolved by editing old artifacts. All 19 skips are genuine unavailability.

## 7. Publication candidates

`PUBLICATION_CANDIDATES.json`, `MANIFEST.sha256`, `RESOURCE_AND_COST.json`.

| Class | Destination, after separate owner authorization |
| --- | --- |
| Code and sanitized reports | private GitHub `ywen0511/adaptive-rehab-agent-benchmark` |
| New manuscript, receipts, restricted traces | private HF `adaptive-rehab-research/adaptive-rehab-runs` |
| Frozen inputs | private HF `adaptive-rehab-research/adaptive-rehab-inputs`, without overwriting |

The 52-file minimal bundle is **not** the complete raw-study delivery. Token-pattern scanning
cannot prove absence of private data; manual privacy review remains required.

Resources: 4 supervised checks in this report directory, 142.5 s, 512.7 MiB peak, no cap exceeded
and nothing split to evade a limit. **Historical cluster cost remains `unknown`** — free offline
work cannot retroactively establish it.

## 8. Remaining blockers

1. **Aggregate receipt exceeds the 8 MiB control-file ceiling** — owner design decision.
2. **No trusted manifest digest** — bundle validation cannot be trusted validation until an
   owner-approved transfer record exists.
3. **Figure 1 label collision** — unresolved by choice, outside this gate's asset scope.
4. **Upload authority** — no transfer performed or authorized by the task.
5. **Live reproducibility** — raw requests and batch composition were never retained. A separate
   instrumented, demonstrably zero-charge study would be needed; it is proposed, not launched.

Local completion is not remote delivery, and not research completion.
