# BLOCKERS — validation_20260921T232827Z

> **Superseded in part.** Items 1, 2 and 5 are resolved; see `STATUS_CURRENT.md` for the current
> position. This file is kept as written so the pre-Gate-Z state stays on record.

This supersedes the status recorded in `reports/research_completion/completion_20260921T035501Z/`,
which is left unedited. Where the two disagree, this file is current.

## 1. Gate Z — no applicable zero-charge authority (BLOCKING, needs a human)

The release gate refused all four GPU requests (`GATE_Z_RELEASES.json`). It now requires a positive,
applicable statement of no charge: an allocation/account policy covering this account and queue, an
administrative statement from the operators, or an allocation-specific confirmation from the
responsible human — with source, date, scope and coverage, and no more than a year old.

We hold none. The previous phase's evidence — no chargeback fields exposed, no external paid API,
prior jobs ran here — is explicitly insufficient and each form is refused by name.

**This does not assert past jobs were charged.** It asserts we cannot establish they were not.

**Blocked by this:** re-running the model conditions on the corrected fallback RNG (Gate R11); any
corrected Crafter model-versus-floor measurement; the prospective same-condition replicate that
would identify the cause of live-pipeline nondeterminism (Gate D7).

*To unblock:* record the authority under `reports/research_validation/<run>/`, attach it as the
`authority` field of the cost evidence, and re-run `evidence_audit/request_release.py`.

## 2. Gate T — raw repair and closed-loop replay NOT STARTED (open work, not blocked)

Nothing external prevents this; it was not reached. Specifically outstanding: reparsing saved repair
requests/replies and reconciling expected against actual dispatches; replaying closed-loop episodes
from verified initial inputs with independent recomputation of budgets, rewards and regret; and
upgrading tamper rejection to validate against trusted raw journals rather than internal consistency
between editable summaries.

The prior phase's `evidence_audit/replay.py` covers first-action replay only. **Counting 2,730
repair requests is not replay, and this run does not claim otherwise.**

## 3. Crafter evidence is withdrawn, not replaced (scientific gap)

Crafter conditions never shared worlds, and Crafter trajectories do not reproduce even when
correctly seeded. The floors are re-measured on the corrected harness and reported as unpaired
means; no model-versus-floor comparison exists. Replacing it needs GPU (blocked by #1) and would
still face the environment's irreproducibility, which is a property of Crafter that we report rather
than work around.

## 4. Why the live pipeline is nondeterministic — NOT IDENTIFIABLE from preserved evidence

Raw requests, responses and batch composition were never saved. Divergence at the first action under
greedy decoding is consistent with batching changing floating-point reduction order, but nothing we
hold evidences that. Recorded as an open uncertainty, in neither direction.

## 5. Publication of this run's results — RESOLVED 2026-09-22

The prompt states that the previous branch's publication approval is not automatically a new one.
Nothing from this run has been committed or pushed. Local delivery is complete and the tree is
upload-ready; the allowlist is the contents of `reports/research_validation/<run>/`, the code under
`evidence_audit/` and `harness_attr/`, and `paper2/`. Raw episode records under `outputs/` stay
gitignored and on the cluster.

## 6. Open manuscript item: generated-token settings (M10)

Some source text states 160 generated tokens while the public preregistration states 512. The
executed public jobs used `max_tokens=512`. The older nine-model panels were run under their own
settings and have not been re-run; they are presented with their own captions, but a per-experiment
settings table has not been added. Until it is, treat cross-panel comparisons of those numbers as
unreconciled.
