# RESUME

Run `audit_20260920_20260921T022720Z` · branch `audit_20260920_20260921T022720Z` ·
base `origin/zt_0917` (`bfb3b3b`).

**Phase status: complete.** All Section 7 artefacts are present; see `FINAL_REPORT.md`.

**Next safe action:** none required for this phase. Remote publication of the corrected results is
**pending** a separately applicable owner authorisation; the local deliverable and a reviewable
diff are prepared. If that authorisation arrives, verify its scope against
`docs/PRIVATE_RELEASE.md` before pushing anything beyond the work branch.

**Do not redo:** the seven completed CPU jobs in `RESOURCE_LEDGER.jsonl`. Budgets are not reset on
resume. The 200-episode public-environment scale-up must **not** be repeated under the current
seeding: it adds no information (see `PUBLIC_ENV_AUDIT.md` §C0).

**Recommended next experiment (not authorised here):** per-episode seeding with paired condition
assignment in the BALROG environments, then a fresh run. Every public-environment interval depends
on it.

Ledgers: 7 CPU jobs, ~46 s cumulative, 0.175 GiB peak; **GPU 0.0 h, live calls 0, cost $0.00**.
