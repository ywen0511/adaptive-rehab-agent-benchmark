# Zero-incremental-cost local delivery preparation

Date: 2026-09-11. **Local upload preparation completed; remote delivery NOT completed.**
This phase prepares a coding-agent project, not a plug-and-play real-model experiment.
No scientific model/reward/data/split was changed. No real model, GPU, paid service,
credential access, remote machine, upload, Git commit/push or permission change was used.

## What is ready

- English execution-first handoff: `docs/ZERO_COST_HANDOFF.md`, README navigation,
  AGENTS.md and CLAUDE.md share one strict zero-incremental-cost contract.
- Exact typed execution-policy validation and a read-only readiness report. Live model
  calls/GPU/upload operations remain locked; changing configuration cannot enable them.
- Automatic push/PR hosted CI removed. Manual CI requires an explicitly approved
  no-charge self-hosted runner; it does not run merely by uploading this repository.
- The incomplete legacy upload execution option now stops before optional SDK import
  or credential lookup. No paid API or automatic-credit fallback was added.
- Allowlisted destination-specific upload preparation, streaming copy/hash verification,
  private destination checks, symlink/path/oversize/free-disk guards, suspicious secret
  pattern checks on code files, and preservation of original input manifests.
- Separate GitHub code, private HF inputs and private HF runs directories. Local caches,
  venvs, inactive MAL and duplicate handoff copies are excluded; nothing was deleted.
- Restricted input/run dataset cards and ordered future upload/revision/hash instructions.
  No newly trained checkpoint exists, so no model-repository payload is needed.

The original project had ~1.01 GB scientific inputs mixed with local outputs/caches.
Uploading that entire working directory would be inappropriate. Preventive Git exclusions
are now installed while all original local bytes remain. This changes the old exclusion
sequence, not the requirement for a separately verified private remote input revision.

## Verification performed

| Check | Result / retained evidence |
| --- | --- |
| Full supervised CPU regression | **187 passed, no skips**, `tests_88e9a8a5bb1346e59496c667ce85c1b5.log` |
| Static checks | Ruff passed; all 45 active Python/test/script files formatted |
| Frozen v5 inputs | 624 files, 961,668,502 bytes verified, original manifest unchanged |
| Supplemental inputs | Stage-33/34 two-file bundle and latest manuscript two-file bundle passed |
| Input verification log | `inputs_91995ef6c1ea45f580ad449c44282f3d.log` |
| Saved pilot semantic replay | 432 probes + 1,152 trajectory steps; metrics/raw events/failures checked; zero live calls |
| Replay log | `replay_cf833aebf9914f13bbb5dfde9bb9faed.log` |
| Actual upload candidate | `delivery/20260911T210652Z_9d5f6d39/`; build + full byte verification passed |
| Isolated copied-package acceptance | `portability_delivery_e698d1b8a294.json`, six checks passed |

The 36 new tests cover exact policy rejection, live-operation locks, safe paths/symlinks,
registry tampering, upload lock-before-credentials, no automatic hosted CI, input integrity,
code-only selection, copy preservation, and extra/forbidden files after attacker-style
transfer rehashing. Existing scientific parity/timing/metric/semantic-tamper tests remain.

The copied-package check installs the **actual code payload** into a fresh venv, probes
isolated imports from outside the checkout, confirms missing-input and null-revision
stops, and generates/replays the synthetic fixture. Seven files match the existing final
offline run byte-for-byte: probes, trajectories, raw events, metrics, worlds, fake
accounting and request plan. Fake responses are NOT real LLM performance evidence.
The current machine/interpreter/public dependency cache are reused. This is NOT Linux,
another computer, fresh-network installation or authenticated remote retrieval.

The final payload is rebuilt after this report and final test logs are added. Packaging
and verification commands leave timestamped receipts in this report directory. The final
selected directory and inventory digest are also recorded in the separate LOCAL_INDEX.
Inventory/packaging receipts describe a snapshot; a build log/ledger may still have a
reserved/running entry inside that snapshot because the package is created during the
command. The post-command receipt outside it is authoritative for build completion.
No source simulation changes occur during this final documentation/packaging step.

