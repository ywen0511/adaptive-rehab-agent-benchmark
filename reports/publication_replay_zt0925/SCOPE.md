# Authorized private branch publication

The owner explicitly requested pushing the completed local replay-handoff bundle
to `fix/replay_handoff_zt0925` in the existing private GitHub repository
`ywen0511/adaptive-rehab-agent-benchmark`. No merge, force-push, HF upload,
permission change, GPU/model execution, hosted CI or future result upload is
authorized by this request. Existing CLI authentication is used without exposing
or copying credentials. Remote privacy was checked before publication.

The local acceptance phase is documented in
`reports/local_final_checks_zt0925/FINAL_REPORT.md`: isolated copied installation,
520 passing/53 skipped offline tests and the separate final import-order check.
Before this publication note, every file in the final reviewed-file inventory
matched its recorded SHA-256. Only README/AGENTS routing notes and this separate
publication note were then added; scientific implementation and tests are unchanged.

Earlier manifests, source snapshots, failure logs and no-publication statements
remain intact. Those statements describe the earlier local phases. In particular,
new routing notes change the current README/AGENTS bytes without retroactively
rewriting historical review hashes. Restricted artifacts and the new empirical
manuscript remain absent from this code-only publication.

This file records authority and scope, not proof of a successful remote push.
The final commit and remote branch equality must be checked after the Git operation.
The receiving entry point is `PROMPT_FINALIZE_DELIVERY_ZT0925.md`.
