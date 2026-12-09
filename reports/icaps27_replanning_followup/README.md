# Fixed review cost and the value of continuation

This CPU follow-up uses the 153 validation episodes and frozen policies from release icaps27-extension-20261208031814. Values of return and regret are in 0.001 repetitions/s per episode.

| Policy | Median time (ms) | 95th percentile (ms) | Mean regret |
|---|---:|---:|---:|
| One-visit base, eight-visit planner at visits 1 and 2 | 5.14 | 5.43 | 0.10291 |
| Direct two-visit planner | 2.53 | 2.64 | 0.03356 |

Both policies ran on the same Apple arm64 machine under Python 3.11.16 and NumPy 2.4.6. Numerical libraries used one thread. The timer included rebuilding the planner tables and following all sixteen actions from the patient's initial budget. Scoring and integrity checks ran outside the timer. Timing used three repeats per patient and policy, alternating order across patients and repeats after one discarded warm-up per policy. All 918 timed paths matched their reference action sequences. The mean difference between per-patient median times (scheduled minus direct) was 2.58 ms [2.56, 2.60]. Direct planning increased mean paired return by 0.06935 [0.02891, 0.11909]. Intervals use 10,000 patient bootstrap samples. [Raw timing pairs](paired_cpu_latency.csv) · [Environment and estimates](timing_summary.json)

## Early review and its two losses

For each opportunity-positive case, enumerate all 120 two-visit calendars. Find its best return when both calls are unrestricted, when visit 1 is required and visit 2 excluded, and when visit 1 is excluded. Averaging each patient's maximum gives the three bars in panel B of the revised figure. Early actions influence later performance and the remaining budget. The two harmed cases had a starting budget of 71 units. Both baseline paths began with doses 3, 8, 8 and both deployed calendars began with 8, 8, 4. Relative to the base, the calendar lost 0.04657 and 0.46204. The retrospective reviewer-specific ceiling could save both calls. [Per-patient calendars](../icaps27_replanning_extension/extension153_pairs.csv.gz) · [Full validation results](../icaps27_replanning_extension/extension153_cells.csv)

## Qwen prefix replay

For fixed timing on the one-visit base, carry forward zero, one or both recorded Qwen actions and then resume the base from the resulting budget. All 2,448 steps and 153 returns agree with the released episodes. The mean first-change effect was −0.08701. The second change, conditional on the first, contributed −0.22478. Their sum reproduced the released value on every case. Among the 33 changed cases the first dose improved on the base dose in all 33 with optimal continuation; with base continuation 31 lost and two gained. The second dose reduced return in all 33 relative to the first-change-only path. [Case-level replay](patient_replay.csv) · [Paired estimates](qwen_summary.json)

## Reproduce

Run from the project root with the study CPU interpreter and the mounted, frozen population at the extension's original run path. Point RELEASE_ASSETS at the folder containing the original Release's Qwen step archive. The replay checks its published digest. Matplotlib is required for the figure. Timing estimates vary with machine load. The reference action checks and the replay are deterministic.

~~~bash
export PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code REHAB_REPO="$PWD"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m icaps27.fixed_calendar_timing
python -m icaps27.qwen_prefix_replay "$RELEASE_ASSETS"
python -m icaps27.replanning_figure
~~~
