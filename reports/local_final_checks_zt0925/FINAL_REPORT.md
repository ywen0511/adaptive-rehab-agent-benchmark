# Final local acceptance and pre-publication review

Branch: `fix/replay_handoff_zt0925`, based on `zt_0925` at
`f056431ca620731e2c4dd40e1849594c3dacfed7`, with uncommitted local changes.
No Git commit, push, HF upload or remote permission operation was performed.

## Outcome

The two owner-assigned local tasks are complete: clean-directory installation/
verification, and final code-only handoff review. This is not completion of the
research, empirical evidence acceptance, a revised manuscript, or remote delivery.
The detailed static review verdict and inventory are in
[DELIVERY_REVIEW_02.json](DELIVERY_REVIEW_02.json); the environment/check receipts are in
[PORTABILITY.json](PORTABILITY.json). Publication still requires owner approval.

## Clean-copy results

The existing code-delivery allowlist and credential-pattern scanner selected
795 files (9,899,741 bytes). Each was copied and SHA-256 compared. The independent
copy contains no `.git`, inherited virtual environment, original outputs, private
reference payload or transferred credentials. Frozen reference manifests remain
present, so missing inputs fail instead of being silently fabricated.

The fresh runtime is CPython 3.12.14, downloaded free into the copy's own
`.bootstrap_local/python/`. A new `.venv-replay312/` was created with the same
`uv sync --locked --all-groups --extra audit --extra hub --python 3.12.14` setup
documented in the handoff. Public dependency cache reuse was explicit; dependency
installation additionally used `--offline`. No global/Conda environment changed.

Checks run from an unrelated working directory:

| Check | Result |
| --- | --- |
| Isolated installed-package import | Passed; package root and venv prefix equal the copied checkout, exact Python version checked |
| Historical replay launcher preflight | Passed; deliberately not called empirical replay |
| Missing private bundle | Expected exit 1 and `BUNDLE VERIFICATION FAILED` |
| Null private input revision | Expected exit 1 and immutable-40-character-revision error, before credentials/network |
| Complete four-directory offline suite | **520 passed, 53 skipped, 0 failed**, 66.35 seconds |
| Original report manifest | Expected exit 1, 24 matching/2 mismatching sanitized files; original failure retained |
| Copy integrity after checks | Every inventoried copied source byte unchanged |

The 53 skips are recorded individually in `checks/offline_suite.log`. They involve
unavailable historical/private artifacts; none certifies the producer's 537/19/2
real-data test result. No real model, GPU, inference API or fresh patient data was
used. The whole supervised installation/check job took 81.14 seconds and peaked
at 664,502,272 observed process-tree RSS bytes (about 634 MiB), below 2 GiB.
Thread limits were one; job limit was 600 seconds. This is same-Mac validation,
not Linux, a second computer, remote download acceptance or a hermetic build.

## Final review findings and fixes

1. Added `.venv-replay312/` and `outputs/replay312_*/` to `.gitignore`. These exact
   names occur in the setup commands; both ignore checks passed. This reduces
   accidental staging risk but does not make forced `git add -f` safe.
2. Added the current handoff to the documentation index and linked this supplemental
   report from the current README/handoff. Historical prompts and approvals remain
   historical; the new prompt explicitly forbids new model runs or publication.
3. A broader lint check found an import-order issue in the previous turn's candidate-
   asset test. Fixed import order only, with no production-code or estimator change;
   the final targeted regression is in `checks/import_order_regression.log`.
4. The full copied-suite snapshot predates that test-only import reorder and the
   final documentation/report links. No executable production source changed
   after the copy. Do not call all final documentation bytes part of that earlier
   immutable copy snapshot. `COPY_MANIFEST.json` records the exact tested copy.
5. The earlier `reports/local_replay_handoff_zt0925/SOURCE_SHA256.txt` is preserved.
   Four entries now intentionally differ: `.gitignore`, root README, replay handoff
   and the import-order-only test. The new review lists old/new hashes; it does not
   rewrite the previous receipt to pretend it was created against newer files.
6. The first review attempt reported its own not-yet-created JSON receipt as a
   broken link. That failure remains in `DELIVERY_REVIEW.json`. The review script
   now distinguishes its receipt self-link from missing external/local inputs;
   the corrected attempt uses a separate `DELIVERY_REVIEW_02.json`, never an overwrite.

The review inventories changed/untracked delivery candidates only, verifies that
they are in the code-only allowlist, scans credential-shaped content without
printing matches, checks current relative documentation links, validates protected
lock/reference/policy/remotes bytes, and checks that CI remains manual and owner-
gated on a self-hosted no-charge runner. This review does not stage any files.
Local paths and software/environment metadata are intentionally present in logs;
they are suitable only for the existing private handoff. Automated secret patterns
plus manual review are not a mathematical proof that all sensitive data is absent.

Earlier failed/expected-failure checks remain visible. The sandbox-denied hardware
memory query is recorded in the plan; the runtime process-tree monitor was used.
Initial lint findings are described above, not recast as initially passing.

## Remaining work and exact handoff

The next reader should use [PROMPT_FINALIZE_DELIVERY_ZT0925.md](../../PROMPT_FINALIZE_DELIVERY_ZT0925.md).
Routine work remains free/offline; neither installation nor this acceptance releases
GPU/model calls, uploads, modified scientific claims or wider data use.

The agent holding the authentic original results and newest 40-page manuscript
must complete real-data replay receipts, regenerate empirical paper assets into a
NEW manuscript version, reconcile numerical claims, compile, fix the reported two
overfull boxes and visually inspect every page. None requires a new GPU evaluation
merely to resolve the existing delivery defects. Missing evidence stays a blocker;
synthetic passes and new self-hashes cannot substitute for original authentication.

Historical `paper2/`, its two empirical stale-asset failures and the two original
report-manifest mismatches remain unchanged. Historical cluster cost remains
unknown where the source record says unknown. No restricted new manuscript or raw
panel was acquired/uploaded here. These remaining tasks can also be done locally
if the owner later supplies the authentic materials with applicable access rights.

Local staging is inside this worktree's ignored `.handoff_checks/final_zt0925_*/`.
The exact path is in the receipt. Do not upload that entire directory, the virtual
environment, private outputs, or a broad parent folder. Code and reviewed summaries
are intended for the existing private GitHub only after explicit owner approval;
private raw evidence follows the existing HF authorization and revision policies.
