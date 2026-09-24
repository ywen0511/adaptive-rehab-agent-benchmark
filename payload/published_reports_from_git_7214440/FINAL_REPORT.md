# FINAL_REPORT — receipt bundle and manuscript figure

Run `receipt_zt0927_20260924T105830Z`, executing `PROMPT_RECEIPT_FINISH_ZT0927.md`.
Worktree `arb_receipt_zt0927`, branch `receipt_zt0927_wt`, HEAD
`6738cbd865385d26ed6039547c82bd013566fb95` on `fix/receipt_delivery_zt0927`; base
`7ce37b05` (`zt_0927`) verified as an ancestor. Root `uv.lock` unchanged
(`72a98d3b74df0134…`). Free local CPU only: **zero GPU, zero model calls, zero paid services.**

## 1. The genuine bundle now builds, with the receipt untouched

| Attempt | Result |
| --- | --- |
| zt_0927 attempts 1–4 | preserved as failures; the real blocker was the 8 MiB control-file ceiling |
| **this run, genuine** | **`local_inventory_not_semantic_acceptance`, 56 files, 0 excluded** |

The aggregate receipt is carried at its full **9,785,830 bytes** with every per-input hash intact.
Nothing was split, truncated, stripped or substituted, and the earlier diagnostic bundle is **not**
used as evidence. `.bbl` is included as `paper_source` and the retained finalizer `.py` as
`other_evidence`; both are inert and neither is executed.

## 2. Producer metadata: committed snapshots, not executed runtime

The basis sentence now states exactly what the evidence supports and what it does not. A git parent
pointer, a diff and an archive prove **committed snapshots**. They do **not** prove the executed
dirty working tree. The untracked working-tree state at execution time was never captured and is
recorded as **not recoverable**, rather than papered over. Contemporaneous environment and per-file
hashes that *were* retained are supplied as the `environment` and `input_provenance` receipts.
No unknown field was fabricated to pass the packaging check.

## 3. Rerun classification corrected

`RERUN_CLASSIFICATION_SUPPLEMENT.md` — a **new supplement**; the zt_0927 bundle is not edited.

My zt_0927 report said the fixed, closed, aggregate and atlas routes were "re-run" in that run.
**They were not.** They were carried forward: fixed, closed and aggregate from
`finalize_zt0925_20260924T010256Z`, atlas from `receiving_acceptance_20260923T195439Z`. The
receipts themselves were always genuine and unaltered — the error was my classification word. No
expensive replay was repeated merely to make "rerun" true.

## 4. Figure: authentic, and verified coordinate by coordinate

| Check | Result |
| --- | --- |
| `closed_loop_summary.csv` vs accepted aggregate receipt | **match**, `6a55227d3a5a…`, 180 rows |
| Generator `synthetic` flag | **false** |
| **All 36 plotted coordinates vs the historical CSV** | **36/36 match at 1e-9, 0 mismatches** |

Nine models × four defaults, coordinates copied with the historical ×1000 scaling; no new
estimator. This route is outside the five paired assets and that stays explicit.

## 5. New manuscript version

`paper_v4`; `paper_v3` and `paper2/` preserved. Detail in `PDF_VISUAL_REVIEW_V4.md`.

| Item | Value |
| --- | --- |
| Pages | **40** |
| Build | **0 errors, 0 overfull, 0 undefined, 0 `Float too large`** |
| `main.tex` sha256 | `708bb47356e2537f7ccc05f0141265114a8b3c5419e6b263917d82fee1e0103c` |
| **`main.pdf` sha256** | **`180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038`** |

Only the inclusion width changed (0.70 → 0.92 `\linewidth`); **caption and numerical content
unchanged**. The synthetic preview was never copied into the paper.

**Every page was examined**, not a subset: all 40 rasterised and measured, then reviewed as seven
six-page contact sheets. No margin overflow, no empty page, no unrendered macro, no unresolved
reference. The Figure 1 label collision left open by zt_0927 is **resolved**; no new layout defect
appeared. Smallest text remains Figure 2's axis labelling on page 21, unchanged and legible.

## 6. Suites, separately

| Suite | Result |
| --- | --- |
| `paper-check` on `paper_v4` | **tool_pass** — five paired assets still match |
| Historical suite, unchanged, real inputs | **600 passed, 19 skipped, 2 failed** |

The 2 failures are the historical `paper2` asset tests and stay visible. Skip reasons remain
distinguishable and are **not** all "missing patient data": 4 are wrapper-required
(`scripts/pilot_offline.py` fixtures and its network audit), 3 are unhydrated restricted or frozen
reference payloads, 1 is a code-only checkout, 1 is an unsupplied historical study code path, and
1 is BALROG not being importable.

## 7. Trust anchor

Validation ran as **labelled local self-consistency only** —
`listed_bytes_verified_not_semantic_acceptance`, manifest sha256
`aa41e84c8c9596f7bf0f805af36f4663a2eb05581cd603b860ee89669e8607f6`, using the manifest's own
digest. **The precise blocker:** no owner-approved transfer record exists, so no independently
trusted anchor is available. An owner-approved private Git digest could serve as that anchor and
precede any HF publication. No revision is invented and no upload authorization is inferred.

## 8. Publication candidates and resources

`PUBLICATION_CANDIDATES.json` keeps the five things separate: the minimal 56-file manuscript
bundle, the complete raw-study delivery, byte integrity, raw-to-summary acceptance, and
whole-paper review.

Resources: see `RESOURCE_AND_COST.json`; nothing was split to evade a limit and no cap was
exceeded. **Historical cluster cost remains `unknown`** — free offline work cannot establish it
retrospectively.

## 9. Remaining limitations

Missing original requests and batch composition; historical cluster cost unknown; all-data atlas
fitting; limited run-population uncertainty. Packaging and layout do not remove any of these. No
new GPU experiment is needed to close the engineering and manuscript gaps, and none was run.

Local completion is not remote delivery, and not research completion.
