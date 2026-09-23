# STATISTICAL_SPECIFICATION — what the intervals estimate, and what the current ones do

Run `closure_20260923T014046Z`. **Frozen before any new floor replicate was inspected.**

## 1. The defect in the reviewed estimator

`endpoints_v2.py::paired` at commit `0792558`:

```
point   = mean_worlds( mean_over_2_replicates(model) ) − mean_worlds(floor)
draw[d] = mean over resampled worlds of ( ONE randomly chosen replicate − floor )
```

The centre and the spread describe different quantities. The point estimate uses the **average of
two runs**, whose sampling variance is roughly half that of a single run; the bootstrap draws a
**single** replicate per world, so its spread is that of a one-run quantity. The interval is
therefore **wider than the estimand it is centred on** — conservative for "the mean of the two
observed runs", but not a correct interval for anything in particular.

Separately, and more seriously, **the floor enters as one value per world with no replication**, so
floor/environment variation is implicitly treated as exactly zero. On BabyAI that happens to be
true. On Crafter it is not, and that is where the sole marginal claim sits.

## 2. The estimand, stated

**Target:** the difference in **expected progression** between the model system and the floor
system, on the population of worlds the seed base defines, where the expectation is taken over
(a) worlds and (b) run-level generation randomness — the quantity "what would this system score, on
average, on a fresh world with a fresh run".

*Not* the mean of the two runs we happened to observe (that is a descriptive summary of this
sample), and *not* prediction for a single future run (which would need an extra within-run
variance term and a wider interval). Declared here because these three differ by exactly the
factor the reviewed estimator confused.

**Weighting:** BabyAI keeps the fixed, equally weighted five-task mixture; worlds are resampled
stratified within task. Crafter has one task, so no stratification applies.

## 3. Variance components

| Component | Identified by this design? |
| --- | --- |
| Between-world (model) | yes — 160 / 128 worlds |
| Within-world, between-run (model generation) | yes — 2 same-world replicates per condition |
| Between-world (floor) | yes — floor runs on the same worlds |
| Within-world, between-run (floor / environment) | **BabyAI: yes, and it is zero** (two independent submissions agreed on 160/160 worlds). **Crafter: not identified** — only one floor realisation exists, and Crafter is known to vary within a world |
| Between-patient | not applicable to the public environments |

## 4. Procedure

Two-stage nonparametric bootstrap matching the estimator's own structure:

1. resample worlds with replacement, stratified within task where a task mixture is fixed;
2. within each resampled world, resample the model's replicates **with replacement** and average
   them — the same functional form as the point estimate, so centre and spread agree;
3. where floor replicates exist, resample them the same way; where only one exists, the floor is
   held fixed and the resulting interval is reported as **conditional on that floor realisation**.

2,000 draws, seed 20260920, percentile interval.

**Limitations of two replicates.** Two runs give an unbiased but very imprecise estimate of the
within-world variance (1 degree of freedom). The interval is honest about world sampling; its
treatment of generation variance is noisy, and no amount of resampling fixes that.

## 5. Prespecified additional replication

The Crafter floor is the one unidentified component that bears on a retained claim
(Qwen3.5-9B below the random-valid floor). It is a **null-agent, CPU-only** measurement: no model,
no GPU, no charge.

**Frozen decision, before inspecting any of it:** run **4 additional Crafter random-valid floor
replicates at 128 episodes** on the same worlds, giving **5 realisations**. Then recompute the
Crafter contrast with floor replicates resampled alongside model replicates.

Stopping rule: one pass at 4 replicates. **No extension if the interval is unfavourable.** If the
widened interval covers zero, the Crafter claim is narrowed to "no detected difference" and the
paper says so. BabyAI needs no additional floor replication because its floor variance is already
measured and is zero.

## 6. Reporting

Estimates, intervals, world and replicate counts, missingness and task strata — not only a
detected/not-detected flag. Primary endpoints are the two floor contrasts declared in
`PREREGISTRATION_v2.md`; everything else here is **retrospective reanalysis of saved data** and is
labelled as such. An interval covering zero means no detected difference at this precision; it is
not equivalence, and no equivalence margin is prespecified.
