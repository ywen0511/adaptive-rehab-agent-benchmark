"""Establish whether the recovered atlas is the one the scored closed-loop run actually used.

Recovery is not identity. The test is whether the atlas independently reproduces the exact episode
keys, patient clusters, splits and task codes that the run's frozen selection names -- 32 episodes
chosen before the run, recorded in a file the atlas never saw.
"""
from __future__ import annotations
import hashlib, json, os, sys
from pathlib import Path

REPO = Path(os.environ.get("ARB_REPO",
            "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark"))
ATLAS = Path(os.environ.get("ARB_ATLAS",
             "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/rehab-fullstudy/runs/"
             "20260912T221315Z_atlas_build_1f070f"))
RUN = REPO / "outputs" / "runs" / "followup24_v1_20260915T015604Z"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

rep = {"atlas_dir": str(ATLAS), "run_dir": str(RUN), "checks": {}}

# ---- 1. the atlas's own manifest and provenance
man = json.loads((ATLAS / "manifest.json").read_text())
prov = json.loads((ATLAS / "provenance.json").read_text())
rep["atlas_manifest"] = man
rep["atlas_provenance_keys"] = sorted(prov)
rep["atlas_provenance"] = {k: v for k, v in prov.items()
                           if k in ("run_id", "created_utc", "source_revision", "seed",
                                    "git_commit", "config_sha256", "inputs")}

# ---- 2. recompute hashes against the atlas's own manifest
files = man.get("files", man)
# The atlas manifest lists files as objects with a "path"; the benchmark's own manifests use a
# name-keyed mapping. Handle both, and fail if neither yields entries -- an empty hash check that
# reports success is the defect this whole run exists to remove.
if isinstance(files, list):
    files = {e["path"]: e for e in files if isinstance(e, dict) and "path" in e}
hash_ok, hash_rows = bool(files), []
for name, meta in (files.items() if isinstance(files, dict) else []):
    p = ATLAS / name
    if not p.exists():
        hash_rows.append({"file": name, "status": "absent"}); hash_ok = False; continue
    want = meta.get("sha256") if isinstance(meta, dict) else None
    got = sha(p)
    ok = (want is None) or (want == got)
    hash_ok &= ok
    hash_rows.append({"file": name, "recorded": want, "recomputed": got, "match": ok,
                      "bytes": p.stat().st_size})
rep["checks"]["atlas_self_hashes"] = {"pass": hash_ok, "files": hash_rows}

# ---- 3. load the atlas and the run's frozen selection
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "src"))
from followup24.audit_evidence import load_atlas
episodes, meta = load_atlas(ATLAS)
sel = json.loads((RUN / "selection.restricted.json").read_text())
stage_d = sel["stage_d"]
rep["atlas_episodes"] = len(episodes)
rep["selection_stage_d"] = len(stage_d)

by_key = {m["key"]: m for m in meta.to_dict("records")}
missing, mismatched, matched = [], [], 0
for row in stage_d:
    k = row["key"]
    if k not in episodes:
        missing.append(k); continue
    m = by_key.get(k)
    if m is None:
        missing.append(k); continue
    # `split` is assigned at selection time and is not an atlas column, so comparing it directly
    # would fail for a correct atlas. Instead derive it from the atlas's own test_patient /
    # test_task flags and require the derived label to equal the one the selection recorded --
    # a stronger anchor than the raw field, because it has to be reconstructed rather than copied.
    derived = {(False, False): "known_patient_task", (True, False): "new_patient",
               (False, True): "new_task", (True, True): "new_patient_new_task"}.get(
                   (bool(m.get("test_patient")), bool(m.get("test_task"))))
    diffs = {f: (row.get(f), m.get(f)) for f in ("patient_cluster", "task_code")
             if f in row and str(row.get(f)) != str(m.get(f))}
    if row.get("split") is not None and derived is not None and row["split"] != derived:
        diffs["derived_split"] = (row.get("split"), derived)
    if diffs:
        mismatched.append({"key": k, "diffs": diffs})
    else:
        matched += 1
rep["checks"]["selection_lineage"] = {
    "pass": not missing and not mismatched,
    "stage_d_episodes": len(stage_d), "matched": matched,
    "missing_from_atlas": missing, "field_mismatches": mismatched[:5],
    "meaning": "the frozen selection names these episodes with their patient cluster, split and "
               "task code; an unrelated atlas would not reproduce all three for every key"}

# ---- 4. same for stage_c, an independent second anchor
stage_c = sel.get("stage_c", [])
miss_c = [r["key"] for r in stage_c if r["key"] not in episodes]
rep["checks"]["stage_c_lineage"] = {"pass": not miss_c, "episodes": len(stage_c),
                                    "missing_from_atlas": miss_c[:5]}

# ---- 5. do the stage_d step records' episode indices resolve against this atlas?
plan = json.loads((RUN / "stage_d" / "request_plan.restricted.json").read_text())
plan_keys = [it["key"] for it in plan["episodes"]]
miss_p = [k for k in plan_keys if k not in episodes]
rep["checks"]["request_plan_lineage"] = {
    "pass": not miss_p, "plan_episodes": len(plan_keys), "missing_from_atlas": miss_p[:5],
    "env_seeds_present": all("env_seed" in it for it in plan["episodes"])}

rep["verdict"] = "identity_established" if all(
    c.get("pass") for c in rep["checks"].values()) else "not_established"
print("verdict:", rep["verdict"])
for name, c in rep["checks"].items():
    print(f"  {'PASS' if c.get('pass') else 'FAIL'}  {name}")
    for k, v in c.items():
        if k != "pass":
            print(f"        {k}: {str(v)[:200]}")
out = Path(os.environ.get("ARB_OUT", "/tmp/atlas_verify.json"))
out.write_text(json.dumps(rep, indent=1, default=str))
print("wrote", out)
