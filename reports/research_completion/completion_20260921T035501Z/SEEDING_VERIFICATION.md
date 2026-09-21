# SEEDING_VERIFICATION — the paired worlds are real, checked against the environment

`evidence_audit/verify_seeding.py`, run on the 120 CPU episodes of the seeded pilot
(`results_null-agent__ep8__seedc20260921r0_{benchmark,random_valid,expert}`).

The point of these checks is that none of them trusts a field this project writes about itself.
Check 1 recomputes the seed independently. Checks 2-4 go to the environment.

| # | Check | Result |
| --- | --- | --- |
| 1 | The seed **BALROG** recorded equals `sha256(base, env, task, episode_idx, replicate)` | **PASS** — 120/120 episodes |
| 2 | Episode *i* is the same world in all three conditions (same seed *and* same mission) | **PASS** — paired 40/40 |
| 3 | Instantiating the environment at the recorded seed reproduces the recorded mission | **PASS** — 40/40 |
| 4 | Distinct episodes are distinct worlds (distinct initial grid, agent pose, mission) | **PASS** — 0 duplicates across all five task families |

Check 3 is the one that matters, and it is the one the earlier evidence lacked. The recorded seed
is only a claim about which world ran; rebuilding the environment through BALROG's own `make_env`
at that seed, along the evaluator's exact reset path, and recovering the same mission string turns
it into a verified fact. Had the harness actually used some other seed — the fixed `7`, or a
wall-clock fallback — the mission generated at the recorded seed would not have matched what was
written, and check 3 would fail.

Check 4 is what the superseded design could not show. Under the old fixed seed every episode of a
task family was the same world, so episode files were replicates of one configuration, not a sample
over worlds. Here all 40 initial states are distinct.

## Why there is no race across workers

`Evaluator.run_episode` reads the seed from the shared `self.config`, which would be unsafe if
workers were threads. They are not: `balrog/evaluator.py::_run_parallel` uses
`multiprocessing.get_context("fork")` and `ctx.Process`, so each worker owns a private copy of the
config and processes episodes one at a time. The write and the subsequent read are therefore
confined to a single worker. Checks 1-3 confirm this empirically rather than by reading alone:
every recorded seed is the one specified for that episode index, and every recorded world is the
one that seed generates.
