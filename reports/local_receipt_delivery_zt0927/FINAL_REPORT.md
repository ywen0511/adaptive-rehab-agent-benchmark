# Local receipt and layout completion

Base: `zt_0927`, `7ce37b054efcb403439a1ff5981941aa8416f2ad`.
Local branch: `fix/receipt_delivery_zt0927`. No commit, push, upload or remote permission
change. This completes the feasible local software/fixture work, not the whole research.

## Implemented and verified

1. **Large evidence receipts:** required role JSON now has a 16 MiB read ceiling;
   selection/manifest controls remain 8 MiB. Tested the exact reported 9,785,830 bytes,
   the 16 MiB boundary and boundary + 1 refusal. Bundle byte/file limits, supervisor
   limits and execution policy remain unchanged. Reads are bounded before and during
   I/O; strict duplicate-key/nonfinite/overflow/depth checks remain fail-closed.
2. **Legitimate inert files:** `.bbl` is accepted only for paper_source and `.py` only
   for other_evidence; they are hashed, never executed. Archives remain unsupported by
   the minimal inventory. This does not certify that every original needed artifact
   is already included or that any payload is safe to publish without privacy review.
3. **Honest provenance wording:** a limitations sentence containing 'unknown' no
   longer fails merely because of that substring. Whole-field placeholders still
   fail. New receipts explicitly say declared provenance is not runtime authentication.
4. **Figure-label repair:** added a standalone `default_swap_figure` and pinned
   `figure-layout` route. The external nine-entry legend has distinguishable colours,
   markers and line styles; exact original plotted coordinates/units are preserved.
   Missing, duplicate, unplanned or invalid log-scale series fail, not silently vanish.
   The original generator, paper2 and existing paper assets are untouched.
5. **Visual verification:** created one labeled synthetic nine-series candidate,
   rasterized the actual PDF with Poppler, and inspected the rendered page. Labels
   are separate and unclipped; see [VISUAL_QA.md](VISUAL_QA.md). The PDF skill's
   render-and-inspect workflow was used instead of treating successful drawing as
   visual acceptance. This is **not** the producer's real paper or empirical figure.
6. **Evidence qualifications and handoff:** independently rechecked eight received
   report hashes, with thirteen private references unavailable here; wrote
   [RECEIVED_EVIDENCE_REVIEW.md](RECEIVED_EVIDENCE_REVIEW.md), updated English docs,
   and added [the next receiving prompt](../../PROMPT_RECEIPT_FINISH_ZT0927.md).

## Test and portability evidence

| Check | Result |
| --- | --- |
| Focused final regression | **63 passed** |
| Four-directory offline suite | **568 passed, 53 skipped, 0 failed**, 41.71 seconds |
| Independent-copy complete suite | **568 passed, 53 skipped, 0 failed**, 42.79 seconds |
| Independent code-only copy | 880 files copied and SHA-256 verified; copied source unchanged |
| Fresh isolated install | CPython 3.12.14, unchanged locked dependencies from offline public cache |
| Non-project cwd imports and preflight | Passed; module locations and venv prefix point to copied checkout |
| Missing figure inputs and private bundle | Expected refusal, correct reason and retained records |
| Exploratory 50,000-hash JSON shape | Exact 9,785,830 bytes: role read passed, control read refused, original bytes unchanged |

See `checks/`, [PORTABILITY.json](PORTABILITY.json), [COPY_MANIFEST.json](COPY_MANIFEST.json),
[LARGE_RECEIPT_CHECK.json](LARGE_RECEIPT_CHECK.json) and
[SYNTHETIC_RENDER.json](SYNTHETIC_RENDER.json). The hash-heavy check is explicitly
exploratory, added after boundary tests to examine a receipt with many objects, not
only one padding string. No synthetic datum was put in an empirical asset.

The same-Mac copy uses a fresh venv and an existing exact Python runtime/cache. It
does not establish Linux/another-computer, remote-download or hermetic acceptance.
Its snapshot predates the final report, review helper and exploratory receipt helper;
production modules were unchanged after the full/copy tests. Later bytes are covered
by [LOCAL_REVIEW.json](LOCAL_REVIEW.json), not retroactively by that snapshot.

### Preserved failed attempts

- The first lint attempt found three fixture-import shadowing errors (F811); fixed
  through an explicit fixture wrapper before the focused run. It was not a test pass.
- `targeted_01` genuinely had **1 failed, 61 passed**: this Python parser accepted
  2,000 nested arrays, so relying on its recursion exception was insufficient.
  An explicit 128-level bound was added and tested with escaped-string handling.
  The failure log/resource row is retained. `targeted_02` and both full suites pass.
- Expected missing-input refusals remain separate from unexpected failures. All 53
  skips retain their actual reasons; they are not empirical acceptance. No historical
  paper test was edited, hidden or marked xfail to obtain these local passes.

## Resources, cost and preservation

Approximately **107 seconds** of supervised work before final lint, peak sampled
process-tree RSS **826,654,720 bytes (~788 MiB)**. Exact later total is in LOCAL_REVIEW.
One numerical thread, <=600 seconds/job, sampled <=2 GiB RSS, <1,200 seconds cumulative
phase allowance. Sampling is not a kernel memory guarantee. No job was split to
bypass a limit. No GPU, live model, paid API/service or global/Conda modification.
The unchanged root lock was used in isolated environments; Poppler was already installed.

Frozen inputs/manifests, historical reports, old paper and old plotting generator,
simulator, remotes, policy and dependency lock are protected by final hash review.
Only README/routing notes, new tooling/tests and independent supplemental reports
changed. The original adaptive project was not modified or needed for this task.

## Still blocked on real materials / authority

- The genuine large receipt must still pass **build and validation with its complete
  original selection** on the holding machine; a synthetic pass is not that acceptance.
- The real accepted summary must be bound to its aggregate receipt and regenerated
  with the new layout route, then integrated into a NEW manuscript. Actual PDF
  font size, all-page layout, unchanged claims and five-asset acceptance remain open.
- Runtime-source provenance cannot be certified from Git ancestry alone. Fresh
  fixed/closed/aggregate/atlas reruns require their actual new receipts; otherwise
  classify the evidence as carried forward. The restricted finalizer has not been
  source-inspected here, despite its reported hash and line numbers.
- The trusted transfer anchor and independent receiving check remain separate from
  a local self-hash diagnostic. Nothing has been uploaded and no remote revision is
  invented. Publication requires a separate owner instruction.
- Historical cost unknown, all-data atlas conditionality, two-run uncertainty limits
  and missing original request/batch records remain. These cannot be removed by a
  plotting or packaging fix.

Recommendation: finish existing-data delivery and real-paper review before new GPU
or LLM work. The holder of private materials can follow the new prompt; the same
review could be performed here if those authentic artifacts are later supplied with
appropriate access. Local branch preparation is not remote delivery or study completion.
