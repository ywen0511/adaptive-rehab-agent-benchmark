# Free local completion extension — final report

## Outcome

Completed the locally available source-path audit and versioned editorial-build
work. The new English v6 candidate is compiled and visually reviewed, not declared
submission-ready. No empirical study was rerun, no clinical claim was added, and
no missing historical file was invented. No HF, credentials, paid service, model/GPU
call, dependency install, Git commit/push or public release occurred this extension.

Working branch: `fix/github_evidence_review_20260924`, local and uncommitted.
Code base remains `12acbf23d74ee2f7ec19fc9b7bd4618cab0a0677`; evidence snapshot remains
`287ed0dd8aaf714f1003ebc04291381ef93758ce`. Earlier report/receipt files and candidates
remain historical snapshots. README/AGENTS routing and output-ignore rules are the
only modified tracked files relative to the code base; new helpers are supplementary.

## 1. Source-path review: substantive corrections

Twenty catalog rows now have scoped findings linked to 29 retrieved public source
files, full commits, SHA-256 and inspected line ranges in SOURCE_AUDIT.json/MD.
Seven original abbreviated row pins expand to six distinct repository commits.
This does NOT recover all historical versions: TextWorld is a separate dependency
specified only by a lower bound, and previously missing pins were examined at new,
explicitly identified snapshots. The original survey CSV remains unchanged.

Important findings, with exact source links in SOURCE_AUDIT.md:

- AgentBench: the pinned BLEU function can return the unmatched command; malformed
  tool calls re-prompt. The previous substitution-else-termination description was
  too broad. A separate repeated-action rule can terminate.
- WebArena: default max_retry=1 means one generation attempt, not an extra retry.
  NONE output and consecutive-failure termination are configurable mechanisms.
- BrowserGym and tau: catching an exception after attempted execution does not
  establish state rollback or a guaranteed no-op.
- MiniWoB: a Dict action-space declaration does not make arbitrary invalid input
  impossible. GLAM's candidate-index policy is a different interface, not proof
  that all possible failures disappear.
- AgentLab returns None after exhausted parsing attempts; episode truncation needs
  runner evidence. OSWorld behavior depends on parser and runner; current code
  includes truncated-code recovery and multiple empty-action handling paths.
- AgentGym's current BabyAI invalid-action branch was inspected beyond the flag:
  it returns before the low-level environment execution branch.

The v6 catalog labels, introduction, related work and methodology now reflect these
distinctions. Historical reporting tags are explicitly retained annotations, not
newly certified publication frequencies. No prevalence or exhaustive novelty claim
is made. This was static inspection; none of the downloaded code was executed.

## 2. Editorial generation now has a tested current route

`reviewed_build.py` reconstructs v5 or v6 from the 42 pinned original source/assets,
using a trusted manifest and exact in-memory patch. The default CLI revision is v6;
the handoff commands specify it explicitly. All source/output hashes must match.
Source drift, a changed patch/manifest, stale regenerated captions, extra source
files, symlinks, unsafe paths and output overwrite attempts are rejected.

This fixes reproducible generation of the CURRENT reviewed manuscript without
rewriting legacy empirical generators or historical estimators. It deliberately
does not support arbitrary new study data: that would need a new reviewed revision.
An old generator can still be run separately, but its changes fail this verification
route; callers must verify before/after compiling and after generator execution.

There are 24 final editorial/source-integrity tests, all passing, including a new
minimal handoff copied to an independent project-local directory and run with Python
isolated mode and project import variables removed. Earlier intermediate suites
had 17 and then 23 tests; these counts overlap and must not be added together.
This is macOS local portability, not Linux or another-computer validation.

Empirical macro files, figures and numerical table rows match original paper_v4.
The v6 changes relative to v5 concern four TeX source files (main, introduction,
related work and catalog). Full v4-to-v6 patch and hash map are saved separately.

## 3. Manuscript / PDF

Candidate: `outputs/local_completion_extension_20260924/paper_v6_candidate/main.pdf`.
SHA-256: `110960781c6a2688d968feaf8b688a492429a87c5b72cb506d0a06d3c2a1f043`.
41 pages. Two installed-TeX passes completed with shell escape and automatic
installation disabled. The final log contains no undefined references, overfull
boxes or oversized floats. All seven rendered contact sheets (pages 1–41) were
inspected, with individual views of pages 4 and 41 for the changed catalog/appendix.
No clipping or overlap was observed at that review scope. Dense historical tables
remain an internal-draft layout, not journal-format certification.

The previous Poppler bbox failure was not retried or relabeled as a pass. This
extension used normal text extraction and raster rendering with bbox explicitly
skipped. The PDF skill guided the separate-copy and visual QA workflow. Full-size
proofreading of every character, automatic bbox certification and exhaustive
bibliography verification are not claimed.

The v4/v5 source and PDFs are unchanged. The new source rebuild does not reuse the
old paper_v4 five-asset receipt as acceptance of changed v6 captions. Source
preservation, structural review, PDF layout and raw-data acceptance remain distinct.

## 4. Failures and resource accounting

The public-source downloader used 59 recorded requests and 2,917,644 received bytes
including the refused oversized response, about 15.1 seconds within its cumulative
budget. The AgentGym recursive tree exceeded the unchanged 2 MiB per-response cap
and stopped that attempt. Known specific paths were then retrieved with cumulative
accounting carried forward. Three bad path attempts returned 404, including the
attempted MiniWoB underlying-instance path, which remains outside the checked scope.
The alternative AgentGym path succeeded. Original logs/receipts are preserved.

No caps increased: <=90 download requests, <=32 MiB cumulative bytes, <=600 seconds
download time and 15-second socket timeout; one supervised compute job/numerical
thread, <=600 seconds/check and <=2 GiB sampled RSS. Total supervised time is audited
across the EARLIER 64.016 seconds plus both new ledgers against the same 1,200 seconds.
Exact totals are in FINAL_PROVENANCE.json. RSS sampling is not a hard memory cap.

An initial helper lint check found import spacing; it was fixed and checked again.
An initial multi-file patch failed its context check before edits and was reapplied
against the actual source context. No failed output was passed off as a success.
The first new resource entry initially appended to the old ledger was relocated
byte-for-byte into this extension's ledger; the old ledger digest is restored and
both the new entry and its log remain. This preserves history without resetting use.

The earlier 568 passed / 53 skipped full-code run was not rerun just to inflate
counts: no production simulator/estimator code changed. Its raw-input skips and
the producer's two historical paper2 failures remain unresolved, not silently fixed
by the new editorial tests.

## 5. Remaining blockers and recommendation

The locally available editorial and scoped source-path work is complete. This is
not completion of all research, raw-data acceptance or submission preparation.

Still required:

1. Original public-panel manifest, complete generator lineage/receipt, journals,
   trajectories and atlas anchor materials listed in the earlier REMAINING_INPUTS.
   These are recoverable only where the original files actually exist.
2. Free independent raw-to-result replay on that machine or after an explicitly
   approved scoped transfer; no new model calls are needed for existing-artifact checks.
3. Missing original runtime/request/batch history, where recoverable. Current source
   snapshots and new runs cannot retroactively repair absent historical records.
4. Publication-reporting verification and broader literature review before submission;
   this source-path audit does not prove a benchmark never reported a metric.
5. A scientific decision on the population-of-runs uncertainty target before making
   calibrated general-run claims. No additional study or GPU replication was authorized.

Recommend evidence recovery/replay next, not another GPU evaluation. All deliverables
are local; docs/EDITORIAL_SOURCE_HANDOFF.md gives exact commands and storage routing.
Future private GitHub publication requires approval. No HF upload is required.
