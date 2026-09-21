# EPISODE_IDENTITY_AUDIT — E1/E2 corrected from code and direct probes

Run `completion_20260921T035501Z`. Supersedes §C0/§C1 of the previous audit's `PUBLIC_ENV_AUDIT.md`
where they conflict. All evidence below is from the BALROG source and CPU probes, not from
observation-text similarity.

## 1. The trajectory schema (this invalidates one earlier inference)

`balrog/evaluator.py::run_episode` writes one CSV row per step, in this order:

```
response = agent.act(obs, prev_action=action)   # obs here is the PRE-action observation
action   = env.check_action_validity(response.completion)
obs, reward, terminated, truncated, info = env.step(action)   # obs is now POST-action
csv_writer.writerow([step, action, reasoning, <POST-action obs>, reward, done])
```

**The `Observation` column at row *t* is the observation AFTER that row's action.** The initial
observation of an episode is never written to the CSV. The previous audit grouped episodes by
"row 0 Observation" and described the groups as distinct *initial worlds*; that column is in fact
the post-first-action observation. The grouping was therefore mislabeled.

## 2. How episodes are actually seeded

```
seed = self.config.envs.env_kwargs.seed          # the study set this to 7
if seed is None:
    seed = get_unique_seed(process_num=process_num, episode_idx=episode_idx)
random.seed(seed); np.random.seed(seed)
obs, info = env.reset(seed=seed)
```

`make_env` is called fresh for every episode, and `balrog/utils.py::get_unique_seed` derives its
value from **high-resolution wall-clock time**. Two consequences:

- With `envs.env_kwargs.seed = 7`, as the study ran, **every episode of every condition resets to
  the same seed**, so the environment instance is identical across episodes.
- With the seed left unset, episodes are **not reproducible at all**, because the fallback seed is
  time-derived. Neither setting produces a set of distinct, reproducible episodes.

## 3. Direct identity probe (through the evaluator's own reset path)

`evidence_audit/episode_identity.py` constructs the real environments, reproduces the evaluator's
`random.seed / np.random.seed / env.reset(seed=...)` sequence, and hashes a privileged full-state
identity (grid encoding, agent pose and direction, mission) alongside the language observation.
Privileged hashes are evaluator diagnostics and never enter an agent's input.

| Environment | Seed mode | Resets | Distinct full-state hashes | Distinct initial observations |
| --- | --- | --- | --- | --- |
| BabyAI `goto` | fixed at 7 (as run) | 6 | **1** | **1** |
| BabyAI `goto` | per-episode (7+i) | 6 | **6** | 6 |
| Crafter `default` | fixed at 7 (as run) | 6 | 1 (grid hash unavailable) | **1** |
| Crafter `default` | per-episode (7+i) | 6 | 1 (grid hash unavailable) | 4 |

**BabyAI:** the identical-world finding is confirmed on the full grid encoding, not on text. Each
task family contributes exactly one world, repeated for every episode of the condition. The
effective number of distinct environment configurations per condition is the number of task
families (5), and per-task episode repeats carry no additional world coverage.

**Crafter:** the initial observation is identical under the seed the study used, so the previous
claim of **8 distinct worlds is withdrawn**. The 8 groups were post-first-action observations. The
Crafter simulator does not expose a grid encoding to this probe, so we cannot certify full-state
identity, and we do not assert it: the supported statement is that initial observations are
identical under a fixed seed and that subsequent variation arises after the first action.

## 4. What repeats do and do not provide

Repeated episodes on an identical world are **not** worthless: with a stochastic policy or
stochastic transitions they estimate within-world variability. What they cannot do is broaden world
coverage, and an interval computed over them describes variability at one world, not across the
world distribution. The previous audit's phrase "the scale-up added no information" is too strong
and is replaced by: it added no **world coverage**, which is what the affected claims required.

Episode-weighted and world-weighted means answer different questions. The previous audit's Crafter
figure of 0.097 was a mean over presumed-distinct world groups; since those groups are now known
not to be distinct worlds, **that number is withdrawn** rather than presented as a corrected
version of the 0.130 episode-weighted mean. Both are reported only with their weighting stated.

## 5. Divergence diagnosis, corrected

The previous audit concluded that episode-to-world assignment followed worker completion order.
That conclusion is **not supported by the code**: `make_env` is per-episode and the seed is a fixed
constant, so worker identity does not select a world. With the schema correction in §1, the earlier
"first divergence at step 0" statement means the traces differ at the **first post-action
observation**, which is consistent with identical initial worlds plus a difference introduced by
the first executed action or by stochastic transition.

We therefore **withdraw the worker-order mechanism** and state the supported facts: initial worlds
are identical under the study's seed; traces diverge from the first recorded row; and the saved
artefacts do not record pre-action observations, prompt hashes, tokenizer revisions or per-request
decoding settings, so decoding-level variation **cannot be excluded** from these logs. Separating
transition stochasticity from decoding variation requires the instrumentation added in E3.
