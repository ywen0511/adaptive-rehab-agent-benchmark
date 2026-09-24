"""Exploratory memory/input-shape check: hash-heavy synthetic receipt, not real evidence."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from evidence_audit.evidence_bundle import read_json  # noqa: E402
from evidence_audit.report_manifest import digest  # noqa: E402


def main():
    out = ROOT / "outputs/receipt_delivery/hash_heavy_receipt"
    out.mkdir(parents=True, exist_ok=False)
    value = dict(
        synthetic=True,
        input_sha256={
            f"synthetic/input_{i:06d}.json": hashlib.sha256(str(i).encode()).hexdigest()
            for i in range(50_000)
        },
        padding="",
    )
    size = 9_785_830
    value["padding"] = "x" * (size - len(json.dumps(value).encode()))
    path = out / "aggregate_acceptance.synthetic.json"
    with path.open("x") as f:
        json.dump(value, f)
    assert path.stat().st_size == size
    initial = digest(path)
    loaded = read_json(path, role_receipt=True)
    assert loaded == value and digest(path) == initial
    try:
        read_json(path)
    except ValueError as exc:
        assert "control file exceeds 8 MiB" in str(exc)
    else:
        raise AssertionError("Control limit silently relaxed")
    result = dict(
        status="synthetic_shape_check_pass",
        exploratory=True,
        reason="Tests a hash-heavy object, supplementing padding-only boundary unit tests",
        input_bytes=size,
        synthetic_hash_entries=50_000,
        input_sha256=initial,
        input_path=str(path.relative_to(ROOT)),
        receipt_read="pass",
        control_read="expected refusal",
        empirical_acceptance="not_performed",
        bytes_unchanged=True,
    )
    with (REPORT / "LARGE_RECEIPT_CHECK.json").open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["status"])


if __name__ == "__main__":
    main()
