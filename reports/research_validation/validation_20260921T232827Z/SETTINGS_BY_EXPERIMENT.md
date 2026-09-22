# SETTINGS BY EXPERIMENT — the 160-vs-512 discrepancy, resolved from the runs

The manuscript stated a single 160-token generation budget for all nine models, while the public
preregistration states 512. Both numbers are real; they belong to different experiments. Verified
from the recorded runs, not from configuration files.

| Experiment | Arm | Generation budget | How verified |
| --- | --- | --- | --- |
| E1 fixed-history (clinical panel) | 9 models | **160 tokens** | Across 9,642 saved replies the largest `output_tokens` is exactly 160, and the only `finish_reason == "length"` occurs at 160 — the cap is observed being hit |
| E1 closed-loop (clinical panel) | 9 models | 160 tokens (never approached) | Across 92,160 saved steps the largest `output_tokens` is 28 and no reply ends on `length`; the budget is not binding here |
| E2 public (BALROG) | 2 models, re-measured | **512 tokens** | `harness_attr/ops/balrog_job.sh` passes `client.generate_kwargs.max_tokens=512` |

## Consequence

The budget is a **factor that differs between E1 and E2**, not a matched setting. E1 and E2 numbers
are therefore not replications of one another, and the manuscript now says so in the setup rather
than asserting one budget for everything.

The closed-loop row matters for interpretation: because the budget is never binding there (28 of
160 tokens at most), a change in budget could not move those results, so the E1 closed-loop numbers
are insensitive to this factor. The fixed-history arm does touch the cap, in exactly one of 9,642
replies, so it is very nearly insensitive too — but "very nearly" is not "identical", and the
difference from E2 is not a rounding detail: 160 against 512 is a different interface for a
reasoning-capable model.

## Scope of what was re-run

The nine-model E1 panels, the older noise controls and the compliance sweeps were **not** re-run in
this validation phase. Only the two-model public conditions were re-measured, and only those carry
the corrected harness. The panels retain their own settings and captions; no claim is made that all
nine models were re-run.
