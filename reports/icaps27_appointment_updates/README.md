# How much could adapting to a newly confirmed appointment add?

Before each dose, both planners learn the interval until the next visit. Each patient's three equally weighted futures place the same three short intervals after visit 3, 7 or 11. The first two intervals are identical across futures. For more distant intervals, both planners use the same frozen task-specific empirical development distribution. Parameters, budget, dose grid, duration and horizon stay fixed. A calendar commits to review visits; the dose selected on those visits still responds to the interval actually announced.

| Mean gain over direct P1 (0.001 reps/s) | Development (298) | Validation (153) |
|---|---:|---:|
| Best pair selected separately for each future | 0.251956 | 0.230635 |
| Best patient-specific pair shared by all three futures | 0.251271 | 0.229246 |
| Difference (hindsight opportunity) | 0.000684 | 0.001389 |
| Patient-bootstrap 95% interval for difference | [0.000003, 0.001922] | [0.000000, 0.004115] |
| Patients with zero difference | 293/298 | 151/153 |
| Patients with difference at least 0.010 | 3/298 | 1/153 |

All 120 pairs were evaluated per future. Maximizing each patient's three-future mean before comparing to the three separate maxima handles tied optimal schedules. The median and 95th percentile of the difference were zero on both panels. The two validation exceptions had gaps of 0.20447 and 0.00807. This measures the residual value of scheduling across futures for a given patient when the best common pair is already known. A learned intake rule can also make errors choosing that common pair.

We froze the design and numerical screen in commit d8e6e66. The rollout would proceed to online trigger training only if the development mean was at least 0.010 and at least 5% of patients had a gap of at least 0.010. Both conditions failed. We froze the two development-derived deployment alternatives before inspecting validation in commit 8d58880. On validation, the best global calendar (visits 1 and 2) and the five-neighbor intake rule both gained 0.218811 [0.151919, 0.291185] over P1. They tied on every patient. Intake assigned visits 1 and 2 to 148 patients, visits 1 and 10 to four, and visits 1 and 7 to one. The oracle common-calendar value exceeds these deployed returns by 0.01043; the remaining 0.00139 is the extra hindsight gain from future-specific timing. Consequently this experiment gives no full-minus-intake or full-minus-masked estimate. With the fixed calls, the executed dose path differed between futures on five validation patients.

## Information and checks

Only the current confirmed interval changes the expected contribution of the current dose. For each prior candidate, replacing the first expected retention factor by its known value gives the new forecast; later visits still use the original unknown-gap continuation under the development law. Both P1 and P8 reconsider the action for every possible remaining budget before each visit. The evaluator separately scores each resulting path under the true schedule. Unit tests compare this cache to a full planner rebuild, integrate over explicit unknown suffixes, and verify identical policy rows given identical announcements across different hidden futures. Scalar rollouts check selected calendars in every patient-future.

The validation panel has appeared in earlier experiments. This is a new controlled scenario on those patients. None of the offline maxima is supplied to either deployed rule. Numerical ties use 1e-9 scaled units. Percentile intervals use 10,000 draws over patients after averaging the three futures. Scientific tables, calendar scores and frozen rules are versioned here; original gap sequences and patient parameters remain in the authorized input mount.

Reproduction from the repository root, with the frozen restricted population mounted at the previous extension run path:
~~~bash
export PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code REHAB_REPO="$PWD"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m pytest -q icaps27/test_appointment_updates.py
python -m icaps27.appointment_updates development
python -m icaps27.appointment_updates validation
~~~
