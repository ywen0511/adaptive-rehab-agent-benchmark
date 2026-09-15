"""Aggregate, non-identifying report tables from restricted Stage A outputs."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import pandas as pd

from followup24.audit_evidence import EVAL_RUNS, write_json


def action_sources(audit: Path, report: Path):
    items = pd.concat([pd.read_parquet(p) for p in sorted(audit.glob("items_*.parquet"))], ignore_index=True)
    llm = items[items["policy_id"].str.startswith("llm_")]
    rows = []
    for (run, pol, rep), g in llm.groupby(["run", "policy_id", "representation"]):
        c = g[g["complete"]]
        steps = g["visits_completed"].sum()
        tok = {k: int(g[k].fillna(0).sum()) for k in g.columns if k.startswith("tokens_")}
        calls = tok.get("tokens_calls_first", 0) + tok.get("tokens_calls_repair", 0)
        rows.append({
            "run": run, "policy_id": pol, "representation": rep, "complete_rollouts": len(c),
            "incomplete_rollouts": int((~g["complete"]).sum()), "patients": int(c["patient_cluster"].nunique()),
            "episodes": int(c["episode_key"].nunique()), "step_rows": int(steps),
            "share_steps_executed_first_attempt": g["steps_first"].sum() / steps,
            "share_steps_executed_repair": g["steps_repair"].sum() / steps,
            "share_steps_executed_uniform_fallback": g["steps_fallback"].sum() / steps,
            "first_attempt_invalid_rate": g["first_invalid_steps"].sum() / g["llm_steps"].sum(),
            "regret_mean_complete": c["regret"].mean(),
            "regret_part_first_attempt_actions": c["loss_first"].mean(),
            "regret_part_repair_actions": c["loss_repair"].mean(),
            "regret_part_fallback_actions": c["loss_fallback"].mean(),
            "first_calls": tok.get("tokens_calls_first", 0), "repair_calls": tok.get("tokens_calls_repair", 0),
            "input_tokens_first": tok.get("tokens_input_first", 0), "output_tokens_first": tok.get("tokens_output_first", 0),
            "input_tokens_repair": tok.get("tokens_input_repair", 0), "output_tokens_repair": tok.get("tokens_output_repair", 0),
            "total_tokens_including_repair": sum(tok.get(k, 0) for k in ("tokens_input_first", "tokens_output_first",
                                                                           "tokens_input_repair", "tokens_output_repair")),
            "mean_total_tokens_per_call_including_repair": (sum(tok.get(k, 0) for k in ("tokens_input_first", "tokens_output_first", "tokens_input_repair", "tokens_output_repair")) / calls) if calls else None,
            "tool_recommendation_executed_share": (g["tool_copy_steps"].sum() / g["llm_steps"].sum()) if pol == "llm_tool" else None,
        })
    df = pd.DataFrame(rows)
    df.to_csv(report / "llm_action_sources.csv", index=False)
    return df


def code_segments(audit: Path, report: Path):
    rec = json.loads((audit / "code_reconciliation.json").read_text())
    rows = [{k: s[k] for k in ("run", "shard", "snapshot", "lsf_job", "rc", "matches_saved_provenance", "agents_py",
                               "runner_py", "llm_vllm_py")} | {"steps": ",".join(map(str, s["steps_with_items"]))}
            for s in rec["segments"]]
    for j in rec["jobs"]:
        if j["run_dir"] in ("eval_v1_primary_nonllm", "eval_v1_primary_rl"):
            rows.append({"run": j["run_dir"], "shard": 0, "snapshot": j["snapshot"], "lsf_job": j["lsf_job"], "rc": j["rc"],
                         "matches_saved_provenance": "matched_by_lsf_job (command has no --shard)",
                         "agents_py": j["code"].get("fullstudy/agents.py"), "runner_py": j["code"].get("fullstudy/runner.py"),
                         "llm_vllm_py": j["code"].get("fullstudy/llm_vllm.py"),
                         "steps": ",".join(str(s["step"]) for s in j["steps"] if s["items"] > 0)})
    pd.DataFrame(rows).to_csv(report / "code_segments.csv", index=False)


def evidence_inventory(audit: Path, report: Path, cov: pd.DataFrame):
    files = json.loads((audit / "inventory_files.json").read_text())
    layouts = {l["run"]: l for l in json.loads((audit / "eval_layouts.json").read_text())}
    recompute = {r: json.loads((audit / f"recompute_{r}.json").read_text()) for r in EVAL_RUNS if (audit / f"recompute_{r}.json").exists()}
    out = []
    for entry in files:
        status = collections.Counter(f.get("status", "present") for f in entry["files"])
        run = entry["run"]
        item = {"run": run, "files": len(entry["files"]), "bytes": sum(f["bytes"] for f in entry["files"]),
                "file_status_counts": dict(status), "inventory_sha256_listing": "outputs/runs/<run_id>/audit/inventory_files.json"}
        if run in layouts:
            lay = layouts[run]
            item["shards_present"] = sorted(int(s) for s in lay["shards"])
            item["missing_shards"] = lay["missing_shards"]
            item["manifest_status_by_shard"] = {s: v["manifest_status"] for s, v in lay["shards"].items()}
        if run in recompute:
            r = recompute[run]
            c = cov[cov["run"] == run]
            item["classification"] = ("verified_partial" if c["complete_items"].sum() < c["expected_items"].sum() else "verified")
            item["recomputed_step_rows"] = r["rows_checked"]
            item["discrepancies_excluding_info"] = {k: v for k, v in r["discrepancies"].items() if not k.startswith("info_")}
            item["expected_rollouts"] = int(c["expected_items"].sum())
            item["complete_rollouts"] = int(c["complete_items"].sum())
            item["incomplete_rollouts"] = int(c["incomplete_items"].sum())
            item["not_attempted_rollouts"] = int(c["not_attempted_items"].sum())
        elif any(s == "corrupt" for s in status):
            item["classification"] = "corrupt"
        elif run.startswith("eval_v1_sens") or run.startswith("eval_v1_stationary"):
            item["classification"] = "present_hash_and_gzip_verified_not_semantically_recomputed"
        else:
            item["classification"] = "present_hash_verified_not_semantically_recomputed"
        out.append(item)
    unavailable = [
        {"artifact": "uploaded study_code agents.py/runner.py/llm_vllm.py as main-run provenance", "classification": "mismatch_explained",
         "detail": "uploaded files equal the v2 ablation job snapshots; main-run versions recovered from GM jobs/ snapshots"},
        {"artifact": "model weights (Qwen3-8B) SHA-256 manifest", "classification": "present_not_rehashed_this_run",
         "detail": "manifest hash recorded in run manifests; weights were not re-read in this CPU-only follow-up"},
        {"artifact": "v1 LLM repair conversations", "classification": "partially_available",
         "detail": "raw repair replies and token counts saved; full repair request text is reconstructible from the saved first request, saved raw first reply and the recorded repair template, but was not saved verbatim"},
        {"artifact": "adaptive-rehab-runs@01850577 GM GPU results", "classification": "unavailable_by_design",
         "detail": "the HF runs dataset does not contain GM GPU results; nothing from this study was uploaded"},
    ]
    write_json(report / "EVIDENCE_INVENTORY.json", {"run_id": "followup24_v1_20260914T041103Z", "study_root": "operator-supplied GM filer path (restricted)",
                                                    "runs": out, "additional_artifacts": unavailable, "remote_revision": None})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args(argv)
    stage_a = args.report / "stageA"
    df = action_sources(args.audit, stage_a)
    code_segments(args.audit, stage_a)
    evidence_inventory(args.audit, args.report, pd.read_csv(stage_a / "coverage.csv"))
    print(df.to_string())


if __name__ == "__main__":
    main()
