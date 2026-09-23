# CLOSED_LOOP_INPUT_RECOVERY — the atlas was not missing, I looked in one place

## Outcome: recovered, byte-identical, identity established

The previous run reported closed-loop expected utility and regret as
`not_identifiable_from_preserved_evidence`, because `episodes.privileged.json` and
`episode_meta.parquet` were absent from `outputs/`. **That conclusion was wrong.** The files exist,
unmodified, outside the benchmark repository:

    /data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/runs/
        20260912T221315Z_atlas_build_1f070f/
            episodes.privileged.json    8,371,758 bytes
            episode_meta.parquet        1,192,272 bytes
            manifest.json  provenance.json  summary.json

The error was procedural, and worth naming: I searched the run directory the loader is normally
called with, found nothing, and reported absence. The atlas is built by a *different* project
(`rehab-fullstudy`) and consumed by this one; absence under one `outputs/` tree was never evidence
of absence anywhere. The closure prompt says exactly this, and it was right.

## Where I looked

| Location | Result |
| --- | --- |
| `outputs/runs/followup24_v1_20260914T041103Z/` (the named atlas run) | holds only `audit/`, `cpu_feedback/`, `logs/`, `manifest.json`, `source_snapshot/` — 48 files, none an episode file |
| That run's `manifest.json` | no `episodes*` or `*privileged*` entry: the bundle never contained them |
| Whole benchmark repository tree | absent |
| Wider authorized project storage under `.../kztrgg/projs/code/` | **found**, in `rehab-fullstudy/runs/20260912T221315Z_atlas_build_1f070f/` |
| Other atlas builds | none — exactly one exists, so there is no ambiguity about which was used |

No unrelated account or private directory was scanned; no remote fetch was required, so the HF
routes in `configs/remotes.json` were not exercised for this recovery.

## Verification: byte-identical *and* the right atlas

Recovery is not identity. Both were checked (`evidence_audit/verify_atlas.py`, output
`ATLAS_VERIFY.json`). Verdict: **`identity_established`**.

| Check | Result |
| --- | --- |
| Recomputed SHA-256 against the atlas's own manifest | **match** for all 4 files — byte-identical to what was written on 2026-09-12 |
| All 32 `stage_d` selection keys present in the atlas | **32/32** |
| `patient_cluster` agrees with the frozen selection | **32/32** |
| `task_code` agrees | **32/32** |
| `split` **derived** from the atlas's own `test_patient`/`test_task` equals the recorded label | **32/32** (8 each: known\_patient\_task, new\_patient, new\_task, new\_patient\_new\_task) |
| All 16 `stage_c` selection keys present | **16/16** |
| All 32 request-plan keys resolve, every one carrying its `env_seed` | **32/32** |

The `split` check is the strongest anchor and was initially a false alarm. `split` is **not** an
atlas column — it is assigned at selection time — so comparing it directly failed for a correct
atlas. Rather than drop the field, it is now *reconstructed* from `test_patient` and `test_task` and
required to equal the label the selection recorded. An unrelated atlas would have to reproduce, for
all 32 episodes, the patient cluster, the task code, and a split label recoverable only from two
other fields. It does.

**What this establishes:** byte-identical recovery of the atlas the scored run consumed, anchored to
a selection frozen before that run. **What it does not:** it does not by itself prove the scored
metrics are correct — that is what the strict replay must now show. Recovering the input removes the
blocker; it does not substitute for the validation.

## Consequence

`gate_t_closed_loop` can now reconstruct `DoseEnvironment` and the exact oracle and recompute
expected utility, realized outcomes and regret — the quantities the closed-loop tables actually
report, which the previous run left unverified. That work proceeds under §5 rather than being
declared impossible.
