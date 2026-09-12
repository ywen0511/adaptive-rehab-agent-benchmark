"""Private, immutable-revision publication and redownload verification. No implicit uploads."""

from __future__ import annotations

import fcntl
import json
import os
import re
import tempfile
from pathlib import Path

from .data import json_hash, sha256
from .delivery import checked, inventory, require_operation, safe_relative

# Historical destinations remain for receipt reconciliation. New organization destinations
# are owner-approved; production constructors still reject upload before credential access.
REPOS = {
    "ywen0511/adaptive-rehab-inputs",
    "ywen0511/adaptive-rehab-runs",
    "adaptive-rehab-research/adaptive-rehab-inputs",
    "adaptive-rehab-research/adaptive-rehab-runs",
}


def revision(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("Immutable 40-character revision required")
    return value


def publish_verified(root, repo, prefix, store, receipt_path, free_bytes, validate):
    """Real algorithm; test store performs only local I/O. Production store is gated.

    validate(root) must perform the artifact-type-specific semantic check before any
    store call. Receipts are OUTSIDE immutable inputs/runs and never contain credentials.
    No retry loop: an ambiguous commit can be reconciled by rerunning this same plan.
    """
    root, receipt_path = Path(root).resolve(), Path(receipt_path).resolve()
    if root == receipt_path or root in receipt_path.parents:
        raise ValueError("Receipt must be outside immutable payload")
    if repo not in REPOS:
        raise ValueError("Unapproved private dataset")
    if prefix:
        safe_relative(prefix)
    if repo.endswith("-runs") and not re.fullmatch(r"runs/[A-Za-z0-9_-]+", prefix):
        raise ValueError("Output prefix must identify one immutable run")
    if repo.endswith("-inputs") and prefix:
        raise ValueError("Input paths must preserve reference roots")
    validate(root)
    entries = inventory(root)
    if not entries or len(entries) > 2000 or sum(r["size_bytes"] for r in entries) > 2 * 1024**3:
        raise ValueError("Empty or oversized upload plan")
    if type(free_bytes) is not int or free_bytes < sum(r["size_bytes"] for r in entries):
        raise ValueError("Verified free storage allowance insufficient; no purchase")
    plan = {"repo": repo, "prefix": prefix, "files": entries}
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    with receipt_path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if receipt_path.exists():
            previous = json.loads(receipt_path.read_text())
            if previous["plan_sha256"] != json_hash(plan):
                raise ValueError("Publication resume plan changed")
        receipt = {
            "plan_sha256": json_hash(plan),
            "repo": repo,
            "status": "pending",
            "revision": None,
            "files": entries,
        }

        def save():
            temp = receipt_path.with_suffix(".tmp")
            temp.write_text(json.dumps(receipt, indent=2) + "\n")
            os.replace(temp, receipt_path)

        save()
        try:
            head, private = store.head(repo)
            revision(head)
            if private is not True:
                raise ValueError("Remote repository is not private")
            existing = store.paths(repo, head)
            additions = {}
            with tempfile.TemporaryDirectory(prefix="verify_", dir=receipt_path.parent) as scratch:
                for i, entry in enumerate(entries):
                    name = f"{prefix}/{entry['path']}" if prefix else entry["path"]
                    local = checked(root, entry["path"])
                    if name in existing:
                        target = Path(scratch) / str(i)
                        store.download(repo, head, name, target)
                        if (
                            target.stat().st_size != entry["size_bytes"]
                            or sha256(target) != entry["sha256"]
                        ):
                            raise ValueError(
                                "Remote path collision; never overwrite differing evidence"
                            )
                    else:
                        additions[name] = local
                # Recheck local bytes immediately before irreversible transfer.
                if inventory(root) != entries:
                    raise ValueError("Local payload changed during publication")
                if store.head(repo) != (head, True):
                    raise ValueError("Remote privacy or head changed before commit")
                receipt.update(status="commit_pending_or_uncertain", parent_revision=head)
                save()
                commit = revision(store.commit(repo, head, additions)) if additions else head
                receipt.update(status="uploaded_verification_pending", revision=commit)
                save()
                # Verify by immutable revision, never by a mutable branch.
                for i, entry in enumerate(entries):
                    name = f"{prefix}/{entry['path']}" if prefix else entry["path"]
                    target = Path(scratch) / f"final_{i}"
                    store.download(repo, commit, name, target)
                    if (
                        target.stat().st_size != entry["size_bytes"]
                        or sha256(target) != entry["sha256"]
                    ):
                        raise ValueError("Remote immutable download failed integrity")
            receipt.update(
                status="verified_remote" if store.is_remote else "verified_mock_only",
                remote_verified=store.is_remote,
            )
            save()
            return receipt
        except Exception as error:
            receipt.update(failure_type=type(error).__name__)
            save()  # Do not serialize arbitrary exception text (could include credentials).
            raise


class HuggingFaceStore:
    is_remote = True

    def __init__(self):
        require_operation("upload")  # before environment, SDK, account or network access
        from huggingface_hub import HfApi

        token = os.environ.get("HF_TOKEN")
        if not token:
            raise ValueError("Provide authorized token through platform secrets, never repository")
        self.api = HfApi(endpoint="https://huggingface.co", token=token)
        self.token = token  # in-memory only, never included in repr/receipt

    def head(self, repo):
        info = self.api.repo_info(repo_id=repo, repo_type="dataset")
        return info.sha, info.private

    def paths(self, repo, commit):
        return set(
            self.api.list_repo_files(repo_id=repo, repo_type="dataset", revision=revision(commit))
        )

    def download(self, repo, commit, name, target):
        import shutil

        from huggingface_hub import hf_hub_download

        cached = hf_hub_download(
            repo_id=repo,
            repo_type="dataset",
            revision=revision(commit),
            filename=name,
            token=self.token,
            endpoint="https://huggingface.co",
        )
        shutil.copyfile(cached, target)

    def commit(self, repo, parent, additions):
        require_operation("upload")
        from huggingface_hub import CommitOperationAdd

        result = self.api.create_commit(
            repo_id=repo,
            repo_type="dataset",
            parent_commit=revision(parent),
            operations=[
                CommitOperationAdd(path_in_repo=name, path_or_fileobj=path)
                for name, path in additions.items()
            ],
            commit_message="Add verified immutable research artifacts",
            num_threads=1,
        )
        return result.oid
