# What can two calls to a deeper planner recover?

On 153 additional held-out simulated rehabilitation episodes, calling the eight-visit planner at visits 1 and 2 recovered **98.6% of its attainable mean gain** over the one-visit base planner. The calendar reached the patient-specific upper bound in all 54 cases with positive opportunity. Two of the 99 remaining cases lost value when both calls were compulsory. The original 32 cases and the new 153 cases are disjoint. The calendar and trigger were chosen on the original development split of 298 patients.

## Validation at two calls per episode

All entries below measure change in terminal simulated performance over the same one-visit base, in 0.001 repetitions/s. Positive values favor the intervention. Intervals are patient-level paired percentile intervals from 10,000 bootstrap draws. The ceilings allow up to two changes, including zero. The calendar, state rule and random policy each use exactly two calls. The exact random result averages all 120 visit pairs for each patient.

| Policy or bound | Mean gain | 95% interval |
|---|---:|---:|
| Upper bound with any legal action | 0.24091 | [0.17573, 0.31280] |
| Upper bound with the eight-visit planner (P8) | 0.23397 | [0.16847, 0.30582] |
| Calendar fixed at visits 1 and 2 | 0.23065 | [0.16483, 0.30308] |
| State trigger | 0.07158 | [0.04075, 0.10706] |
| Exact random calendar | 0.01313 | [0.00908, 0.01771] |

The state rule exceeded random by 0.05845 [0.03115, 0.08944]. The fixed calendar exceeded the state rule by 0.15906 [0.09790, 0.22810]. The mean P8 ceiling minus the calendar gain was 0.00332 [0.00000, 0.00967]. Its median was zero and its maximum was 0.46204. We use the frozen equality tolerance of 1e-12 repetitions/s. The fraction above divides two population means. [Paired estimates](patient_bootstrap.csv) · [Patient results](extension153_cells.csv)

## Which patients and visits account for the difference?

- Fixed timing reached the P8 bound for 151/153 patients. For the other two, the best achievable P8 gain with optional calls was zero. Calling at both early visits caused losses of 0.04657 and 0.46204. In the original panel, the calendar hit the bound on 32/32 patients, including all 11 with positive opportunity. [Mechanism estimates](mechanism.json)
- Among the 54 opportunity-positive patients, 33 had a unique best pair and 21 had ties. Excluding visit 1 cost a mean 0.66292 relative to the best pair in this group. Keeping visit 1 but delaying the second call cost 0.38119 on average. [Calendar heatmaps](extension_calendars.png) · [All enumerated validation pairs](extension153_pairs.csv.gz) · [Two measured trajectories](extension_trajectories.png) · [Visit-level data](extension153_traces.csv)
- At base depths 2, 3 and 5, zero of the 153 patients had a positive P8 ceiling with two calls. The any-action ceiling averaged 0.01609 at each depth. Increasing the base depth by one visit removed most of the opportunity observed at depth 1. These conclusions apply to this simulator and the specified reviewer. [Depth comparison](extension_depths.png)
- Local median CPU time per episode was 2.11 ms for the depth-1 base, 5.21 ms for its state-triggered P8 policy and 8.68 ms for the full-horizon planner. Each measurement rebuilt the planner tables from the frozen prior. [Timing setup](latency_environment.json) · [Timing observations](cpu_latency.csv.gz)

## Reproduction and remaining measurements

The original ordering, input digests and original settings file SHA-256 matched. All 2,304 archived numerical values and all 288 state-trigger sequences reproduced on the original 32 patients. The local rebuilt prior and the archived cluster prior have different serialized digests. The cause is unverified. The GPU host must verify the effective prior, frozen selections and native CPU replay. The new CPU results above were measured locally. The new LLM reviewer comparison requires real inference on the cluster. [Original replay](original_replay.json) · [Input receipt](cohort.json) · [Cluster handoff](../../ICAPS27_REPLANNING_EXTENSION_HANDOFF.md)

To reconstruct the local analysis with the reference inputs mounted, run the following from the repository root in the project CPU environment. The summary command also requires Matplotlib. Run-local outputs are under `outputs/runs/icaps27-replanning-extension/summary`. The summary command writes figures and tables to this report directory. The published CSVs use LF line endings.

```bash
export REHAB_REPO="$PWD" PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for stage in freeze fit evaluate gpu-plan; do python -m icaps27.extension "$stage" || exit 1; done
python -m icaps27.extension_summary latency
python -m icaps27.extension_summary summarize
```
