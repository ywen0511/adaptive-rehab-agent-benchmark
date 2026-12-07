"""Publish a completed, privately staged ICAPS run and verify a pinned read-back."""

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

REPO = "adaptive-rehab-research/adaptive-rehab-runs"
REQUIRED = {"config", "checkpoints", "ledgers", "analysis", "paper", "provenance", "tests"}
MANIFEST = "ICAPS27_SHA256.json"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024**2), b""):
            h.update(block)
    return h.hexdigest()


def inventory(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Stage a real, dedicated delivery directory")
    hashes = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_symlink() or any(x.startswith(".") for x in rel.parts):
            raise ValueError(f"Unexpected link or hidden path: {rel}")
        if not p.is_file():
            continue
        if rel.parts[0] not in REQUIRED or p.suffix.lower() in {".pem", ".key", ".token"}:
            raise ValueError(f"Unexpected payload path: {rel}")
        hashes[rel.as_posix()] = digest(p)
    if {p.split("/")[0] for p in hashes} != REQUIRED:
        raise ValueError(f"Each group requires at least one file: {sorted(REQUIRED)}")
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"icaps27-[a-z0-9][a-z0-9-]{0,72}", args.run_id):
        raise ValueError("Expected a unique icaps27- run identifier")
    root, receipt = args.bundle, args.receipt.resolve()
    if receipt.is_relative_to(root.resolve()):
        raise ValueError("Keep the receipt outside the bundle")
    hashes = inventory(root)
    manifest = (json.dumps(hashes, indent=2, sort_keys=True) + "\n").encode()
    if not args.publish:
        print(f"Validated layout and digested {len(hashes)} files; no network used.")
        return
    from huggingface_hub import CommitOperationAdd, HfApi, hf_hub_download

    api = HfApi(token=os.environ["HF_TOKEN"], endpoint="https://huggingface.co")
    info = api.repo_info(REPO, repo_type="dataset")
    if info.private is not True:
        raise ValueError("Expected the existing private runs dataset")
    prefix = f"runs/{args.run_id}/"
    names = set(hashes) | {MANIFEST}
    existing = {
        p[len(prefix) :]
        for p in api.list_repo_files(REPO, repo_type="dataset", revision=info.sha)
        if p.startswith(prefix)
    }
    revision = info.sha
    if existing and existing != names:
        raise ValueError("Run ID already exists with a different file inventory")
    if not existing:
        ops = [
            CommitOperationAdd(path_in_repo=prefix + p, path_or_fileobj=str(root / p))
            for p in hashes
        ]
        ops.append(CommitOperationAdd(path_in_repo=prefix + MANIFEST, path_or_fileobj=manifest))
        revision = api.create_commit(
            REPO,
            repo_type="dataset",
            operations=ops,
            parent_commit=info.sha,
            commit_message=f"Archive {args.run_id}",
        ).oid
    with tempfile.TemporaryDirectory() as cache:
        for name in sorted(names):
            downloaded = Path(
                hf_hub_download(
                    REPO,
                    prefix + name,
                    repo_type="dataset",
                    revision=revision,
                    cache_dir=cache,
                    token=api.token,
                    endpoint=api.endpoint,
                )
            )
            expected = hashes.get(name, hashlib.sha256(manifest).hexdigest())
            if digest(downloaded) != expected:
                raise ValueError(
                    f"Remote content differs at {name}. Never overwrite an existing run."
                )
    receipt.parent.mkdir(parents=True, exist_ok=True)
    data = dict(
        status="verified_readback",
        repo=REPO,
        revision=revision,
        prefix=prefix,
        files_including_manifest=len(names),
        manifest_sha256=hashlib.sha256(manifest).hexdigest(),
    )
    tmp = receipt.with_name(receipt.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(receipt)
    print(f"Verified {len(names)} files at {REPO}@{revision}")


if __name__ == "__main__":
    main()
