"""Package a review delta without changing historical sources or running models."""

import argparse
import difflib
import hashlib
import json
import shutil
import subprocess
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--original", type=Path, required=True)
    ap.add_argument("--candidate", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--scratch", type=Path, required=True)
    a = ap.parse_args()
    for p in (a.original, a.candidate):
        if not (p / "main.tex").is_file():
            raise ValueError("Explicit original and candidate sources required")
    a.scratch.mkdir(parents=True, exist_ok=False)
    source_files = sorted(
        p
        for p in a.candidate.rglob("*")
        if p.is_file()
        and (
            p.suffix in {".tex", ".bib", ".bbl"} or p.relative_to(a.candidate).parts[0] == "figures"
        )
    )
    diff, inventory, changed = [], [], []
    for p in source_files:
        rel = p.relative_to(a.candidate)
        old = a.original / rel
        if not old.is_file():
            raise ValueError(f"Unexpected new source file: {rel}")
        dest = a.scratch / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(old, dest)
        inventory.append(
            dict(path=rel.as_posix(), original_sha256=sha(old), candidate_sha256=sha(p))
        )
        if p.read_bytes() != old.read_bytes():
            if p.suffix != ".tex":
                raise ValueError("Only TeX source changes are authorized in the candidate")
            changed.append(rel.as_posix())
            diff.extend(
                difflib.unified_diff(
                    old.read_text().splitlines(keepends=True),
                    p.read_text().splitlines(keepends=True),
                    fromfile="a/" + rel.as_posix(),
                    tofile="b/" + rel.as_posix(),
                )
            )
    patch = a.report / "MANUSCRIPT_CHANGES.patch"
    with patch.open("x") as f:
        f.writelines(diff)
    # Check applicability without editing even the throwaway source copy.
    check = subprocess.run(
        ["/usr/bin/patch", "--dry-run", "--batch", "-p1", "-i", str(patch.resolve())],
        cwd=a.scratch,
        capture_output=True,
        text=True,
        check=False,
    )
    with (a.report / "PATCH_DRY_RUN.txt").open("x") as f:
        f.write(check.stdout + check.stderr)
    if check.returncode:
        raise ValueError("Candidate patch does not apply cleanly")
    for row in inventory:
        if sha(a.scratch / row["path"]) != row["original_sha256"]:
            raise ValueError("Dry-run unexpectedly edited an original copy")
    receipt = dict(
        schema="receiving_candidate_sources_v1",
        changed_tex=changed,
        source_files=inventory,
        patch_sha256=sha(patch),
        patch_check="dry-run passed on a new copy; copy unchanged",
        candidate_pdf_sha256=sha(a.candidate / "main.pdf"),
        original_pdf_sha256=sha(a.original / "main.pdf"),
        empirical_acceptance="not_performed",
        public_release=False,
    )
    with (a.report / "CANDIDATE_SOURCES.json").open("x") as f:
        json.dump(receipt, f, indent=2)
        f.write("\n")
    print(
        json.dumps({k: receipt[k] for k in ("changed_tex", "patch_check", "candidate_pdf_sha256")})
    )


if __name__ == "__main__":
    main()
