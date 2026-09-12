# Phase 1–2 completion report

Historical engineering milestone only. The later reaudit clarified that scientific
design was not finalized by this milestone; see `FEASIBILITY_REPORT.md` for current status.

Completed locally on 2026-09-10 America/Los_Angeles (2026-09-11 UTC).
This report concerns the owner's two requested work packages: scientific audit and
CPU foundation implementation. It does not mark the later full research study or remote
publication complete. The longer Phase 0–9 numbering in `IMPLEMENTATION_PLAN.md` is a
different, future work queue.

## Deliverables

1. **Scientific audit:** corrected simulator/filter separation, frozen powers, source
   split interpretation, atlas provenance, decision timing, information isolation,
   action support, paired comparisons and normalization. See `SCIENTIFIC_AUDIT.md`.
2. **CPU implementation:** scalar M1 generator/filter; budgeted seeded environment;
   lossless vector and Track-A language observations; seven simple/privileged policies;
   exact dynamic-programming oracle; synthetic and descriptive atlas adapters; strict
   action validation; structured outputs, hashes and deterministic replay.
3. **Handoff:** updated README, agent instructions, dependency lock, CPU configs,
   output/remote contracts and synthetic-test CI definition. The GitHub CI itself has
   not been run remotely. See `CPU_FOUNDATION.md` for commands and file locations.

## Verification actually performed

| Check | Result |
| --- | --- |
| Isolated runtime | uv-managed Python 3.11.16; locked CPU dependencies |
| Unit/integration suite | 67 passed |
| Static checks | Ruff lint and formatting passed |
| Frozen v5 bundle | All 624 files / 961,668,502 bytes verified |
| Separate supplemental bundle | Both files verified; original-source hashes match |
| Actual reference agreement | Hash-verified pure NumPy source functions agree on tiny filter/generator cases |
| Synthetic paired diagnostic | 4 episodes × 2 seeds × 7 policies × 2 representations × 8 visits = 896 transitions |
| Descriptive atlas diagnostic | 2 episodes × 1 seed × 7 policies × 2 representations × 8 visits = 224 transitions |
| Replay | All 896 and 224 transitions passed saved-plan/view/action/outcome replay |

Final diagnostic directories, relative to the repository:

- `outputs/runs/20260911T064452Z_cpu_smoke_v1_a742a92a/`
- `outputs/runs/20260911T064453Z_cpu_atlas_diagnostic_v1_03effa7c/`

Their manifests record exact active source-file hashes, Python/dependencies, config/input
hashes and artifact inventories. Earlier development runs are retained separately, not
overwritten. All runs remain `complete_local_unpublished`. Logs, metrics, trajectories
and replay plans are saved; no learned checkpoints exist because no training occurred.

The atlas adapter reads dose/schedule/split covariates, not recorded outcome values.
Nevertheless, its descriptive parameters were originally fitted on all source outcomes;
these diagnostics therefore cannot count as held-out predictive or prospective clinical
validation. Tiny engineering intervals are not scientific uncertainty estimates.

The runtime emitted nonfatal PyArrow CPU-capability `sysctl` permission warnings in the
local sandbox. Commands exited successfully and replay validated the outputs. A separate
Conda/readline pytest startup problem was avoided by using isolated managed Python;
the existing Conda installation was not changed. The setup downloaded free public
development packages; experiments made no network/model calls.

## Important scientific result and remaining decision

With known parameters, fixed future visits, additive action-independent noise and the
current mean-outcome reward, M1 has an exact open-loop resource-allocation optimum.
Observing the latent deviation does not add decision value in that setting. This is
established by the decomposition in the audit and checked against brute force in tests.
It is not evidence that agents fail, nor evidence that every unknown-parameter variant
is easy. The oracle has privileged parameters and schedule, unlike ordinary policies.

Before a full study, the owner must choose and approve the next scientific scope:

- Retain M1 and test parameter learning/planning and representation robustness, with a
  separately frozen policy selection/test design and honest post-hoc provenance; or
- Pursue a richer rehabilitation environment only with additional evidence and validation.

No new physiology, fatigue, adherence, treatment risk, causal effects or reward was
invented to force difficulty. Track A is controlled template language, not genuine
clinical notes. Same-policy decoding parity is an engineering control, not an LLM result.

## Explicitly not performed

No GPU use, paid model/API calls, RL/LLM training, large experiment, source-model refit,
Git commit/push, Hugging Face upload, credential setup, or independent Linux/remote
download validation. The original adaptive project and frozen v5 payload were not edited;
the two missing inputs were copied into an independent supplemental bundle, never moved.

Remote destination IDs are recorded in `configs/remotes.json`, but the immutable input
revision remains null until an authorized upload and download verification. Local outputs
are staging artifacts, not the promised final remote handoff. Phase 3 publication and
clean-machine verification remain outstanding; do not run `git add .` on the large input
payload before the documented storage gate is satisfied.
