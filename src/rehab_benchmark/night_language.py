"""Generate and replay no-LLM language/vector corpus from saved observable histories."""

import hashlib
import json
import uuid
from pathlib import Path

from .artifacts import environment_provenance, file_inventory, utc_now, write_json, write_jsonl
from .data import ROOT, json_hash, sha256
from .language_variants import CONDITIONS, decode_material, material
from .night_resources import require_supervisor
from .representations import _validated_record, canonical_hash, parse_vector


def validate(path: Path):
    manifest = json.loads((path / "manifest.json").read_text())
    if (
        manifest["files"] != file_inventory(path)
        or manifest["status"] != "complete_local_unpublished"
    ):
        raise ValueError("Language corpus integrity/status mismatch")
    rows = [json.loads(line) for line in (path / "materials.jsonl").read_text().splitlines()]
    source = ROOT / manifest["source_run"]
    if sha256(source / "trajectories.jsonl") != manifest["source_trajectory_sha256"]:
        raise ValueError("Language source trajectory mismatch")
    candidates = []
    with (source / "trajectories.jsonl").open() as stream:
        for line in stream:
            value = json.loads(line)
            if value["policy_id"] == "uniform_budget":
                candidates.append(value)
    candidates.sort(
        key=lambda r: hashlib.sha256(
            f"{r['episode_id']}:{r['seed']}:{r['step']}".encode()
        ).hexdigest()
    )
    selected = candidates[:64]
    expected_selection = [
        {k: row[k] for k in ("episode_id", "seed", "step", "canonical_sha256")} for row in selected
    ]
    if json.loads((path / "selection.json").read_text()) != expected_selection:
        raise ValueError("Language result-blind selection mismatch")
    for index, row in enumerate(rows):
        origin = selected[index // len(CONDITIONS)]
        if (
            row["condition"] != CONDITIONS[index % len(CONDITIONS)]
            or row["seed"] != 90101 + index // len(CONDITIONS)
            or canonical_hash(_validated_record(dict(row["canonical_record"])))
            != origin["canonical_sha256"]
        ):
            raise ValueError("Language canonical source or factorial cell mismatch")
    for row in rows:
        record = _validated_record(dict(row["canonical_record"]))
        expected = material(record, row["condition"], row["seed"])
        if json_hash(row) != json_hash(expected):
            raise ValueError("Language corpus deterministic replay mismatch")
        for view in ("vector", "language"):
            if decode_material(row[view], view) != row["transformed_record"]:
                raise ValueError("Matched information equivalence failed")
    if len(rows) != manifest["materials"] or len(rows) != manifest["canonical_records"] * len(
        CONDITIONS
    ):
        raise ValueError("Missing corpus cells")
    return len(rows)


def run():
    require_supervisor()
    source = sorted((ROOT / "outputs/runs").glob("*_night_priors_*/manifest.json"))[-1].parent
    source_manifest = json.loads((source / "manifest.json").read_text())
    if source_manifest["status"] != "complete_local_unpublished" or source_manifest[
        "files"
    ] != file_inventory(source):
        raise ValueError("Source rollout incomplete or corrupted")
    candidates = [
        json.loads(line) for line in (source / "trajectories.jsonl").read_text().splitlines()
    ]
    candidates = [r for r in candidates if r["policy_id"] == "uniform_budget"]
    candidates.sort(
        key=lambda r: hashlib.sha256(
            f"{r['episode_id']}:{r['seed']}:{r['step']}".encode()
        ).hexdigest()
    )
    selected = candidates[:64]
    rows = [
        material(parse_vector(row["observation"]), condition, 90101 + i)
        for i, row in enumerate(selected)
        for condition in CONDITIONS
    ]
    path = (
        ROOT
        / "outputs/runs"
        / f"{utc_now()[:19].replace('-', '').replace(':', '')}Z_night_language_{uuid.uuid4().hex[:8]}"
    )
    path.mkdir(parents=True)
    write_jsonl(path / "materials.jsonl", rows)
    write_json(
        path / "selection.json",
        [
            {k: row[k] for k in ("episode_id", "seed", "step", "canonical_sha256")}
            for row in selected
        ],
    )
    write_json(
        path / "manifest.json",
        {
            "artifact_type": "no_llm_controlled_language_materials_v1",
            "status": "complete_local_unpublished",
            "canonical_records": len(selected),
            "materials": len(rows),
            "conditions": CONDITIONS,
            "environment": environment_provenance(),
            "source_run": source.relative_to(ROOT).as_posix(),
            "source_trajectory_sha256": sha256(source / "trajectories.jsonl"),
            "selection": "first64_sha256_uniform_episode_seed_step_no_outcome_selection",
            "seed_rule": "90101_plus_canonical_index",
            "no_real_clinical_language_claim": True,
            "files": file_inventory(path),
        },
    )
    print(f"NIGHT LANGUAGE {path} replayed={validate(path)}")


if __name__ == "__main__":
    run()
