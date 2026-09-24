# Final local acceptance — prospective plan

Owner authorized the two remaining local checks: current-version clean-directory
installation and final handoff/privacy review. No commit, push, HF transfer,
credential lookup, model call, GPU or paid service. Base branch remains
`fix/replay_handoff_zt0925` on `zt_0925` / `f056431c` plus local changes.

1. Review current commands, routing and tracked/untracked delivery candidates.
   Preserve previous manifests/reports; do not relabel missing empirical data.
2. Use the existing delivery allowlist and secret-pattern scan to copy code,
   docs, tests and frozen manifests into a new ignored `.handoff_checks/` directory.
   No `.git`, virtual environment, private payload, cache or live credentials.
3. Install exact Python 3.12.14 and locked dependencies into the copy's isolated
   paths. Cached public wheels are permitted; record cache/runtime reuse honestly.
   Public free downloads are permitted only if necessary for the documented setup.
4. Check imports, preflight and missing-input/revision refusal from an unrelated
   directory. Run the complete four-directory offline suite in the new venv;
   inspect skip reasons and retain all logs/failures. This is same-Mac validation,
   not Linux, remote retrieval, original-evidence replay or PDF QA.
5. Scan the final new/modified-file inventory without printing possible secrets,
   verify policy/manual-CI restrictions, relative documentation links, protected
   history and new output exclusions. Record any discovered fix separately.

Budget: single numerical thread, <=600 seconds per supervised job, sampled
process-tree RSS <=2 GiB, <=600 seconds cumulative this final acceptance job.
Expected installation plus tests <180 seconds, disk use <1 GiB; over 580 GiB free.
Memory hardware query was sandbox-denied; process-tree monitor remains required.
No meaningless repetitions. A limit or inaccessible input is reported, not bypassed.

Exploratory finding before execution: `.venv-replay312/` and documented
`outputs/replay312_*/` were missing from `.gitignore`; add both. The documentation
index also lacked the current entry point. These are packaging/routing fixes,
not changes to scientific code. Prior SOURCE_SHA256 remains an old snapshot.
