# PLAN — as executed

Run `validation_20260921T232827Z` against `PROMPT_FINAL_VALIDATION_20260921.md`.

## Order, and why

1. **Verify the two alleged defects in code and data before anything else** (Gates R and D). Both
   were specific enough to confirm or refute directly, and both turned out to be real — `_rng` read
   an attribute nothing assigned, and Qwen executed zero substitutions in all three conditions.
2. **Gate Z before any dispatch.** The prompt makes this a precondition. Correcting the standard
   first meant the answer was allowed to be "blocked", which it was.
3. **Fix, then re-measure only what CPU allows.** Floors re-ran; model conditions could not.
4. **Gate E replay**, which is where the Crafter pairing failure surfaced — found by building the
   replay the previous phase had skipped, not by re-reading logs.
5. **Gate M**: correct the theory and the manuscript to match what the evidence now supports.
6. Deliverables.

## Decisions frozen before looking at outcomes

- Gate Z's evidence standard was written before running the release request, so a denial could not
  be argued away afterwards.
- The Crafter replay checks were specified before running; when two failed they were kept failing
  and diagnosed, not relaxed.
- Uncertainty treatment (task-stratified worlds, replicate resampling) was chosen from the design —
  a fixed equally weighted five-task mixture, with nominally identical replicates available — not
  from whether it helped a result. It made the Crafter claim fail and left BabyAI standing.

## Stopping rules honoured

- No re-running until a result agreed. Each condition ran once; the one repeated condition (expert
  floor) was repeated to test reproducibility and both runs are reported.
- A failing negative control (pre-fix planner) was left failing rather than revived.
- Claims that could not be re-measured were withdrawn or narrowed with the blocker named, not left
  standing on superseded evidence.
- `complete` was not used: Gate T is unstarted and Gate Z is blocked, so the outcome is
  `partial_with_blockers`.

## What would have changed the plan

Had Gate Z passed, the blocked re-measurements would have run before the manuscript was rewritten,
and the Crafter section would have been replaced rather than withdrawn.
