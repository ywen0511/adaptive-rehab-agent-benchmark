"""Download bounded public source text, without credentials or code execution."""

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--prior", type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    started, used, count = time.monotonic(), 0, 0
    prior_seconds = 0
    if a.prior:
        prior = json.loads(a.prior.read_text())
        used, count = prior["bytes"], prior["requests"]
        prior_seconds = prior["seconds"]
    events, results = [], []

    def get(url, dest):
        nonlocal used, count
        if count >= 90 or used >= 32 * 1024**2 or time.monotonic() - started + prior_seconds > 600:
            raise RuntimeError("Public-source retrieval budget exhausted")
        count += 1
        event = dict(url=url, retrieved_utc=datetime.now(timezone.utc).isoformat())
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "local-source-review/1"})
            with urllib.request.urlopen(req, timeout=15) as response:
                data = response.read(2 * 1024**2 + 1)
                event["final_url"] = response.url
                event["status"] = response.status
            used += len(data)
            if len(data) > 2 * 1024**2 or used > 32 * 1024**2:
                raise RuntimeError("Public source response exceeds byte budget")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                f.write(data)
            event.update(
                path=dest.relative_to(a.out).as_posix(),
                bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
            )
            return data
        except urllib.error.HTTPError as exc:
            event.update(status=exc.code, error="HTTPError")
            return None
        except (urllib.error.URLError, TimeoutError) as exc:
            event.update(status="network_error", error=type(exc).__name__)
            return None
        finally:
            events.append(event)

    try:
        for spec in json.loads(a.requests.read_text()):
            repo, ref = spec["repo"], spec["ref"]
            if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
                raise ValueError("Unexpected public repository")
            dest = a.out / repo.replace("/", "__")
            result = {**spec, "files": []}
            results.append(result)
            data = get(f"https://api.github.com/repos/{repo}/commits/{ref}", dest / "commit.json")
            if data is None:
                result["status"] = "commit_unresolved"
                continue
            commit = json.loads(data)
            full = commit["sha"]
            if not re.fullmatch(r"[0-9a-f]{40}", full) or (
                ref != "HEAD" and not full.startswith(ref)
            ):
                raise ValueError("Unexpected commit resolution")
            result.update(
                commit=full, commit_date=commit["commit"]["committer"]["date"], status="resolved"
            )
            paths = list(spec["paths"])
            if spec.get("find_suffix"):
                tree = get(
                    f"https://api.github.com/repos/{repo}/git/trees/{full}?recursive=1",
                    dest / "tree.json",
                )
                if tree is not None:
                    paths += [
                        x["path"]
                        for x in json.loads(tree)["tree"]
                        if x["type"] == "blob" and x["path"].endswith(spec["find_suffix"])
                    ]
            for path in paths:
                if Path(path).is_absolute() or ".." in Path(path).parts:
                    raise ValueError("Unsafe source path")
                url = f"https://raw.githubusercontent.com/{repo}/{full}/{path}"
                content = get(url, dest / path)
                result["files"].append(dict(path=path, url=url, fetched=content is not None))
            print(json.dumps({"repo": repo, "commit": full, "files": result["files"]}), flush=True)
    finally:
        receipt = dict(
            schema="public_source_download_v1",
            requests=count,
            bytes=used,
            seconds=time.monotonic() - started + prior_seconds,
            results=results,
            events=events,
            prior_receipt_sha256=hashlib.sha256(a.prior.read_bytes()).hexdigest()
            if a.prior
            else None,
            credentials_used=False,
            code_executed=False,
            historical_recovery="Only explicitly supplied abbreviated pins; HEAD is a new observation",
        )
        with (a.out / "SOURCE_RECEIPT.json").open("x") as f:
            json.dump(receipt, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
