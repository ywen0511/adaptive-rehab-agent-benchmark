# Selected remote storage and owner handoff

ORGANIZATION UPDATE: the current input/run routes are the owner-approved copies under
`adaptive-rehab-research`. See `PRIVATE_RELEASE.md`, `ORGANIZATION_ACCESS.md` and
`configs/remotes.json` for verified revisions. Personal IDs and null-state statements
below are historical source/setup records, not the current receiving route. No new model
repo was copied or created; its personal placeholder is not required for receiving.

CURRENT PUBLICATION: `PRIVATE_RELEASE.md` and `reports/upload_20260912/` now take
precedence for the initial owner-authorized upload/authentication and revision status.
The older no-upload/undefined-revision descriptions below are historical gates, not
current receipts. No paid storage, public sharing or live experiment is authorized.

LATEST OVERRIDE: `ZERO_COST_HANDOFF.md` defines current offline-only authorization and
the prepared destination-specific payloads. No paid storage/LFS/hosted CI is allowed.
Preventive Git input exclusions are now installed without deleting local copies; this
supersedes step 6's older sequencing, NOT remote integrity/permission requirements.
`publish_run.py --execute` is now locked before credential access. The historical
publication sequence below is not authority to execute it.

## Destination registry

`configs/remotes.json` is the source of truth. This document supersedes the older
optional route descriptions in `GITHUB_AND_HF_HANDOFF.md`.

| Artifact | Destination |
| --- | --- |
| Code, docs, configs, schemas, tests, frozen manifest | Private GitHub `ywen0511/adaptive-rehab-agent-benchmark` |
| Complete copied inputs, including source checkpoints | Private HF dataset `ywen0511/adaptive-rehab-inputs` |
| Full run tables, logs, LLM calls, predictions, diagnostics | Private HF dataset `ywen0511/adaptive-rehab-runs`, `runs/<run_id>/` |
| Newly trained checkpoints | Private HF model `ywen0511/adaptive-rehab-models`, `runs/<run_id>/checkpoints/` |
| Small metrics and publication manifest | GitHub `reports/runs/<run_id>/` on branch `results/<run_id>` |

The owner supplied `https://huggingface.co/ywen0511`; the target IDs above are configured.
All three repositories have been created under this owner, with private visibility
confirmed on each repository page. No project data, run logs, or model checkpoints have
been uploaded. Terminal/API authentication and upload verification remain pending.
The input revision is still null and must be pinned after upload. Null config entries are hard
blockers, not fallback destinations. Private storage does
not replace the owner's obligations concerning patient data and third-party hosting.
Do not make repositories public, subscribe to a paid plan, or add collaborators without
separate authorization.

## Initial upload gates

1. Confirm HF username and authenticate. Browser login does not automatically authenticate
   terminal Git or Python API clients. Never ask for passwords/tokens in chat.
2. Create the three named repositories explicitly private; check actual privacy even if
   a repository already exists. Fill the three IDs in `configs/remotes.json`.
3. Run `python scripts/verify_bundle.py`. Never regenerate the manifest to hide a failure.
4. Upload only manifest-listed files plus `BUNDLE_MANIFEST.json`, preserving their paths
   beneath `reference/adaptive_visit_ssm/` in the input dataset. Exclude caches and secrets.
   Do not alter the original adaptive project or the frozen copied evidence.
   The CPU audit added a separate required supplement: also upload both files listed in
   `reference/supplemental_stage33_34/MANIFEST.json` plus that manifest at identical paths.
   Also upload the two latest manuscripts and manifest under
   `reference/supplemental_manuscript_20260911/`. Pin one final HF commit containing
   ALL THREE bundles; keep all three trusted manifests in Git.
5. Save the input dataset's full commit SHA in the registry. Download this exact revision
   into a fresh directory. Verify the manifest bytes and all file sizes/SHA-256 hashes
   against the trusted GitHub/local manifest. Save a receipt with repo ID, revision,
   bundle hash, file count and verification time; no credentials.
6. Only after remote verification, ignore the input payload in Git, retaining its
   original `BUNDLE_MANIFEST.json` and all local copies. Adjust code-only CI to test
   manifest declarations without requiring downloaded inputs. This route does not need
   Git LFS for the scientific bundle.
7. Review the exact staging list for sensitive data, secrets, caches and oversized files.
   Commit and push the code/docs/configs, manifest, downloader and receipt to the fixed
   private GitHub repository. Inspect remote history first; never force-push.
8. Test authenticated download/verification from a clean clone, record the Git commit
   and HF revision, and only then mark the handoff ready.

Missing credentials stop upload, not local preparation. No full research experiment
is required for these handoff checks. Retain the existing LFS protection until step 6.

## Remote coding agent bootstrap (after the handoff is ready)

Authenticate GitHub through the execution platform's integration or credential manager.
Supply `HF_TOKEN` through its secret manager: input read access and output write access
when authorized. Never store tokens in repository files or Git URLs.

```bash
git clone https://github.com/ywen0511/adaptive-rehab-agent-benchmark.git
cd adaptive-rehab-agent-benchmark
uv sync --locked --all-groups --extra hub
uv run python scripts/fetch_inputs.py
uv run rehab-verify
uv run pytest -q
```

The downloader refuses unset destinations or mutable revisions, checks the downloaded
manifest/payload before copying absent files, and refuses to overwrite mismatched local
evidence. Missing access or failed integrity is a hard stop; do not generate substitute
data. Bootstrap success is not evidence that the full scientific benchmark is complete.

## Durable output workflow

Local `outputs/runs/<run_id>/` is temporary staging, not prohibited storage. After schema
validation, upload large run artifacts to the output dataset and newly learned
checkpoints to the model repository. Published runs are immutable; reruns use new IDs.
Record full remote commit SHAs, paths, sizes and hashes; redownload and verify them.

Commit `metrics.json`, `summary.csv`, `summary.md`, and `publication_manifest.json` to
GitHub `reports/runs/<run_id>/` on `results/<run_id>`. Keep patient-level rows, raw prompts
and responses, diagnostics and checkpoints out of these GitHub summaries. Open a PR if
authorized, otherwise report the branch/commit links. Do not auto-merge.
No required artifact may exist only on the running machine. Until independent remote
retrieval passes, use `complete_local_unpublished`, not `complete`.

`scripts/publish_run.py` is a partial helper, not a finished publication pipeline: it now
validates complete CPU artifact inventories, but remote hash verification and full-study
output handling still need implementation. `rehab-publish` is
a placeholder. The receiving coding agent must finish these gates. If environment
variables supply repository IDs, validate them against the registry before upload;
destination changes require owner approval.

Official references: [HF upload API](https://huggingface.co/docs/huggingface_hub/guides/upload)
and [revision-pinned downloads](https://huggingface.co/docs/huggingface_hub/guides/download).
