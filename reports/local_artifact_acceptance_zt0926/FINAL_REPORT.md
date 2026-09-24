# Local artifact acceptance completion

Base: `zt_0926`, `4cb3b315fae6db00624cbef773116052ca186499`.
Local branch: `fix/artifact_acceptance_zt0926`; changes are uncommitted and unpushed.
Scope: the owner's locally feasible offline audit/tooling task, not research completion.

## Completed

1. Independently checked the received report manifest: **11 match, 0 mismatch,
   0 missing**, with **18 restricted references not verified**. The receipt is
   [received_report_audit/ORIGINAL_AUDIT.json](received_report_audit/ORIGINAL_AUDIT.json).
   The earlier 26-file manifest's 24-match/2-mismatch failure remains unchanged.
2. Wrote an explicit [evidence-gap review](EVIDENCE_GAPS.md), separating independently
   checked report bytes, producer-reported empirical passes, and missing primary
   material. It qualifies the claimed old finalizer trace and mechanical PDF checks.
3. Implemented `evidence_audit.evidence_bundle`: explicit minimal artifact selection,
   required evidence roles, declared producer source separate from packaging checkout,
   byte hashes and a separately trusted manifest anchor. Refuses missing/unknown
   provenance, path traversal, symlinks, archives/executables, credential-shaped
   content and explicit environments; excludes nested environments/caches with reasons.
   It inventories but never copies/uploads, and never promotes a failed receipt to a
   semantic pass. Ceilings: 20,000 files / 2 GiB listed payload bytes.
4. Implemented `evidence_audit.manuscript_acceptance` and the pinned launcher route
   `paper-check`. It regenerates all five paired-panel assets and requires exact
   equality with a **separate new manuscript**, checks supported literal-TeX structure,
   retains failed attempts and lineage, and explicitly leaves visual/whole-paper
   acceptance unperformed. Historical `paper2/` and its tests remain intact.
5. Added failure-path/tamper tests and a real-generator integration over a labeled
   **synthetic** 33-condition, 4,800-record panel. This is software evidence, not a new
   empirical result or verification of the absent private panel.
6. Updated README, AGENTS, documentation index and English handoff, plus the new
   [single receiving prompt](../../PROMPT_ARTIFACT_FINISH_ZT0926.md). Previous prompts
   remain historical rather than automatic queues.

## Checks and resources

| Check | Actual result |
| --- | --- |
| Focused first pass, including full synthetic regeneration | 43 passed |
| Complete four-directory offline regression | **547 passed, 53 skipped, 0 failed**; pytest 62.93 seconds |
| Independent code-only copy | 839 inventoried files copied and hash-checked; no Git metadata, inherited venv or private payload |
| Fresh copy installation | Exact CPython 3.12.14; locked dependencies installed offline from cache in a new isolated venv |
| Copied new-tool tests from unrelated cwd | 27 passed |
| Copied import/preflight | Passed; import paths belong to copy; preflight is not empirical replay |
| Missing new-paper arguments / missing bundle selection | Expected exit 1, correct refusal reasons and retained machine-readable receipts |
| Copy source after checks | All inventoried copied bytes unchanged |

Full logs and resource rows are in `checks/`; the copied-checkout receipt is
[PORTABILITY.json](PORTABILITY.json), and its exact input snapshot is
[COPY_MANIFEST.json](COPY_MANIFEST.json). The 53 skips are individually reported in
`checks/full_offline_01.log` and are not private-data passes. Real-data historical
paper tests still require their original inputs; we did not resolve, exclude or
xfail the two producer-reported historical failures.

Through installation, focused checks, full regression and clean-copy verification,
supervised wall time was about **90.0 seconds**, peak sampled process-tree RSS
**683,524,096 bytes (~652 MiB)**. One numerical thread, <=600 seconds/check,
2 GiB sampled RSS; phase budget 1,200 supervised seconds was not approached.
The final review receipt includes the later short lint/check command in its ledger
total. RSS sampling is not a kernel hard memory guarantee. Hardware memory query
was sandbox-denied as recorded in the prospective plan; sufficient free disk and
the existing process monitor were used. No GPU, live models, paid APIs/services,
global/Conda changes, commits, pushes or HF uploads occurred.

Portability means **same Mac, independent directory and fresh venv**, reusing the
existing exact Python runtime and public dependency cache. It is not another
computer/Linux, remote download acceptance or a fully hermetic build. The copy
predates this final report/review helper and final documentation links; no production
source was changed after its creation. Those later files are covered by the final
static [local review receipt](LOCAL_REVIEW.json), not retroactively by the copy.

## What remains and who can do it

The actual latest manuscript source/PDF, raw panel and complete restricted acceptance
receipts are not in this checkout. Therefore this phase **did not**:

- independently rerun the reported authentic nine-model/aggregate validations;
- accept the real new manuscript's five assets or confirm its claim revisions;
- visually review any of the reported 39 pages or resolve the three oversized floats;
- recover unknown producer provenance, certify historical zero cluster cost, or fix
  live-pipeline reproducibility/uncertainty with new evidence;
- transfer any artifact remotely or provide a new HF revision.

Next, the agent holding those materials should follow
`PROMPT_ARTIFACT_FINISH_ZT0926.md`: reconcile provenance, prepare the minimal explicit
bundle (no virtualenvs), run `paper-check`, reconcile all claims, fix layout in a new
version and visually inspect every page. This is principally **existing-evidence
CPU/document work, not a new GPU experiment**. The same work can be done here if
the owner later supplies the authentic materials with appropriate access; it does
not intrinsically require a different agent.

The research remains an internal conditional simulation/audit draft, not submission-
ready or clinically validated. Two model runs do not establish population-level
uncertainty; atlas fits use all available data; Crafter retained-record verification
is not fresh live replay. These boundaries cannot be repaired by packaging software.

All current artifacts are local. After separate owner approval, sanitized code/reports
are candidates for the private GitHub repository and restricted paper/evidence for
private HF `adaptive-rehab-research/adaptive-rehab-runs`. Do not upload the entire
worktree, `.venv`, `.handoff_checks` or `outputs` parent. No transfer authority is
implied by this report. This completes the feasible local task, not the whole study.
