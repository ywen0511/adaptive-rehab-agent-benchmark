"""Reproduce this receiving review; reads artifacts, never executes their source.

This report-local audit is not a raw-study validator or a replacement for one.
Run from the code checkout, with an explicit pinned evidence checkout and fresh out.
"""

import argparse
import hashlib
import importlib.metadata
import json
import math
import platform
import re
import subprocess
from pathlib import Path

from evidence_audit.evidence_bundle import read_json, validate
from rehab_benchmark.delivery import SECRET_PATTERNS, checked

COMMIT = "287ed0dd8aaf714f1003ebc04291381ef93758ce"
TRANSFER = "0f7fbec9eb7dd218848ff0bf432087f9a1585ff33f91790ab1d614a627968ead"
GENUINE = "aa41e84c8c9596f7bf0f805af36f4663a2eb05581cd603b860ee89669e8607f6"
PDF = "180a0b58f153fcaba11b8b45e9276fef6247c6c4446c5c8d7189bfc6aa24c038"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def audit(root):
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != COMMIT:
        raise ValueError("Wrong evidence commit")
    manifest = root / "TRANSFER_MANIFEST.json"
    if sha(manifest) != TRANSFER:
        raise ValueError("Wrong transfer manifest bytes")
    m = read_json(manifest)
    rows = m["files"]
    if len(rows) != 121 or m["file_count"] != 121:
        raise ValueError("Unexpected transfer count")
    seen, size, inventory = set(), 0, []
    for e in rows:
        name = "payload/" + e["payload_path"]
        if name in seen:
            raise ValueError("Duplicate transfer path")
        seen.add(name)
        p = checked(root, name)
        actual = sha(p)
        if p.stat().st_size != e["size_bytes"] or actual != e["sha256"]:
            raise ValueError("Transfer mismatch: " + name)
        # All received files are <=9.8 MB, established before this bounded scan.
        if p.stat().st_size > 16 * 1024**2:
            raise ValueError("Unexpected large received file")
        if any(pattern.search(p.read_bytes()) for pattern in SECRET_PATTERNS):
            raise ValueError("Credential-shaped content; bytes not printed")
        inventory.append(dict(path=name, size_bytes=p.stat().st_size, sha256=actual))
        size += e["size_bytes"]
    actual_paths = set()
    for p in (root / "payload").rglob("*"):
        if p.is_symlink():
            raise ValueError("Symlink refused")
        if p.is_file():
            actual_paths.add(p.relative_to(root).as_posix())
    if seen != actual_paths or size != 25_758_964 or size != m["total_bytes"]:
        raise ValueError("Payload membership/total mismatch")
    bundle = root / "payload/bundle_root"
    validated = validate(bundle, root / "payload/genuine_manifest_01.json", GENUINE)
    if sha(bundle / "paper_v4/main.pdf") != PDF:
        raise ValueError("Wrong paper PDF")
    receipt = bundle / "receipts"
    fixed = read_json(receipt / "fixed_acceptance.json", role_receipt=True)
    agg = read_json(receipt / "aggregate_acceptance.json", role_receipt=True)
    asset = read_json(receipt / "asset_acceptance.json", role_receipt=True)
    figure = read_json(receipt / "figure_candidate_receipt.json", role_receipt=True)
    coord = read_json(receipt / "figure_coordinates.json", role_receipt=True)
    bound_assets = []
    for e in asset["assets"]:
        actual = sha(checked(bundle / "paper_v4", e["path"]))
        if not actual == e["regenerated_sha256"] == e["manuscript_sha256"]:
            raise ValueError("Asset receipt does not bind delivered paper")
        bound_assets.append(dict(path=e["path"], sha256=actual))
    structure = asset["structure"]["source_sha256"]
    if any(sha(checked(bundle / "paper_v4", p)) != h for p, h in structure.items()):
        raise ValueError("Asset structural-source hash mismatch")
    summary_hash = agg["checked_tables"]["closed_loop_summary"]["sha256"]
    if summary_hash != figure["input_sha256"] or summary_hash != coord["csv_sha256_from_receipt"]:
        raise ValueError("Summary receipt anchors disagree")
    if (
        sha(bundle / "paper_v4/figures/fig_default_swap.pdf")
        != figure["outputs"]["fig_default_swap.pdf"]
    ):
        raise ValueError("Figure PDF hash mismatch")
    checks = {(r["model"], r["default"]): r for r in coord["checks"]}
    if len(checks) != 36 or len(figure["plotted_series"]) != 9 or figure["synthetic"] is not False:
        raise ValueError("Figure panel coverage differs")
    defaults = ["uniform", "balanced", "random", "minimum"]
    spreads, tex_checks = {}, []
    table = (bundle / "paper_v4/tables/default_swap.tex").read_text()
    for s in figure["plotted_series"]:
        if s["x"] != [0, 1, 2, 3] or len(s["y"]) != 4:
            raise ValueError("Figure x/y coverage differs")
        for pol, y in zip(defaults, s["y"]):
            c = checks[s["model_id"], pol]
            if (
                not math.isfinite(y)
                or y <= 0
                or abs(y - c["plotted"]) > 1e-9
                or abs(y - c["historical_x1000"]) > 1e-9
            ):
                raise ValueError("Coordinate receipts disagree")
        line = next(x for x in table.splitlines() if x.startswith(s["label"] + " &"))
        printed = [float(v.strip()) for v in line.split("&")[1:5]]
        if printed != [float(f"{v:.2f}") for v in s["y"]]:
            raise ValueError("Table differs from delivered coordinates")
        ratio = max(s["y"]) / min(s["y"])
        spreads[s["label"]] = ratio
        printed_ratio = float(re.match(r"\s*([0-9.]+)", line.split("&")[5])[1])
        if printed_ratio != float(f"{ratio:.1f}"):
            raise ValueError("Table spread disagrees")
        tex_checks.append(s["label"])
    counts = {
        k: sum(v[k] for v in fixed["models"].values())
        for k in (
            "first_attempts",
            "conditional_repairs",
            "journal_rows",
            "unscheduled_or_uncertain",
        )
    }
    tracked = (
        subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode().split("\0")
    )
    return dict(
        schema="github_receiving_review_v1",
        status="listed_bytes_and_internal_bindings_verified",
        evidence_commit=head,
        transfer_manifest_sha256=TRANSFER,
        payload_files=len(rows),
        payload_bytes=size,
        original_bundle_validation=validated,
        inventory=inventory,
        all_tracked_file_sha256={p: sha(root / p) for p in tracked if p},
        bound_paired_assets=bound_assets,
        bound_tex_sources=len(structure),
        coordinate_count=36,
        table_model_rows_checked=tex_checks,
        spread_by_model=spreads,
        maximum_default_spread=max(spreads.values()),
        fixed_receipt_counts=counts,
        aggregate_checked_table_digests=agg["checked_tables"],
        fixed_aggregate_digests=fixed["aggregate_checks"],
        raw_input_hashes_listed=len(agg["input_sha256"]),
        source_csv_delivered=False,
        original_exclusions=agg["not_checked"],
        unfulfilled_delivery_reference="TRANSFER_REPORT.md is referenced but absent",
        figure_lineage=read_json(bundle / "paper_v4/figures/fig_floor_vs_models.lineage.json"),
        limitation="Receipt binding/internal arithmetic only; no raw replay, empirical re-estimation, literature verification or historical runtime authentication.",
        environment=dict(
            python=platform.python_version(),
            platform=platform.platform(),
            packages={d.metadata["Name"]: d.version for d in importlib.metadata.distributions()},
        ),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    if a.out.exists() or a.out.resolve().is_relative_to(a.evidence.resolve()):
        ap.error("Use a fresh output outside the evidence checkout")
    result = audit(a.evidence.resolve())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "status",
                    "payload_files",
                    "payload_bytes",
                    "maximum_default_spread",
                    "fixed_receipt_counts",
                )
            }
        )
    )
