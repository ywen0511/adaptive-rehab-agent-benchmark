---
pretty_name: Adaptive Rehab Restricted Frozen Inputs
license: other
license_name: restricted-research-use
license_link: https://huggingface.co/datasets/adaptive-rehab-research/adaptive-rehab-inputs/blob/main/README.md
---

# Restricted frozen scientific inputs

Private dataset: `adaptive-rehab-research/adaptive-rehab-inputs`.
Owner-controlled organization research access only. Copied from the personal source
`ywen0511/adaptive-rehab-inputs`; the original repository remains unchanged.
Publication and immutable-revision verification receipts are kept in the private code
repository. This card alone does not establish successful verification.
See `docs/PRIVATE_RELEASE.md` and `reports/org_copy_20260912/` there for current revisions.

Three immutable bundles under `reference/`: adaptive_visit_ssm (624 files),
supplemental_stage33_34 (2 files), supplemental_manuscript_20260911 (2 files), each with
its original manifest. Source checkpoints are historical scientific inputs, not new
benchmark-trained policies. Verify SHA-256 against the trusted code-repository manifests.
Pin one immutable commit covering all three bundles; never use only the mutable main.

Inputs contain pseudonymous patient identifiers and visit timestamps: not anonymous or
approved for public redistribution. The code MIT license does not license these data.
No new license or data permission is granted by this card. Do not send source content to
model services. All-data atlas simulation is descriptive, not patient-heldout evaluation,
causal dose validation or authorization for automated clinical treatment.

Code and interpretation: private `ywen0511/adaptive-rehab-agent-benchmark`,
`docs/ZERO_COST_HANDOFF.md`, `docs/DATA_AND_ARTIFACTS.md`. Paid storage, public visibility
fallback and purchases are forbidden. Verify existing free quota before authorized upload.
