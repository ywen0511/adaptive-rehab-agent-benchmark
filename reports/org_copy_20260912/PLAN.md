# Private organization copy plan

Owner instruction: copy the existing inputs and results into the newly created
`adaptive-rehab-research` Hugging Face organization for collaborator handoff.
This authorizes the named private copies and corresponding project destination update,
not member invitations, paid services, model execution, public release or new studies.
Original personal repositories, frozen references and historical receipts stay unchanged.

## Before transfer

- Authenticated official SDK account is `ywen0511`; no credentials are printed or copied.
- Target organization membership lists only `ywen0511`. Its overview reports no models,
  datasets or Spaces; no paid plan is returned (`plan: null`). No billing setting is changed.
- Official storage documentation lists 100 GB private storage for free users/orgs:
  https://huggingface.co/docs/hub/storage-limits . About 1.36 GB selected data is required.
  This is a fresh-organization/standard-free-tier check, not a billing-dashboard receipt.
  Stop if the API requests payment, upgrades, or reports insufficient free capacity.
- Source inputs: `ywen0511/adaptive-rehab-inputs` at
  `8a8e9a650f1ff0293b2e6247193b62ee9a8b7a7e`.
- Source runs: `ywen0511/adaptive-rehab-runs` at
  `1d039e188531e896f3eb6880fd4cdcae3479ceb2`.
- Both remain private and have the previously verified heads. Target datasets are absent.
- Local disk has about 593 GiB free. The sandbox denies `hw.memsize`; enforce a conservative
  1,280 MiB process-RSS limit instead of claiming a new total-RAM measurement.

## Planned operations and evidence

1. Use official server-side `duplicate_repo`, dataset type only, explicit private visibility,
   `exist_ok=False`. Check source heads immediately before/after. Never move/delete/overwrite.
2. Compare copied Git file/object inventory and preserved revision to the source. Update
   only the new copy's independent README card to its organization address; no license change.
3. Download every selected file at the final immutable organization revision into a fresh
   verification cache. Match original size/SHA-256 except the separately recorded README.
   Record preserved `.gitattributes` and source receipt hash separately.
4. Update the current destination registry/docs/strict allowlists. Keep old reports and
   snapshots historical; model output remains the existing personal placeholder, with no
   checkpoint or collaborator upload authorization. Do not create a model repo unnecessarily.
5. Run focused offline regression and organization input-fetch/saved-fixture replay checks.
   No model calls, scientific experiments or GPU checks are required.
6. Publish only reviewed code/docs/non-secret receipts to the existing private GitHub repo
   using a normal fast-forward commit; no Actions dispatch, force push or permission changes.

Transfer cap: one dataset at a time, <=1,800 seconds each, <=1,280 MiB Python RSS,
two download workers, single-thread numerical libraries. A receipt already present stops
blind retries; reconcile uncertain state with read-only checks first. Preserve failures.
Copy verification is I/O, not an extension/reset of any historical scientific CPU ledger.
Focused checks: <=120 seconds each, <=300 seconds aggregate, no scientific matrix reruns.

Deliveries are not complete until receipts establish remote bytes and configured fetch/
replay succeeds. Same-Mac owner-authenticated acceptance does not prove collaborator,
Linux, another-machine, real-model or GPU acceptance. Member invitations remain pending.
