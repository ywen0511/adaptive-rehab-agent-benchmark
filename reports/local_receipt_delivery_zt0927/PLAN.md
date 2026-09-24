# Local receipt / figure follow-up plan

Base: `zt_0927`, `7ce37b054efcb403439a1ff5981941aa8416f2ad`.
Branch: `fix/receipt_delivery_zt0927`. Authorized local free CPU/code/document work
only. No model, GPU, paid service, commit/push/HF transfer or credential changes.

Prospective checks:
1. Separate the 8 MiB selection/manifest control limit from a 16 MiB evidence-role
   JSON limit. Reason: the producer reports a genuine 9,785,830-byte aggregate
   receipt. Test that exact size, 16 MiB boundary, oversized rejection, strict JSON,
   credential patterns, build/validate roundtrip and unchanged control-file limit.
   Keep total bundle 2 GiB / 20,000 files; no arbitrary command-line limit override.
2. Permit `.bbl` manuscript resources and `.py` audit-source evidence only under
   their explicit roles as inert bytes, never execute/unpack them. Preserve archive
   rejection. Fix placeholder detection so an honest limitation sentence is not
   rejected just for containing 'unknown'. Declared provenance is not authentication.
3. Repair the available default-swap plot generator's overlapping endpoint labels
   using an external legend and distinguishable line styles. Preserve all plotted
   coordinates/units/series. Test with nine converging synthetic series, including
   plot-artist data equality and legend layout; render a clearly synthetic preview.
   Do not overwrite historical paper assets. Real manuscript figure integration and
   all-page review remain blocked on actual private files.
4. Re-audit new reports; distinguish reruns from carried-forward receipts and Git
   commit snapshots from runtime provenance. Correct receiving instructions without
   rewriting received reports, declared results, scientific estimators or policy.
5. Full offline regression, copied-checkout/isolated-environment verification,
   protected-file/privacy/link checks, English handoff and final report.

Setup: exact existing CPython 3.12.14, new isolated venv, cached locked dependencies.
Default one numerical thread, <=600 seconds/job, sampled process-tree RSS <=2 GiB,
<=1,200 seconds cumulative supervised work this local phase; check existing ledger
before new jobs. This is a new purposeful local check budget, not a reset of any
earlier experiment ledger. About 573 GiB free disk; expect <5 minutes computation.
Outputs: this report directory; synthetic/private staging under ignored
`outputs/receipt_delivery/`. Keep previous sources, results, lock, remotes, simulator,
reference manifests and paper2 unchanged. Exploratory additions will be labeled.
