# Receipt-size and figure-layout follow-up

Local base: `zt_0927` / `7ce37b054efcb403439a1ff5981941aa8416f2ad`.
Current task is local, free and offline; no commit/push, HF transfer, GPU/model run,
paid service or change to frozen evidence/estimators. Earlier publication grants
were scoped to earlier bundles. Receiving work is
[PROMPT_RECEIPT_FINISH_ZT0927.md](../PROMPT_RECEIPT_FINISH_ZT0927.md) when assigned.

## Actual scope

Read [received evidence qualifications](../reports/local_receipt_delivery_zt0927/RECEIVED_EVIDENCE_REVIEW.md).
The latest producer reports paper_v3 progress and 579/19/2 tests, but primary private
materials are absent here. Local tests/preview do not accept those empirical results.
The original report files, old manifests, historical paper and old plotting generator
remain unchanged. This supplement supersedes old tool-limit descriptions, not evidence.

## Large role receipts without relaxing controls

`evidence_audit.evidence_bundle` now uses:

| Input | Limit |
| --- | --- |
| Selection JSON and bundle manifest | unchanged **8 MiB** |
| Required evidence-role JSON files | **16 MiB**, formerly 8 MiB |
| JSON nesting | explicitly **128 levels** |
| Whole bundle | unchanged **20,000 files / 2 GiB listed bytes** |

Reason: the actual reported aggregate receipt is 9,785,830 bytes and contains
per-input hashes. The 16 MiB limit accommodates it without removing evidence. There
is no arbitrary command-line override, splitting, truncation or semantic shortcut.
Both stat size and bytes actually read are bounded. Duplicate keys, nonfinite numbers
(including exponent overflow), malformed/deep JSON and credential-shaped content fail.
Use the existing <=600-second, sampled <=2 GiB, single-thread supervisor; byte limits
alone do not cap JSON object memory. Real private receipts must still pass locally.

The manifest records limits and `declared_only_not_runtime_authentication`. Producer
fields are declarations, not facts certified by the packaging tool. An honest basis
sentence may mention an unknown limitation; an entire placeholder field still fails.
Do not infer a historical runtime from today's packaging HEAD or from a Git archive.

Two inert evidence types are now permitted by explicit role:

- `.bbl` only as `paper_source`, to preserve the compiled bibliography source;
- `.py` only as `other_evidence`, e.g. the retained finalizer for source inspection.

Neither is executed. Archives/executables remain rejected by the minimal inventory.
Keep the retained source archive as a separately scoped publication candidate, with
its digest; do not rename it or unpack it merely to evade this inventory's restrictions.
When selecting a directory with unsupported build byproducts, select the needed
allowed files explicitly; preserve originals. Minimal inventory is not a full-study
delivery or privacy audit, and a failed receipt remains failed even if its bytes match.

## Run the unchanged genuine bundle, not the diagnostic substitution

Use the isolated CPython 3.12.14 setup in [REPLAY_HANDOFF_ZT0925.md](REPLAY_HANDOFF_ZT0925.md)
with unchanged `uv.lock`. Set variables to existing authorized paths, never tokens.
`EVIDENCE_ROOT` must not contain the following output directory; otherwise choose
another authorized private output root. Each attempt requires new output names.

```sh
.venv-replay312/bin/python -m evidence_audit.local_check --out outputs/receipt_delivery/package_checks_01 --label genuine_inventory --timeout 600 -- .venv-replay312/bin/python -m evidence_audit.evidence_bundle build --root "$EVIDENCE_ROOT" --selection "$GENUINE_SELECTION" --out outputs/receipt_delivery/genuine_manifest_01.json
.venv-replay312/bin/python -m evidence_audit.local_check --out outputs/receipt_delivery/package_checks_01 --label genuine_validation --timeout 600 -- .venv-replay312/bin/python -m evidence_audit.evidence_bundle validate --root "$EVIDENCE_ROOT" --manifest "$GENUINE_MANIFEST" --expected-manifest-sha256 "$TRUSTED_MANIFEST_SHA256" --out outputs/receipt_delivery/genuine_validation_01.json
```

No input is copied or uploaded by these commands. Validate against an independently
trusted owner-approved record, not merely the digest asserted by the same payload.
A hash computed locally can support a labeled self-consistency diagnostic, not
independent transfer acceptance. Approval to publish an anchor or artifacts is still
separate. Missing trust does not prevent all other local checks.

## New default-swap layout route

The standalone new generator leaves `harness_attr.figures` and `paper2` untouched.
It replaces endpoint labels with an external nine-entry legend and distinct colours,
markers and line styles. It copies the exact historical `measured_regret * 1000`
coordinates; it does not compute a new estimator. Missing/duplicate/unplanned model
rows, nonfinite or nonpositive values fail instead of silently dropping data or adding
an epsilon. The source must have nine models x four defaults in direct/JSON conditions.

```sh
.venv-replay312/bin/python scripts/replay_evidence.py --tool figure-layout --report-dir "$ACCEPTED_CLOSED_REPORT" --out-dir outputs/receipt_delivery/real_figure_01
```

The report directory must contain the real `closed_loop_summary.csv`. Confirm its
hash against an independently accepted aggregate receipt **before** manuscript use.
The command generates a candidate PDF/PNG, records input/output/generator hashes and
all plotted coordinates, and explicitly does **not** certify raw-to-summary or
manuscript acceptance. The launcher adds this helper's `harness_attr` source hashes
to its environment inventory. Exact interpreter/policy/resource gates remain enforced.

Integrate only the real candidate into a NEW manuscript. Preserve source/PDF versions,
check the unchanged numeric series and caption, compile and visually inspect **all**
pages. Do not run the old all-figures generator merely to regenerate one candidate.
The standalone synthetic preview has been rendered and inspected under the PDF skill's
render-and-review workflow; no actual empirical paper has been visually accepted here.

## Evidence and storage

For each claimed rerun, retain the current command, receipt path, run identity/time,
input/producer-code/environment hashes and resource record. If a receipt was reused,
label it carried forward; identical quoted timing is not proof of a new run. Keep
the historical paper failures and report-manifest mismatches, with their real reasons.
Do not describe wrapper-required skips as missing patient data.

Local reports are `reports/local_receipt_delivery_zt0927/`; synthetic/private staging
is `outputs/receipt_delivery/`. Nothing is uploaded this phase. After separate
authorization, sanitized code/reports go to private GitHub
`ywen0511/adaptive-rehab-agent-benchmark`, restricted source/PDF/receipts/traces to
private HF `adaptive-rehab-research/adaptive-rehab-runs`, and frozen inputs remain
versioned in `adaptive-rehab-research/adaptive-rehab-inputs`. Never upload whole
environments, broad parent directories or diagnostic substitutions as real evidence.
