# INVENTORY_AND_PROVENANCE — artifacts and producer version

Run `artifact_zt0926_20260924T034420Z`. All 18 restricted references from `zt_0926`'s
`DELIVERY_INVENTORY.json` are reconciled with actual files or trees.

## 18 restricted references

**18 present, 0 missing.** Receipt: `RESTRICTED_RECONCILIATION.json` (per-reference SHA-256 for
files, order-independent tree digest, file count and byte count for directories).

Two are **excluded from any delivery** — `.venv-inspect` and `.venv-wrong311` are virtual
environments, exactly the entries the gap review flagged. They exist, they are inventoried, and
they are not payload. The remaining 16 are restricted evidence destined for the private HF runs
repository, never GitHub.

## The old manifest result is preserved

`24 match / 2 mismatch / 0 missing`, exit code 1, unchanged. Today's hashes are **not** relabelled
as original authentication.

## The write-order explanation is now independently traced, not merely reported

The gap review correctly said the causal source-code trace was not established, because the old
finalizer had not been provided. **It is retained**, and is included here:
`old_finalize_zt0925.py`, sha256 `72de5641a8b245cf62bb2d7ab07784cb8e156f29b03ea3309ce709d8639a0d05`.

Reading it settles the question from source:

| Line | Statement |
| ---: | --- |
| 33–34 | iterate the report directory, hashing every file except `MANIFEST.sha256` |
| 50 | write `MANIFEST.sha256` |
| **69** | write `RESOURCE_SUMMARY.json` |
| **71** | write `PRIVACY_CLASSIFICATION.json` |

Both mismatching files are written **after** the manifest that lists them, and both embed their own
`generated_utc`. The timestamp evidence agrees: manifest header `21:55:42Z`, resource summary
`21:56:37Z`. This is a self-reference defect in the packaging script, not tampering and not a
provenance failure of any scientific artifact.

## Producer provenance, recovered from contemporaneous evidence

The received inventory left `head`, `branch` and `dirty` empty. The cause is mundane and
verifiable: that run executed on a compute node with **no `git` executable**, so the packaging
script's `git` calls failed. Those fields were not silently filled from today's checkout.

Recovered from immutable git evidence instead:

| Field | Value | How established |
| --- | --- | --- |
| `commit` | `551d7da7a353f016b05092fbf752c777315b9aa4` | parent pointer of `4cb3b315…`, the commit that contains exactly the run's twelve report files |
| `branch` | `finalize_zt0925_wt` | recorded by that run's own report, consistent with the commit |
| `dirty` | `true` | untracked new report outputs were present |
| producing **code** | git tree `2f906d2d14c8eb20195a1ed574eb42aec3e6622b` | `git diff 551d7da 4cb3b315` shows **no tracked change outside `reports/`**, so the code itself was clean |
| `code_snapshot_sha256` | `12afa95188378d5bcf841a7bbb00a9b0e930330e15441f372628b138474bfffe` | SHA-256 of `producing_code_551d7da.tar`, a retained `git archive` of that commit, reproduced byte-identically on two invocations |

The packaging checkout is recorded **separately** by the tool as
`commit d86c1ca…, branch artifact_zt0926_wt, role: packager checkout only, not retrospective
producer provenance`. It does not fill the historical fields.

## Minimal evidence inventory — one genuine blocker

| Attempt | Result |
| --- | --- |
| 1 | failed — output inside a selected source artifact |
| 2 | failed — `Producer branch and provenance basis must be explicit` (my basis text contained an unknown-marker token) |
| 3 | failed — `Unsupported artifact type` (`.py` and `.bbl` are outside the allowed suffix set) |
| 4 | **failed — `JSON control file exceeds 8 MiB`** |
| diagnostic | **succeeded**, with only the aggregate role swapped for a small receipt: 52 files, 0 excluded, `local_inventory_not_semantic_acceptance` |

Every failed attempt is preserved. The remaining blocker is precise and singular: the real
`aggregate_acceptance.json` is **9,785,830 bytes**, above the tool's 8 MiB control-file ceiling,
because it inventories a SHA-256 for every panel input. Its bulk is legitimate evidence.

**I did not split, truncate or strip the receipt to fit.** Doing so would evade a stated limit and
silently reduce evidence. The minimal-bundle design needs either a larger control-file ceiling for
role receipts, or a separately scoped delivery for the aggregate receipt — an owner design
decision, not something to route around here.

The validate path was exercised as a clearly-labelled **self-consistency diagnostic** only
(`listed_bytes_verified_not_semantic_acceptance`), using the manifest's own digest. That is
**not** trusted validation: no separately trusted owner-approved transfer record exists, so the
real `--expected-manifest-sha256` input is unavailable and that step remains blocked.
