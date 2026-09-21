# METRIC_SPEC — estimands, denominators, weighting, sources and missingness

Run `audit_20260920_20260921T022720Z`. Supersedes the informal definitions in the reviewed
manuscript. Units throughout are simulated reps/s of conditional regret unless stated; tables
report absolute effects before any ratio.

## 1. Primitives

For a decision record `r` in the fixed panel, with state `s_r` (including visit index and remaining
horizon) and the exact E1 dynamic-programming oracle:

- `L(s, a) = V*(s) - Q*(s, a) >= 0`, with `L(s, a*) = 0`. **Requires action values**, not logs plus
  an executable default. Available for E1 only; public-environment returns do not supply it.
- `valid_{i,r} ∈ {0,1}` — the first action of model `i` parsed to a feasible action.
- `L^model_{i,r}` — defined only when `valid_{i,r} = 1`; otherwise **NA**, never 0.
- `L^def_{d,r}` — loss of implemented default policy `d` at `s_r`. Independent of the model.

## 2. The estimands, kept separate

| Name | Definition | Conditioning | Comparable across models? |
| --- | --- | --- | --- |
| `v_i` | `mean_r valid_{i,r}` | panel | yes |
| `valid_only_regret_i` | `mean{ L^model_{i,r} : valid_{i,r}=1 }` | **model-selected subset** | **no, not without coverage** |
| `fallback_on_invalid_regret_{i,d}` | `mean{ L^def_{d,r} : valid_{i,r}=0 }` | model-selected complement | no |
| `default_all_states_regret_d` | `mean_r L^def_{d,r}` | full panel | yes |
| `measured_regret_{i,d}` | `mean_r [ valid·L^model + (1-valid)·L^def_d ]` | full panel | yes |
| `null_agent_episode_return` | return of a complete default-only rollout | **different state distribution** | not comparable to the above |

Unconditional contributions are computed as **sums over records**, never as `v * NaN`:
`E[1_valid L^model] + E[1_invalid L^def] = measured_regret`. At `v=0` or `v=1` the corresponding
conditional mean is reported as `NA` with its count; a fully invalid model receives **no**
valid-only score and **no** rank on that statistic.

`default_all_states_regret` and `fallback_on_invalid_regret` are **not interchangeable**, and
neither is interchangeable with `null_agent_episode_return`. A zero null-agent return does not show
that a fallback never helps a particular model on that model's own failure states.

## 3. Repair

With repair the executed action has **three** mutually exclusive sources: `model_first`,
`repair`, `terminal_fallback`. The two-source identity of §2 does **not** apply. Attempts and
decisions are counted separately; first validity, repaired validity and terminal fallback are
reported as distinct rates with their own denominators. Missing or failed records remain in the
completion and failure denominators and are never silently dropped.

## 4. Denominators

- Fixed panel: **64 records from 16 patient clusters**, 4 visits per patient.
- Closed-loop panel: **32 patients**.
- `fixed_records.restricted.csv` has 82,944 rows = 9 models x 3 conditions x 3 protocols x
  4 defaults x 64 records x 2 agents x 2 views. Of these, the **distinct first model calls** are
  9 x 3 x 2 x 2 x 64 = **20,736**; the default and protocol axes are **counterfactual rescoring of
  the same stored outputs**, not additional measurements. Reporting 82,944 as "scored decisions"
  overstates the independent evidence and is withdrawn.
- A row of `rank_flip_observed.csv` is one (condition, agent, view, model pair, default pair)
  contrast: 12 cells x 6 default pairs x 36 model pairs = 2,592. **Rows overlap in models, records
  and patients and are not independent replications.**

## 5. Uncertainty

Paired cluster bootstrap over patients, seed 20260920, 2,000 replicates. A patient's visits are
resampled together and every model, interface, default and record for that patient moves with it,
preserving the pairing that makes a contrast meaningful. Aggregate means are never bootstrapped as
if their rows were patients. Replicates in which a conditional mean is undefined are counted and
excluded, not imputed.

Rank agreement uses **Kendall tau-b** (tie-aware). Differences between two agreement statistics are
bootstrapped with the model alignment preserved; the effective model count and the number of
excluded models are reported with every value.

## 6. Tie handling

Primary numerical tie tolerance `1e-10` on raw loss; sensitivity reported at `1e-8` and `1e-6`.
A contrast in which either gap is within tolerance is recorded as a tie, not a flip.

## 7. What these metrics cannot identify

- `valid_only_regret` cannot identify a model's ability on the records where it produced nothing
  parseable. It is a conditional diagnostic, not an estimate of intrinsic ability.
- Fixed-output invariance of `valid_only_regret` to the default is an **implementation property**
  (the same stored outputs are rescored), not evidence of unbiasedness or of fair ranking.
- The enum-constrained interface is a **different interface**, not ground truth for the
  unconstrained policy; agreement with it is reported as cross-interface agreement only.
- Closed-loop state distributions change with the default, so no fixed-panel invariance carries
  over to closed-loop rankings.
