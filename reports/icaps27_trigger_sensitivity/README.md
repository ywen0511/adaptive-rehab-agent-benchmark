# Does training the trigger for its actual reviewer close the gap?

On the 153 previously evaluated validation patients, matching the target to P8 raised mean gain from 0.07158 to 0.23065. The paired increase was 0.15906 [0.09790, 0.22810]. The matched trigger and visits 1 and 2 gave identical return on each patient. They chose the same visits on only 73 of 153 episodes. Thus the observed result is an exact within-panel return match, with different schedules on 80 cases. These are post hoc sensitivity analyses using a single fitted simulator.

We froze the design in commit 5d491fd and committed the fitted rules in cc06ad7 before scoring either sensitivity. The archived any-action trigger, fixed calendar, data split, feature representation, five development folds and scoring conventions were preserved. The two new targets price spending a P8 call now, including a confirmation, versus keeping it for later. The primary target duplicates the deployment quota in the continuation. A secondary target uses up to two calls in the continuation, as did the original unrestricted target. Both controls used two calls at deployment. Both used 321,117 eligible states from 298 development patients. Both selected penalty 10 and percentile 95; their outcomes were identical case by case in all three conditions.

| Gap order (same 153 patients) | P8 ceiling | Visits 1 and 2 | Original trigger | P8-trained trigger |
|---|---:|---:|---:|---:|
| Observed | 0.23397 | 0.23065 | 0.07158 | 0.23065 |
| Five shortest first | 0.27430 | 0.27430 | 0.09167 | 0.27430 |
| Five shortest in middle | 0.22087 | 0.21758 | 0.06572 | 0.21758 |

Entries are gains over P1 in 0.001 reps/s under the corresponding spacing. Moving the block from early to middle changed the P8 ceiling by −0.05343 [−0.08013, −0.03199] and the calendar gain by −0.05672 [−0.08672, −0.03273]. Visit 1 remained necessary for attaining the positive reviewer-specific ceiling with exactly two calls in both settings. The fixed calendar hit that bound for 56/56 opportunity-positive patients with early spacing and 53/54 with middle spacing. A change in interval order changes the truth values and the elapsed gap visible to the trigger. The ordinary planner retains its original forecast. Full paired intervals, individual visit choices and development CV scores are in this directory. Patient bootstrap uses 10,000 paired draws, seed 20271208. The test checks the deployed Bellman recursion and training labels against independent scalar enumeration, including confirmations.

From the repository root in the CPU environment with the authorized frozen inputs mounted:
~~~bash
export PYTHONPATH=.:src:gm_fullstudy_zt_0913/study_code REHAB_REPO="$PWD"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m pytest -q icaps27/test_trigger_sensitivity.py
python -m icaps27.trigger_sensitivity fit
python -m icaps27.trigger_sensitivity evaluate
python -m icaps27.replanning_figure
~~~
