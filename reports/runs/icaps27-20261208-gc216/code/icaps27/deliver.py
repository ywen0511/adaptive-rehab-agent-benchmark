"""Write or verify local SHA-256 checksums for a reviewed GitHub delivery directory."""

import argparse
import hashlib
import json
from pathlib import Path


def inventory(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected a real delivery directory")
    files = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_symlink() or any(name.startswith(".") for name in relative.parts):
            raise ValueError(f"Unexpected link or hidden path: {relative}")
        if relative.as_posix() == "SHA256.json" or not path.is_file():
            continue
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        files[relative.as_posix()] = digest.hexdigest()
    if not files:
        raise ValueError("Empty delivery")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    files = inventory(args.root)
    manifest = args.root / "SHA256.json"
    if args.write:
        manifest.write_text(json.dumps(files, indent=2, sort_keys=True) + "\n")
    elif json.loads(manifest.read_text()) != files:
        raise SystemExit("File inventory or checksum mismatch")
    print(f"{'Recorded' if args.write else 'Verified'} {len(files)} files")


if __name__ == "__main__":
    main()
