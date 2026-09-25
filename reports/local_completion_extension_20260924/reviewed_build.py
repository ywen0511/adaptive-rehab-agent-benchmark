"""Rebuild/verify the exact reviewed editorial layer; no empirical regeneration."""

import argparse
import hashlib
import json
import re
from pathlib import Path

PRIOR = Path(__file__).resolve().parents[1] / "github_evidence_review_20260924"
MANIFEST_SHA = "52ed0428894f1ae05109d19849ae30036195e7cd0cc8cf96c94e8ecfb99ef0e7"
PATCH_SHA = "ef1f0327696f596f8bdc1b9e90d083def0abab94814ebcd9b94a66877df810c8"
V6_MANIFEST_SHA = "115080b1de7637f37d92883d671a75c376a896daf3293e89f630a47260cb5d79"
V6_PATCH_SHA = "abb7597bcb9a323e978be131bdf4ce7a9b47cf3769bf9fede80d953ed57b0c13"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def no_links(path):
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError("Symlink paths are not supported")


def bounded(path, limit=2 * 1024**2):
    no_links(path)
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Input exceeds byte cap")
    return data


def safe_relative(name):
    p = Path(name)
    if p.is_absolute() or not p.parts or any(x in {".", ".."} for x in name.split("/")):
        raise ValueError("Unsafe relative input path")
    return p


def profile(revision):
    if revision == "v5":
        return PRIOR, MANIFEST_SHA, PATCH_SHA
    if revision == "v6":
        return Path(__file__).resolve().parent, V6_MANIFEST_SHA, V6_PATCH_SHA
    raise ValueError("Unknown reviewed revision")


def specification(revision="v5"):
    directory, manifest_sha, patch_sha = profile(revision)
    raw = bounded(directory / "CANDIDATE_SOURCES.json")
    patch = bounded(directory / "MANUSCRIPT_CHANGES.patch")
    if digest(raw) != manifest_sha or digest(patch) != patch_sha:
        raise ValueError("Trusted editorial specification changed")
    manifest = json.loads(raw)
    return manifest, patch.decode("utf-8")


def apply_delta(original, patch):
    """Strict unified-diff application in memory; no shell, offsets or fuzz."""
    lines = patch.splitlines(keepends=True)
    output = dict(original)
    i, changed = 0, set()
    while i < len(lines):
        if (
            i + 1 >= len(lines)
            or not lines[i].startswith("--- a/")
            or not lines[i + 1].startswith("+++ b/")
        ):
            raise ValueError("Unsupported patch header")
        name = lines[i][6:].rstrip("\n")
        if name != lines[i + 1][6:].rstrip("\n") or name in changed or name not in original:
            raise ValueError("Patch target is missing, duplicate or renamed")
        safe_relative(name)
        changed.add(name)
        src, dst, cursor = original[name].decode("utf-8").splitlines(keepends=True), [], 0
        i += 2
        while i < len(lines) and lines[i].startswith("@@"):
            match = re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n", lines[i])
            if not match:
                raise ValueError("Unsupported hunk")
            old_start, old_n, new_start, new_n = (
                int(x) if x is not None else 1 for x in match.groups()
            )
            target = old_start - 1 if old_n else old_start
            if not cursor <= target <= len(src):
                raise ValueError("Hunk overlaps or escapes input")
            dst.extend(src[cursor:target])
            cursor = target
            if len(dst) != (new_start - 1 if new_n else new_start):
                raise ValueError("New hunk position mismatch")
            consumed = produced = 0
            i += 1
            while consumed < old_n or produced < new_n:
                if i >= len(lines) or lines[i][:1] not in {" ", "+", "-"}:
                    raise ValueError("Truncated or malformed hunk")
                kind, value = lines[i][0], lines[i][1:]
                if kind in {" ", "-"}:
                    if cursor >= len(src) or src[cursor] != value:
                        raise ValueError("Patch context mismatch")
                    cursor += 1
                    consumed += 1
                if kind in {" ", "+"}:
                    dst.append(value)
                    produced += 1
                if consumed > old_n or produced > new_n:
                    raise ValueError("Hunk count mismatch")
                i += 1
            if (consumed, produced) != (old_n, new_n):
                raise ValueError("Hunk count mismatch")
        dst.extend(src[cursor:])
        output[name] = "".join(dst).encode("utf-8")
    return output


def validate_source(root, rows, key):
    no_links(root)
    data = {}
    for row in rows:
        rel = safe_relative(row["path"])
        if rel.as_posix() in data:
            raise ValueError("Duplicate manifest input")
        value = bounded(root / rel)
        if digest(value) != row[key]:
            raise ValueError("Source digest mismatch: " + rel.as_posix())
        data[rel.as_posix()] = value
    if sum(map(len, data.values())) > 16 * 1024**2:
        raise ValueError("Source set exceeds 16 MiB cap")
    return data


def build(original, out, revision="v5"):
    no_links(original)
    no_links(out)
    original, out = original.resolve(), out.resolve()
    if out.exists() or out.is_relative_to(original) or original.is_relative_to(out):
        raise ValueError("A new output outside original inputs is required")
    manifest, patch = specification(revision)
    before = validate_source(original, manifest["source_files"], "original_sha256")
    after = apply_delta(before, patch)
    for row in manifest["source_files"]:
        if digest(after[row["path"]]) != row["candidate_sha256"]:
            raise ValueError("Editorial output mismatch")
    # Only verified bytes may now be emitted to a new directory.
    out.mkdir(parents=True, exist_ok=False)
    for name, data in after.items():
        target = out / safe_relative(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
    record = dict(
        schema="reviewed_editorial_build_v1",
        revision=revision,
        source_files=len(after),
        source_manifest_sha256=profile(revision)[1],
        patch_sha256=profile(revision)[2],
        output_sha256={k: digest(v) for k, v in after.items()},
        empirical_regeneration=False,
        historical_sources_modified=False,
    )
    with (out / "EDITORIAL_BUILD.json").open("x") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    return record


def verify(root, revision="v5"):
    manifest, _ = specification(revision)
    data = validate_source(root, manifest["source_files"], "candidate_sha256")
    observed = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file()
        and (p.suffix in {".tex", ".bib", ".bbl"} or p.relative_to(root).parts[0] == "figures")
    }
    if observed != set(data):
        raise ValueError("Unexpected manuscript source/asset membership")
    return dict(
        status="exact_reviewed_sources_verified",
        revision=revision,
        files=len(data),
        empirical_acceptance="not_performed",
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--revision", choices=["v5", "v6"], default="v6")
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--original", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    v = sub.add_parser("verify")
    v.add_argument("--paper", type=Path, required=True)
    a = ap.parse_args()
    result = (
        build(a.original, a.out, a.revision)
        if a.command == "build"
        else verify(a.paper, a.revision)
    )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
