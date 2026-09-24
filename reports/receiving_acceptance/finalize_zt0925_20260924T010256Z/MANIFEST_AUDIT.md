# MANIFEST_AUDIT — the original 26-file manifest and its two mismatches

Run `finalize_zt0925_20260924T010256Z`. The `zt_0925` manifest is **preserved unchanged**. Nothing here rewrites it, and
no replacement hash is offered as authentication.

## Result, exit code preserved

`evidence_audit.report_manifest` over
`reports/receiving_acceptance/receiving_acceptance_20260923T195439Z/MANIFEST.sha256`:

    {"verdict": "fail", "counts": {"match": 24, "mismatch": 2, "missing": 0},
     "restricted": "not_verified"}
    exit code 1

The nonzero exit is reported, not hidden. Outputs: `report_bytes/ORIGINAL_AUDIT.json` and the
separately labelled `report_bytes/CURRENT_BYTES.sha256` — a current-byte snapshot only, which
does **not** repair provenance.

## The two mismatches, traced to source

| File | Status |
| --- | --- |
| `PRIVACY_CLASSIFICATION.json` | mismatch |
| `RESOURCE_SUMMARY.json` | mismatch |

**Cause, established from the bytes rather than inferred.** The manifest header records
`# generated 2026-09-23T21:55:42Z`. `RESOURCE_SUMMARY.json` carries
`"generated_utc": "2026-09-23T21:56:37Z"` — **55 seconds after the manifest that lists it**.

This is a write-order defect in the `finalize.py` I used for that run. It hashed every file in
the report directory, wrote `MANIFEST.sha256`, and only then wrote `RESOURCE_SUMMARY.json` and
`PRIVACY_CLASSIFICATION.json`. Because both embed their own `generated_utc`, their recorded
hashes could never match: the manifest describes the previous invocation's copies of those two
files.

It is a self-reference bug, not evidence of tampering and not a provenance failure of any
scientific artifact. The 24 files that carry actual evidence all match.

## What was changed in response

Nothing in the old bundle. For **this** run the manifest is written **after** every other report
file, and the manifest header states that ordering. The defect therefore cannot recur here, and
the old artifact stays as historical evidence of what happened.
