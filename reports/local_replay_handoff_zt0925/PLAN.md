# Local replay and delivery repair — prospective plan

Base `zt_0925` at `f056431ca620731e2c4dd40e1849594c3dacfed7`.
Owner asked the local agent to take the next feasible steps. Local work only:
no GPU/model calls, paid services, commit/push/HF transfer, or original-data edits.
Earlier private branch publication authority is not reused for this phase.

1. Add a separate, exact CPython 3.12.14 replay profile and guarded offline entry
   point. Preserve root `.python-version`, `requires-python`, lock, simulator and
   policy gates. Wrong interpreter must refuse before reading restricted inputs.
2. Audit the 26 delivered sanitized reports against the old manifest. Preserve that
   manifest and both mismatches; create a separately labeled current-byte snapshot.
   Do not claim this authenticates missing raw artifacts or repairs their history.
3. Preserve full-precision descriptive interval values in manuscript-generation
   lineage without changing estimators or rendered numbers. Add regression coverage.
4. Provide a fresh-output manuscript-asset staging/check path; do not overwrite
   `paper2/` or hand-edit the seven rounded bounds. Missing raw inputs stay blockers.
5. Test refusal/tamper paths and offline regressions, record dependencies, source
   hashes and resource receipts; provide a concrete receiving prompt and final report.

Data selection: no new patients or model samples. Software tests are synthetic.
Existing Git reports are read-only evidence. No private raw evidence exists here.
If a new finding changes the plan, label it exploratory, not prespecified.

Resources: one compute process, numerical threads=1, <=600 seconds/check and
sampled process-tree RSS<=2 GiB. Local verification budget <=1,200 seconds,
estimated <5 minutes; isolated free dependency setup <=600 seconds separately.
Use existing `evidence_audit.local_check`; retain all failed attempts and logs.
Host has about 584 GiB disk free. Free Python/dependencies may be downloaded only
into project-local isolated paths, never system/Conda/global configuration.

Reports: `reports/local_replay_handoff_zt0925/`.
Private/synthetic staging: `outputs/local_replay_handoff_zt0925/` (ignored).
Finish local tooling and checks; report original-data, PDF inspection, cost-proof
and remote-transfer gaps rather than calling them accepted.
