# Offline pilot implementation plan

Date: 2026-09-11. Owner approved the same-LLM JSON/controlled-English direction and
offline implementation/validation using synthetic inputs. Live calls, provider selection,
spending, credentials, GPU, publication and the eventual evaluation size remain unapproved.
The original representation protocol is preserved as a historical draft.

Pre-implementation checks:

1. Verify frozen bundles; retain historical files and existing implementation.
2. Build a strictly offline request adapter: common task/prior instructions, selected
   view only, complete-request parity validation, explicit no-live backend.
3. Build a conservative attempt/token/cost reservation state machine tested with fake
   accounting; do not claim provider-specific tokenization or billing support.
4. Generate the draft's 24 synthetic worlds as inspected engineering fixtures, not a
   frozen scientific test set. Fixed histories and closed-loop fake responses exercise
   different paths. Preserve invalid requests, failures, fallback, full trajectories and
   not-attempted work. Compare privileged conditional action scoring to exhaustive cases.
5. Independently reconstruct requests/actions/metrics and trajectories; reject rehashed
   semantic tampering. Test input/config corruption and incomplete authorization gates.
6. Run targeted/full CPU tests and a copied-checkout isolated import/run/replay check from
   an unrelated working directory. No claim of another machine, Linux or remote access.
7. Document actual commands, output IDs, resource use, failures and remaining live gates.

Output: new `outputs/runs/<id>_pilot_offline_<uuid>/` bundles; this report directory for
resource/test/verification receipts. Do not touch the night experiment ledger or reports.
No new empirical data or clinical mechanisms. Existing synthetic affine family is an
explicit model-conditional engineering input, hash-locked before use.

Resource estimate: <2,000 simulated steps per dry run, small exact DPs with horizon 12,
24 worlds and 9 candidates; expected seconds, not a large training/evaluation workload.
Allow <=600 seconds cumulative supervised CPU checks, <=120 seconds per check by default
(hard maximum 600), one compute child, single-thread numerical libraries. Child peak RSS
limit 1,280 MiB with 256 MiB reserved for supervisor and packaging children; never exceed
the owner's 2 GiB total ceiling. No intentional wait or quota bypass. Check failures and
reproductions count against the same ledger. CPU implementation/docs time is not compute.
Initial macOS `sysctl` hardware query was sandbox-denied; `vm_stat` succeeded and showed
substantial inactive memory. Keep workloads small and stop on measured memory pressure.

Success means software contracts hold, not that an LLM understands language. Any parity,
scoring, failure-denominator, replay or privacy failure blocks live-readiness claims.
Discoveries/changes after this plan must be recorded as implementation findings, not
rewritten into preplanned scientific hypotheses. No model adapter can become live merely
by filling configuration fields; it must remain explicitly unavailable this phase.
