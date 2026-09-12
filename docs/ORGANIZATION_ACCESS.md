# Private organization access for a collaborator

Current dataset namespace: `adaptive-rehab-research`, displayed as **Yan Wen** in HF
organization pickers. This is distinct from the owner's personal `ywen0511` namespace.
Use `PRIVATE_RELEASE.md` and `configs/remotes.json` for verified destinations and revisions.
If no verified organization receipt exists yet, the copy remains pending; a card alone
does not establish availability. Historical personal-source receipts stay unchanged.

## Owner setup

1. Keep both organization datasets private. The organization is for this project only.
2. Ask the collaborator for their own HF username. In the organization settings, Members,
   invite that specific account and initially grant **read**. Do not invite unrelated
   accounts or enable email-domain auto-join for restricted research data.
3. GitHub access is separate. Invite the collaborator to the existing private GitHub
   repository; its README and AGENTS contract govern receiving setup.
4. A private URL is not access. Have the collaborator verify access with their OWN login.
   Never send the owner's password, saved token file or broad owner token to them.

## Receiving account / runtime

After accepting membership, the collaborator creates their own fine-grained HF token
scoped to reading the two approved organization datasets and provides `HF_TOKEN` through
the executing environment's secret manager. The current input script explicitly requires
that environment variable. Official CLI/browser login by itself does not populate it.
Do not put token values in commands, chat, source, reports, screenshots or Git history.

When using official CLI OAuth for separate approved administrative work, organization
membership is NOT the same as an application's organization grant. The browser consent
page must select this project's organization explicitly. Deselect **Select all** and
unrelated organizations. Official clients may request broad capabilities; their technical
availability does not authorize inference, jobs, billing changes or deletion.

The first receiving task is locked installation, pinned input retrieval, size/SHA-256
verification and saved-response replay. Read-only HF membership is sufficient. Report
missing membership, app grant, environment token or revision without exposing secrets.
Never make a dataset public or switch back to the owner's private source as a workaround.

## Future writes are separate

HF organization `write` can modify/delete ALL organization repositories; it is not a
results-only permission. A fine-grained token narrows that token's access, not the user's
underlying account role. Do not claim it protects frozen inputs from an organization writer.

For the initial acceptance keep the collaborator read-only. Before result publication,
the owner must approve an output permission arrangement: owner-mediated upload, a separate
output organization with write access, or explicitly accepting broad project-org write
access. Do not purchase paid Resource Groups to resolve this automatically.

`ywen0511/adaptive-rehab-models` remains a personal, unused placeholder. No new checkpoint
exists and no organization model repository was created. It is not accessible simply by
joining this organization and is not needed for input verification or offline replay.
Choose/approve model-output hosting separately if future work actually trains a model.

## No-additional-cost boundary

Current copies use standard free private dataset storage only. Do not enable paid plans,
storage purchases, Jobs, Inference Providers, Endpoints, GPU Spaces or overage. Future
allowance must be checked again; present small dataset size is not unlimited credit.
Membership/access setup does not release live research execution or new-result uploads.

Official references (checked 2026-09-12 UTC):
[organization membership](https://huggingface.co/docs/hub/organizations-managing),
[role permissions](https://huggingface.co/docs/hub/organizations-security),
[OAuth organization grants](https://huggingface.co/docs/hub/oauth),
[fine-grained tokens](https://huggingface.co/docs/hub/security-tokens),
[free storage](https://huggingface.co/docs/hub/storage-limits).
