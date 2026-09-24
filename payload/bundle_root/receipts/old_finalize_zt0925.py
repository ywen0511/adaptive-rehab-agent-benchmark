#!/usr/bin/env python
"""Hashes, privacy classification and resource summary for the real-evidence run."""
import hashlib, json, sys, time
from pathlib import Path

W = Path("/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/arb_real_evidence_finish")
RUNID = sys.argv[1]
O = W / "outputs/receiving_acceptance" / RUNID
RP = W / "reports/receiving_acceptance" / RUNID


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def tree(root):
    files = [p for p in root.rglob("*") if p.is_file()]
    h = hashlib.sha256()
    for p in sorted(files):
        h.update(f"{p.relative_to(root)}\0{p.stat().st_size}\0{sha(p)}\n".encode())
    return {"files": len(files), "bytes": sum(p.stat().st_size for p in files),
            "tree_sha256": h.hexdigest()}


lines = [f"# MANIFEST.sha256 — {RUNID}",
         f"# generated {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
         "# Sanitized report files listed individually; restricted trees by digest only.", ""]
sanitized = []
for p in sorted(RP.rglob("*")):
    if p.is_file() and p.name != "MANIFEST.sha256":
        rel = f"reports/receiving_acceptance/{RUNID}/{p.relative_to(RP)}"
        lines.append(f"{sha(p)}  {rel}")
        sanitized.append(rel)

lines += ["", "# --- restricted outputs (never published) ---"]
restricted = []
for child in sorted(O.iterdir()):
    rel = f"outputs/receiving_acceptance/{RUNID}/{child.name}"
    restricted.append(rel)
    if child.is_dir():
        d = tree(child)
        lines.append(f"{d['tree_sha256']}  RESTRICTED-TREE:{child.name}  "
                     f"files={d['files']} bytes={d['bytes']}")
    else:
        lines.append(f"{sha(child)}  RESTRICTED:{rel}")
(RP / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")

rows = [json.loads(l) for l in (RP / "checks" / "resources.jsonl").read_text().splitlines() if l.strip()]
summary = {
    "run_id": RUNID,
    "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "gpu_jobs": 0, "gpu_seconds": 0, "model_calls": 0,
    "monetary_cost": "unknown — no paid service used; cluster time is not itemised to this account",
    "supervised_checks": len(rows),
    "timeout_seconds_per_check": 600, "rss_limit_bytes": 2147483648,
    "total_supervised_seconds": round(sum(r["seconds"] for r in rows), 1),
    "max_peak_rss_mib": round(max(r["peak_tree_rss_bytes"] for r in rows) / 2**20, 1),
    "any_cap_exceeded": any(r["seconds"] > 600 or r["peak_tree_rss_bytes"] > 2147483648 for r in rows),
    "all_returncodes_zero": all(r["returncode"] == 0 for r in rows),
    "checks": [{"label": r["label"], "returncode": r["returncode"],
                "seconds": round(r["seconds"], 1),
                "peak_rss_mib": round(r["peak_tree_rss_bytes"] / 2**20, 1),
                "numerical_threads": r["numerical_threads"]} for r in rows],
}
(RP / "RESOURCE_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n")

(RP / "PRIVACY_CLASSIFICATION.json").write_text(json.dumps({
    "run_id": RUNID,
    "sanitized_count": len(sanitized), "restricted_count": len(restricted),
    "sanitized_destination": "private GitHub ywen0511/adaptive-rehab-agent-benchmark, "
                             "only after separate owner authorization",
    "restricted_destination": "private HF adaptive-rehab-research/adaptive-rehab-runs "
                              "(raw runs, traces) and -inputs (frozen inputs), "
                              "only after separate owner authorization",
    "explicitly_restricted": [
        "evidence_copy (2.1 GB raw runs and atlas)",
        "aggregate_all/baseline_trace.restricted.jsonl (six default-policy replays)",
        "COVERAGE.restricted.json", "fixed_history_acceptance.json (input paths/hashes)",
        "corrected_selection, corrected_flips (patient-derived rows)",
        "quarantine_duplicate_invocations", "drift_*.json (state dumps)"],
    "transferred_this_run": "none — no commit, push, merge, PR or upload occurred",
    "sanitized": sanitized, "restricted": restricted,
}, indent=2) + "\n")

print(f"sanitized files: {len(sanitized)}   restricted entries: {len(restricted)}")
print(f"checks: {len(rows)}  total={summary['total_supervised_seconds']}s  "
      f"max_rss={summary['max_peak_rss_mib']}MiB  cap_exceeded={summary['any_cap_exceeded']}  "
      f"all_rc0={summary['all_returncodes_zero']}")
