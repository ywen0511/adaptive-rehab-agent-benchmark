# PORTABILITY — running the verification outside the repository working directory

Section 9 asks that reusable verification scripts not depend on hard-coded cluster paths and that
they run from outside the working directory. Both were false when this run started.

## What changed

`crafter_replay.py`, `env_replay.py`, `verify_seeding.py` and `request_release.py` had the
repository root, the BALROG source tree and the weights cache written into them as string
constants. They now derive the repository root from the module's own location and read the rest
from the environment, with the cluster locations only as a fallback:

| Variable | Default | Used by |
| --- | --- | --- |
| `ARB_REPO` | derived from the module's own path | all four |
| `BALROG_SRC` | cluster path | the two replay modules |
| `ARB_RUN_ROOT` | `<repo>/outputs/runs/harness_attr_20260916T034836Z/balrog` | `verify_seeding` |
| `HF_HUB_CACHE_DIR` | cluster path | `request_release` (revision presence check) |

`gate_t_replay.py`, `gate_t_closed_loop.py`, `paired_analysis.py`, `paper_assets.py`,
`figures_paired.py`, `endpoints_v2.py` and `gate_d_divergence.py` already took every path as a
required CLI argument.

## Executed check

From `/tmp/arb_outoftree_<pid>`, with `ARB_REPO` and `BALROG_SRC` exported and the repository only
on `PYTHONPATH`:

| Path | Result |
| --- | --- |
| `request_release.py` (release gate) | decided correctly — 4 granted |
| `gate_t_replay.py` | verdict PASS; 6,912 first actions, 2,730 repairs |
| `gate_t_closed_loop.py` | verdict PASS |
| `env_replay.py` | A/B/C/E pass 10/10; D fails as expected |

Output artifacts were written into the temporary directory, not back into the repository.

## Scope of this claim

This is **same-machine** acceptance: a different working directory and a clean environment on the
same cluster, with the same interpreters and the same data. It is **not** another-machine testing —
nothing here establishes that the scripts run on a fresh host, against a fresh clone, with
independently installed dependencies. The locked-installation check in earlier phases covered a
clean clone on one Mac; that is a different claim again, and neither substitutes for the other.
