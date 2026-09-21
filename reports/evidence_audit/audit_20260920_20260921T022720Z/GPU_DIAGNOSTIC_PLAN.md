# GPU_DIAGNOSTIC_PLAN — Section 5 C3

**Status: NOT RUN. Not needed for the questions this phase raised.**

C3 authorises a narrow local-GPU diagnostic only when Phases A/B and C1/C2 identify a specific
unresolved issue that cannot be answered from saved logs, CPU rescoring or scripted replay. Two
candidate questions were considered and both were resolved without generation.

| Candidate question | Resolution | Evidence |
| --- | --- | --- |
| Does the zero-substitution discrepancy persist under matched seeds and repeated serving? | Resolved on CPU. The first divergence is at **step 0** in all ten paired Crafter episodes, with identical actions producing different observations in nine of them and **zero** episodes diverging from an identical observation. The cause is unpinned episode-to-world assignment, not serving nondeterminism. | `divergence_crafter_qwen35_benchmark_vs_random.csv`, `PUBLIC_ENV_AUDIT.md` §C1 |
| Does a corrected parser or fallback change the affected public-environment finding? | Not answerable by re-running the current harness. The finding that changed is the **replication unit**: a condition's episode files are repeats of 5 (BabyAI) or 8 (Crafter) distinct configurations under one environment seed. Re-running without per-episode seeding reproduces the same configurations and adds no information. | `PUBLIC_ENV_AUDIT.md` §C0 |

## Why a GPU run would not help

The defects found in the public-environment arm are **seeding and pairing defects in the harness**,
not uncertainty about model behaviour. Generating more episodes under the existing configuration
yields more repeats of the same five BabyAI configurations. The correct remedy is per-episode
seeding with paired assignment across conditions followed by a fresh run, which is new experimental
work outside a correction phase and is recorded instead as the highest-priority next experiment in
the manuscript's limitations section.

Spending the 4 GPU-hour allowance to re-measure a quantity whose sample size is 5 would not change
any claim, and every claim that depended on the inflated sample size has already been withdrawn or
restated at the correct unit.

## Gate status, had it been requested

| Gate | Status |
| --- | --- |
| Specific unresolved issue requiring generation | **Not met** — both candidates resolved on CPU |
| Documentary evidence of zero incremental charge | Not established in this phase; not pursued, since the necessity gate failed first |
| Global execution policy | Remains fail-closed (`gpu_execution: false`, `live_model_calls: false`); untouched |
| Phase-scoped release route | Not built; no guard was modified, removed or bypassed |

Consequence for the claims: none. No claim in the corrected manuscript depends on evidence that a
C3 run would have supplied.
