# PLAN — as executed

Run `completion_20260921T035501Z`, against `PROMPT_RESEARCH_COMPLETION.md` (`research_completion_v1`).
Written before execution and annotated with what actually happened; deviations are marked.

## Governing constraints

- Execute to completion. No compute, token or episode ceiling.
- **Zero monetary cost is mandatory.** No purchase, paid API, cloud rental or subscription overage.
- Fresh paired measurement is explicitly in scope where it is needed to resolve a defect.
- Publishing the prompt is authorized; publishing results is not.

## Order of work, and why

1. **Statistics first (S1, S2, S4).** Every downstream number depends on them, so fixing them later
   would mean recomputing everything twice.
2. **Establish episode identity from artifacts (E1).** Until we know what an episode *is*, no
   public-environment claim can be evaluated. *Deviation:* this overturned two of our own prior
   claims (8 Crafter worlds; worker-order assignment), both withdrawn.
3. **Correct the divergence diagnosis (E2) by replay, not by reading logs.** The trajectory CSV
   records observations after the step, so it cannot time a divergence.
4. **Gate, then measure (§3, §6).** Record cost evidence and pass a fail-closed release gate before
   submitting any GPU job; if free status could not be established, complete the CPU/code/paper work
   and report the GPU branch blocked. *Outcome:* granted; four GPU jobs, ~10 minutes each.
5. **Re-run the affected comparisons paired (E3, §6).** Per-episode seeds, paired assignment,
   instrumented expert exceptions. Preregister the design before looking at any outcome.
6. **Harden the guards and the asset generators (§7).**
7. **Revise the manuscript and compile it (§8).** Visual QA page by page.
8. **Deliverables (§9).**

## Preregistered measurement

Frozen in `PREREGISTRATION.md` before any fresh output existed. Primary endpoint: paired difference
in mean progression between the expert and benchmark fallbacks, within world identity, per model.
Paired bootstrap over world identities, 2,000 replicates, seed 20260920. **One pass; no extension
conditional on the outcome; a null result is an acceptable answer.**

*Amendment 1 (pre-outcome):* episodes per task 16 → 32, and Crafter added, after the historical
ledger showed a three-policy run costs about nine minutes. Recorded before submission, on
feasibility grounds, not in response to any result.

## Stopping rules

- Measurement: one pass at the preregistered size. Repeat generation only to estimate within-world
  variability, labelled as a separate factor. *Executed:* one pass; the expert floor was
  additionally run twice to test reproducibility, reported as such.
- Any claim that cannot be supported by the evidence is withdrawn rather than weakened.
- A defect discovered mid-flight is reported even when it complicates the story. *Executed:* the
  87.4% expert-fallback failure rate.

## What would have made this fail

- Cost evidence insufficient → CPU/code/paper only, GPU branch reported blocked. (Did not occur.)
- Seeding not verifiable against the environment → the pairing claim would be unsupported and the
  re-measurement worthless. (Verified: 4 checks, including rebuilding each world from its recorded
  seed.)
- Headline claims not surviving correct pairing → they would have been withdrawn, and the paper
  would say so. (They survived.)
