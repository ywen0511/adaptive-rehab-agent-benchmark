# BLOCKERS

Run `completion_20260921T035501Z`. Open items only; everything else in the prompt was executed.

## 1. Publication of results is not authorized (BLOCKING — needs the owner)

`PROMPT_RESEARCH_COMPLETION.md` authorizes publishing *the prompt itself*. It explicitly does not
authorize pushing results: "result pushes need separately applicable authorization."

**Nothing has been committed or pushed.** All outputs are on the cluster under
`reports/research_completion/completion_20260921T035501Z/` and `paper2/`. A previous phase was
pushed to branch `zt_0920` on the owner's instruction; no equivalent instruction covers this phase.

*To unblock:* the owner says where this should go (branch name, account). The work is complete and
ready.

## 2. The manuscript retracts three claims (NOT blocking, but needs a human decision)

The revised paper now contains an explicit retraction of a run-hygiene claim and withdraws two
factual statements. These are correct and evidenced, but they are the kind of change an author
should see before submission rather than inherit:

- live-environment planning did **not** corrupt the verifier (withdrawn);
- the "8 distinct Crafter worlds" figure was an artefact of post-action observation text (withdrawn);
- the worker-completion-order mechanism does not exist (withdrawn).

Additionally the expert fallback is now described as failing 87.4% of the time, which changes how
the "privileged expert floor" should be read. The conclusions are unchanged; the mechanism is not.

## 3. Institutional cost accounting cannot be verified from inside the cluster (ACCEPTED)

No chargeback field is exposed to this account, no external paid service is in the execution path,
no cloud resource is rented, and no weights are downloaded — so no *external* monetary charge can
arise. Whether the institution books an internal cost for GPU hours is outside what any in-cluster
command can establish. Recorded in `GPU_COST_EVIDENCE.md` rather than assumed away. Prior phases ran
on this same allocation under owner authorization with the identical cost model.

## 4. Check C's negative control does not fire (ACCEPTED, documented)

`ENV_REPLAY.md` check C — that invoking the expert planner is a no-op on the live environment —
passes on 40/40 worlds. Its negative control (check D) does not reproduce any effect from the
pre-fix code path, so C has no *demonstrated* power against that specific failure mode. C therefore
supports "no leakage was observed", not "leakage would have been caught". Stated as such in the
report and in the manuscript's reproducibility section.

## Not blockers

- **PDF build.** Previously blocked (conda texlive-core ships no macro packages). Resolved: TeX Live
  2025 installed from a free academic mirror; `paper2/main.pdf` builds at 35 pages with no errors.
- **Compute.** No ceiling was in force and none was approached. 27 GPUs were free on the allocation;
  six short jobs were used and released. No GPU is held.
