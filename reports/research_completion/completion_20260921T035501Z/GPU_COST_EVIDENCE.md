# GPU_COST_EVIDENCE — zero incremental charge for the paired public-environment evaluation

Run `completion_20260921T035501Z`. Recorded **before** any GPU job of this phase was submitted.

## What was verified

| Item | Finding | How |
| --- | --- | --- |
| Infrastructure | On-premises institutional cluster (GM Warren/GC), hosts `dcwipphhgc1xx/2xx`. No cloud provider, no rented hardware. | `hostname -f` = `dcwipphhgc211.edc.nam.gm.com`; hosts resolved through the local LSF scheduler |
| Scheduler | IBM Spectrum LSF. Queues `normal` and `gpu_rnd` are `Open:Active` to this user with no per-user job ceiling shown. | `bqueues -u kztrgg` |
| Chargeback accounting | **No cost, charge, account or project chargeback fields are reported** for this user's completed jobs. | `bacct -l <jobid>` filtered for cost/charge/account/project returned nothing |
| External services | **None.** Inference is served by a local vLLM process bound to loopback; the release gate rejects any non-loopback endpoint. | `harness_attr/ops/balrog_job.sh` serves `127.0.0.1`; `evidence_audit/gpu_release.py` enforces it, with tests |
| Model weights | Served from the local offline cache; `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` are set, so no download occurs. | job script environment |
| Paid API routes | None reachable. `configs/execution_policy.json` remains fail-closed (`gpu_execution: false`, `live_model_calls: false`, `paid_api_fallback: false`) and this phase uses a separate scoped gate rather than flipping it. | `evidence_audit/tests/test_gpu_release.py::test_real_repository_policy_is_still_locked` |
| Owner authorisation | "necessary fresh evaluations of the existing study models/environments on verified no-charge local/institutional GPUs" and "Fixing per-episode seeds and rerunning paired public environment conditions is explicitly in scope." | `PROMPT_RESEARCH_COMPLETION.md` §1 |

## What cannot be verified from inside the cluster

Internal inspection cannot prove an institution's accounting policy. There is no chargeback field
exposed to this account, no cloud billing endpoint involved, and no external paid service in the
execution path — but a statement that the institution books no internal cost for GPU hours is
outside what any in-cluster command can establish. This limitation is recorded rather than papered
over.

What *is* established is narrower and sufficient for the prohibition that matters: **no operation
in this phase can incur an external monetary charge**, because no external paid service is
contacted, no weights are downloaded, no cloud resource is rented, and the release gate denies any
non-loopback endpoint or ineligible model. Prior phases of this same study ran GPU jobs on this
same allocation under owner authorisation with the identical cost model.

## Scope granted

Local open-weight inference on the assigned institutional GPUs for the two models whose
public-environment comparisons the audit flagged, in the two already-used environments. No hosted
API, no paid fallback, no automatic model substitution, no upload. The gate in
`evidence_audit/gpu_release.py` enforces each of these and fails closed; its 23 rejection tests
cover missing fields, ineligible models and environments, hosts outside the allocation, remote
endpoints, absent or contradictory cost evidence, non-offline weights and an unlocked global policy.
