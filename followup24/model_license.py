"""Verify license, access and complete snapshot identity of an already-local gated model (no weights downloaded).

Uses the machine's existing official Hugging Face login (never a token from chat, never written anywhere).
1. auth_check: the logged-in account already has access to the gated repository (terms were accepted earlier by
   the account holder; nothing is accepted here).
2. model_info at the pinned revision with file metadata: every local snapshot file's size and SHA-256 (LFS) or
   git blob id must equal the hub record; the set of hub weight/tokenizer files must be present locally.
3. The LICENSE and USE_POLICY files are fetched (text only) into this run's restricted directory for the record.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from followup24.backend import git_blob_sha1, sha256_file

LOCAL_SUFFIXES = (".safetensors", ".json", ".model", ".tiktoken", ".txt", ".jinja")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--hub", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    from huggingface_hub import HfApi, auth_check, hf_hub_download

    if args.out.exists():
        raise SystemExit("output exists; never overwrite")
    auth_check(args.model)  # raises if the existing login lacks gated access
    api = HfApi()
    info = api.model_info(args.model, revision=args.revision, files_metadata=True)
    if info.sha != args.revision:
        raise SystemExit("hub revision mismatch")
    snap = args.hub / ("models--" + args.model.replace("/", "--")) / "snapshots" / args.revision
    local = {str(p.relative_to(snap)): p for p in snap.rglob("*") if p.is_file()}
    hub = {s.rfilename: s for s in info.siblings}
    checks, missing_weight_files = [], []
    for name, p in sorted(local.items()):
        s = hub.get(name)
        if s is None:
            checks.append({"path": name, "status": "not_in_hub_revision"})
            continue
        if s.lfs is not None:
            ok = s.lfs.sha256 == sha256_file(p) and s.lfs.size == p.stat().st_size
            checks.append({"path": name, "kind": "lfs_sha256", "match": ok})
        else:
            ok = s.blob_id == git_blob_sha1(p) and (s.size is None or s.size == p.stat().st_size)
            checks.append({"path": name, "kind": "git_blob_id", "match": ok})
    for name in hub:
        if name.endswith(LOCAL_SUFFIXES) and not name.startswith("original/consolidated") and name not in local:
            missing_weight_files.append(name)
    args.out.mkdir(parents=True)
    license_files = {}
    for fname in ("LICENSE", "USE_POLICY.md"):
        if fname in hub:
            path = Path(hf_hub_download(args.model, fname, revision=args.revision, cache_dir=str(args.out / "_dl")))
            text = path.read_bytes()
            (args.out / fname).write_bytes(text)
            license_files[fname] = {"sha256": hashlib.sha256(text).hexdigest(), "bytes": len(text),
                                    "first_line": text.decode(errors="replace").splitlines()[0][:200]}
    record = {"model_id": args.model, "revision": args.revision, "gated": info.gated, "access_check": "passed",
              "card_license": (info.card_data or {}).get("license") if info.card_data else None,
              "license_files": license_files, "local_files_checked": len(checks),
              "all_local_files_match_hub": all(c.get("match") for c in checks),
              "hub_files_missing_locally": missing_weight_files, "checks": checks,
              "weights_downloaded": False, "terms_accepted_by_this_process": False,
              "credential_source": "existing huggingface_hub login on the host; not printed or copied"}
    (args.out / "license_verification.json").write_text(json.dumps(record, indent=1, sort_keys=True))
    print(json.dumps({k: v for k, v in record.items() if k != "checks"}, indent=1))


if __name__ == "__main__":
    main()
