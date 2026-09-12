# Offline zero-incremental-cost delivery preparation

Owner authorization: prepare this project locally for upload; do not run another
computer, use GPUs, call models, buy services, upload, commit, or access credentials.
This phase does not amend M1, rewards, source data or the scientific pilot draft.

Preplanned checks:

1. Read existing contracts/code/evidence; identify accidental execution/upload paths.
2. Add a fail-closed zero-cost contract and a non-executing backend readiness report.
3. Disable automatic hosted CI and the incomplete legacy upload execution entry.
4. Build explicit GitHub-code / HF-input / HF-run payload directories, with streaming
   hashes, immutable manifests, strict path selection and no caches/credentials.
5. Test policy tampering, unsafe paths, unexpected payloads and package corruption.
6. Verify all frozen inputs; run full offline regression and replay final saved pilot.
7. Install the actual code payload in a fresh isolated local environment, outside its
   working directory; check input-missing stops and reproduce the synthetic pilot.
8. Produce an English handoff/report and a byte-verified local upload inventory.

No new scientific matrix is planned. Tests/replay/package acceptance share a NEW
600-second preparation ledger, each command <=120 seconds, single numerical thread,
one compute child, child RSS <=1280 MiB, total target <2 GiB. Earlier ledgers are not
reset. Stream copies; do not read large input payloads into memory. Disk has >600 GiB
available; expected delivery copy ~1.3 GB. Hardware sysctl is denied; vm_stat shows
substantial reclaimable inactive pages. Do not claim a precise hardware inventory.

Outputs: reports/delivery_20260911/ for plan/logs/receipts; delivery/<unique-id>/ for
new destination-specific upload payloads. Existing files/results are not overwritten.
Success means local upload preparation, not remote delivery, verified subscription
billing, GPU support, or a completed real-model backend. Unknown remote inputs/revisions,
quota and billing remain explicit blockers. Any discovered follow-up is labeled below
or in the final report, not silently presented as a preplanned experiment.
