import hashlib, json
from pathlib import Path
reg = json.load(open("configs/remotes.json"))["hugging_face"]["output_dataset"]
rec = json.load(open(reg["verification_receipt"]))
assert rec["status"] == "verified_remote", rec["status"]
assert rec["remote_revision"] == reg["revision"], (rec["remote_revision"], reg["revision"])
prefix = "runs/20260911_runtime_workflow_demo_v1/"
rows = [r for r in rec["files"] if r["path"].startswith(prefix)]
assert len(rows) == 6, len(rows)
for r in rows:
    f = Path("outputs") / r["path"]
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    ok = f.stat().st_size == r["size_bytes"] and h == r["sha256"]
    print(("OK  " if ok else "BAD ") + r["path"], r["size_bytes"], h[:16])
    assert ok
extra = sorted(p.relative_to("outputs").as_posix() for p in (Path("outputs") / prefix).rglob("*") if p.is_file() and not any(x.startswith(".") for x in p.parts))
print("files on disk:", len(extra))
assert set(extra) == {r["path"] for r in rows}, extra
print("RUNTIME FIXTURE VERIFIED 6/6 against", reg["verification_receipt"])
