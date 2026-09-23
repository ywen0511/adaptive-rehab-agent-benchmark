# Local evidence hardening plan (2026-09-23)

Base: `a61309a850651822b204af7996659d5cbec8f587` (`zt_0923`).
Authority: owner asked this agent to complete everything feasible locally, at zero
incremental monetary cost. No model inference, GPU, paid service, commit, push or
HF upload is part of this local pass. Historical inputs/results remain unchanged.

## Prospective local checks

1. Strict closed-loop validation: reject missing/nonfinite metrics, duplicate joins,
   incomplete model/journal coverage, raw/label/accounting inconsistencies. Exercise
   production replay with self-contained synthetic journals and explicit tampering.
   Fixtures establish software behavior, not historical clinical/LLM results.
2. Public panels: share strict loading/preflight across endpoints and paper assets;
   require expected identities and replication, and reject incomplete CLI output.
3. Statistical audit: inspect the two-stage estimator's dependence assumptions and
   analytically known cases; run bounded, seeded synthetic coverage diagnostics.
   Do not replace unavailable real-data estimates with invented new numbers.
4. Source/portability: replace cluster-specific defaults in modified tools, preserve
   manifest integrity, inspect authorized HF metadata for actual evidence availability,
   and exercise clean isolated installation plus non-project-directory commands.
5. Manuscript: reconcile scope, chronology, uncertainty and clinical limitations
   throughout sources; rebuild and render the PDF. Mark unvalidated retained panels
   explicitly. Do not claim a source edit validates an experiment.

Each discovered extension is logged as exploratory, not backdated into this plan.
Pass requires discriminating positive and negative checks, not a test count alone.
Missing private inputs block real replay only; finish code/fixtures/docs independently.

## Resources and outputs

Machine: macOS arm64, 32 GiB RAM, 12 logical CPUs, about 589 GiB free disk.
Use one compute subprocess and single-thread numerical libraries, isolated locked
dependencies, no network from computational checks. Initial per-check supervision:
600 seconds and 2 GiB process-tree RSS; adjust only for an explained meaningful
check, never silently. No arbitrary overall research deadline is imposed. Keep
usage and failed attempts in the new report, never reset old ledgers.

Small evidence: `reports/local_review_20260923/`. Scratch, fixture artifacts and
rendered pages: `outputs/local_review_20260923/` (ignored). Environment: `.venv/`.
All are inside this worktree under the authorized target project. Original adaptive
sources and `reference/` manifests are read-only. Final handoff distinguishes local
verification, historical reports, and remote/raw-data tasks not executed here.
