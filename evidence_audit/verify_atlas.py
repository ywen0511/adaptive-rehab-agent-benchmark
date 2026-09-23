"""Portable atlas self-integrity and frozen-selection checks; not proof of original bytes.

A selection match cannot authenticate parameter values absent an independently
pinned original manifest digest. Supply --expected-manifest-sha256 for acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(atlas, run, expected_manifest):
    from evidence_audit.public_panel import read_json
    from followup24.audit_evidence import load_atlas

    atlas, run = Path(atlas).resolve(), Path(run).resolve()
    manifest = read_json(atlas / "manifest.json")
    entries = manifest.get("files", manifest)
    if isinstance(entries, list):
        if any(not isinstance(e, dict) or "path" not in e for e in entries):
            raise ValueError("malformed atlas manifest")
        if len({e["path"] for e in entries}) != len(entries):
            raise ValueError("duplicate atlas manifest path")
        entries = {e["path"]: e for e in entries}
    if not isinstance(entries, dict) or not entries:
        raise ValueError("nonempty atlas manifest required")
    hashes = []
    for name, metadata in entries.items():
        path = (atlas / name).resolve()
        want = metadata.get("sha256") if isinstance(metadata, dict) else metadata
        valid = (
            path.is_relative_to(atlas)
            and path.is_file()
            and isinstance(want, str)
            and len(want) == 64
        )
        got = sha(path) if valid else None
        hashes.append(dict(file=name, match=bool(valid and want == got)))
    required = {"episodes.privileged.json", "episode_meta.parquet"}
    self_ok = required.issubset(entries) and all(row["match"] for row in hashes)
    episodes, meta = load_atlas(atlas)
    if meta["key"].duplicated().any() or len(meta) != len(episodes):
        raise ValueError("atlas identities are duplicated or incomplete")
    selection = read_json(run / "selection.restricted.json")["stage_d"]
    plan = read_json(run / "stage_d/request_plan.restricted.json")["episodes"]
    if not selection or not plan:
        raise ValueError("nonempty selection and plan required")
    by_key = {m["key"]: m for m in meta.to_dict("records")}
    matches = []
    for row in selection:
        m = by_key.get(row["key"], {})
        flags = (m.get("test_patient"), m.get("test_task"))
        split = {
            (False, False): "known_patient_task",
            (True, False): "new_patient",
            (False, True): "new_task",
            (True, True): "new_patient_new_task",
        }.get(flags)
        ok = (
            row["key"] in episodes
            and all(
                field in row and field in m and str(row[field]) == str(m[field])
                for field in ("patient_cluster", "task_code")
            )
            and all(flag is not None for flag in flags)
            and row.get("split") == split
        )
        matches.append(bool(ok))
    selected_keys = [r["key"] for r in selection]
    plan_keys = [r["key"] for r in plan]
    plan_ok = (
        len(set(plan_keys)) == len(plan_keys)
        and len(set(selected_keys)) == len(selected_keys)
        and set(plan_keys) == set(selected_keys)
        and all(type(r.get("env_seed")) is int for r in plan)
    )
    anchor_ok = (
        isinstance(expected_manifest, str)
        and len(expected_manifest) == 64
        and sha(atlas / "manifest.json") == expected_manifest
    )
    checks = dict(
        self_hashes=self_ok,
        independent_manifest_anchor=anchor_ok,
        selection_lineage=all(matches),
        request_plan_lineage=plan_ok,
    )
    return dict(
        verdict="pass" if all(checks.values()) else "fail",
        checks=checks,
        hash_checks=hashes,
        matched_selection=sum(matches),
        selected_episodes=len(selection),
        limitation="A matching self-manifest or selection alone does not prove original parameters.",
    )


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas-run", required=True, type=Path)
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--expected-manifest-sha256", required=True)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    result = verify(a.atlas_run, a.run_dir, a.expected_manifest_sha256)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + "\n")
    print(result["verdict"])
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