## What is included, and what the inventories mean

Candidate inventory: 169 code files (~1.24 MB), 632 HF input files (~1.006 GB, including
628 frozen payload files, three original manifests and a dataset card), 242 HF run files
(~263 MB). Final code/report counts and card byte sizes may increase; use the final
DELIVERY_MANIFEST.json, not these candidate figures, as the exact transfer inventory.

The final payload contains 20 primary-tree run manifests, all declaring
`complete_local_unpublished`. Final regression added one offline fake-response bundle
relative to the first candidate. Counts here are taken from the copied payload, not a
concurrent source-directory count. A draft count was corrected during final review.
This is their historical declared status, NOT a claim all were semantically revalidated
this phase. Development results are retained; failed test/portability/guard logs remain
in reports. Injected invalid fake responses remain inside otherwise completed runs.
No missing/failed evidence was removed to manufacture a clean package.

Private destinations remain:

- GitHub: `ywen0511/adaptive-rehab-agent-benchmark` — code-root contents only.
- HF dataset: `ywen0511/adaptive-rehab-inputs` — input-root contents.
- HF dataset: `ywen0511/adaptive-rehab-runs` — run-root contents.
- HF model: `ywen0511/adaptive-rehab-models` — nothing newly trained to upload now.

Input revision remains null. Remote availability/privacy/free quota was NOT inspected.
Before external delivery, owner authorization, private-hosting permission, free quota,
authentication, immutable revision pinning and independent redownload/hash checks remain
mandatory. No local copy or package hash establishes that these remote gates passed.

## Failures and resource accounting

Initial regression: 177 passed, one failure because the effective network-denial exception
had different wording from the existing test. The hook was blocking, not allowing access.
Wording was aligned; the failure log is retained. An intermediate suite passed 184 tests;
three later registry checks brought the final suite to 187. Formatting/import issues were
corrected and final static checks passed. No scientific outcomes changed.

An attempted concurrent input check was rejected by the exclusive resource lock before
a second compute process started; `concurrency_guard.log` records that sequencing error.
The subsequent input check passed. No guard was bypassed and no ledger was reset.

This phase uses its own <=600-second cumulative preparation ledger, <=120 seconds per
command, single-thread numerical libraries, one compute child and <=1280 MiB child RSS.
Through the first candidate portability and final regression: ~144.17 seconds total,
maximum observed child RSS 978.625 MiB. Final package/verification receipts add their
actual measured seconds to the same ledger. Parent overhead is additional; this is a
cooperative RSS/time guard, not a hostile-code or aggregate OS memory sandbox.
No new dependency, GPU runtime or model SDK was needed. No paid resources were invoked.

## Explicitly unfinished, not concealed as placeholders

1. Real `local_gpu` and `subscription_cli` transports are **not implemented or released**.
   Their exact model/runtime, official account route, context/tool isolation, quota/billing
   and provider-specific failure/usage controls require the future backend acceptance
   work listed in ZERO_COST_HANDOFF. The offline guard reports these as blockers.
2. Real-model checkpoint/resume, exact tokenizer limits, CLI-internal retry accounting,
   finalized prospective evaluation seeds/order/repeats/statistics remain next-agent
   implementation and owner-release gates. Existing fake bookkeeping is not real billing.
3. No clinical/causal validation, genuine clinical language, patient-independent fitting,
   trained RL or real LLM comparison is claimed. Atlas all-data-fit limitations persist.
4. No GitHub/HF payload is uploaded, no remote revision is pinned, and no Linux/GPU or
   another-machine reproduction has occurred. Automatic publication remains disabled.

The useful next action, when the owner chooses, is private upload and verified input
pinning using the prepared roots, then a capability/account report from the receiving
environment. Only afterward should a separately released small synthetic same-model
JSON/English evaluation be implemented and run. Do not start large training or invent
harder clinical mechanisms: the existing M1 headroom evidence remains modest.

**This local preparation task is complete; the research and remote execution are not.**
