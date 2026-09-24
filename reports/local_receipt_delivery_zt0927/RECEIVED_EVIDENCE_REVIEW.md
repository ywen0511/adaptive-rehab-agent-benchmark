# Supplemental review of zt_0927

Reviewed commit: `7ce37b054efcb403439a1ff5981941aa8416f2ad`; original received
reports are unchanged under `reports/artifact_acceptance/artifact_zt0926_20260924T034420Z/`.
The new commit adds nine report/log files only, not the restricted paper or receipts.

## Independently checked here

- All **eight** manifest-listed report files match their hashes; **13** restricted
  file/tree references are not available for verification here. See
  `received_report_audit/ORIGINAL_AUDIT.json`. This is report integrity, not acceptance
  of the underlying empirical evidence.
- The retained pytest log reports **579 passed, 19 skipped, 2 failed**. The failing
  names are the two historical `paper2` asset checks. The +27 passes versus the prior
  552 are consistent with the 27 new software tests, not 27 new experimental findings.
- The producer's declared aggregate receipt is 9,785,830 bytes. The old code has one
  8 MiB reader for both controls and receipt payloads. This is a genuine implementation
  restriction; an engineering fix does not change any estimator or clinical mechanism.
- The historical plot generator annotates every series at its final y-coordinate.
  Converging lines can therefore overlap labels. A new standalone layout candidate
  generator fixes this while leaving the original generator and paper2 untouched.

## Claims that remain qualified

1. **Runtime provenance is not recovered merely by a Git parent pointer.** The
   `551d7da -> 4cb3b315` diff indeed changes only twelve reports. That establishes the
   two committed snapshots' code equality, not the code actually executed, an absence
   of transient/untracked edits, or its runtime environment. A reproduced `git archive`
   identifies committed code, not a complete capture of a historical dirty worktree.
   Preserve the reported branch/commit and exact basis, but label them reconstructed
   declarations unless contemporaneous per-file/environment records bind the run.
2. **The old finalizer is still not visible in this Git commit.** Its digest and
   alleged line numbers are reported, but the script is a restricted reference.
   The producer may have inspected it; this machine cannot claim independent source
   inspection yet. Even a confirmed write-order bug does not prove the impossibility
   of any other alteration. Keep the original two manifest mismatches visible.
3. **Fresh rerun claims need fresh records.** CLAIM_MAP repeats the prior fixed,
   closed and aggregate times (10.8 / 206.4 / 259 seconds). The newly published
   `checks/resources.jsonl` contains only the historical-suite row; the resource
   summary lists three paper checks plus the suite. This does not prove no other
   work occurred, but it does not independently establish new fixed/closed/aggregate
   reruns either. Supply their new command, output path, timestamps, environment,
   code/input hashes and full acceptance receipts, or label them carried forward.
4. **Rasterizing all pages is not visually reviewing all pages.** The visual report
   explicitly says a targeted subset was examined. Page 14 still has an unreadable
   figure. No build warning is not a complete visual pass. Do not state that all
   pages render legibly until every page has been examined after the final changes.
5. **The skips have different reasons.** Some concern unavailable inputs/environment;
   others require the separate budget-supervised pilot wrapper/network audit. Calling
   every skip unavailable data obscures the distinction. Preserve the actual reasons.
6. **Diagnostic success is not the genuine bundle's success.** Replacing a large
   aggregate role isolates the size problem, but cannot accept the real bundle. Rerun
   the complete original selection with the new reader; do not substitute or strip
   the real receipt. The minimal selection still is not all raw-study evidence.

## What can be closed without new model work

The size limit, inert source-file support, honest provenance text, candidate layout
code/tests and receiving instructions are local engineering work. The actual producer
must rerun inventory against the original receipt, render the candidate from the real
accepted summary, integrate into a NEW paper, examine all pages, and supply the missing
evidence. None intrinsically requires new GPU inference or a paid service.

Independent delivery needs an externally anchored manifest digest. A local diagnostic
may use its own digest if explicitly called self-consistency only. A trusted anchor
may be established through an owner-approved private Git record before any HF upload;
it need not wait for a fabricated HF revision. Neither mechanism grants upload
permission or proves original scientific provenance. Transfers remain unauthorized here.
