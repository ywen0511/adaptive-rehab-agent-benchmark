"""Stage the branch report and the GitHub Release assets for a sealed run; restore-test the checkpoints.

  python -m icaps27.package --run outputs/runs/<id> --report reports/runs/<id> --assets <dir>

Public-data rule (repository is public): no per-patient simulator parameters, real visit-gap schedules, filled
prompts (which contain gap histories), source episode/patient identifiers or environment seeds derived from
them. Everything else needed to audit, re-score and resume is exported under run-scoped case ids; omissions are
listed in INVENTORY.json with the reason and where the restricted copy lives.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import shutil
import sqlite3
import tarfile
from pathlib import Path

import numpy as np

from icaps27 import population as pop
from icaps27 import reviewers as rv
from icaps27 import timing as tm
from icaps27.analysis import BOOT, BOOT_SEED, MODELS, SHORT, boot_index, journal_rows
from icaps27.cpu_study import DEPTHS, QUOTAS, REVIEWER_DEPTH, Frozen, prepare
from icaps27.gpu_worker import ARMS, safe
from rehab_benchmark.delivery import SECRET_PATTERNS

SUMMARY_TO_REPORT = ["results.json", "test_cases.csv", "test_ceilings.csv", "closed_loop_episodes.csv", "common_state_rows.csv",
                     "advice_rows.csv", "timing_cv.csv", "calendar_cv.csv", "opportunity_concentration.json", "cpu_checks.json",
                     "gpu_plan_summary.json", "seal.json", "latency_cpu.json", "split_manifest.json", "frozen_settings.json",
                     "frozen_settings.sha256.json"]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def npdefault(o):
    return o.item() if isinstance(o, np.generic) else float(o)


def gz_json(path, value):
    with gzip.open(path, "wt") as f:
        json.dump(value, f, sort_keys=True, default=npdefault)


def gz_lines(path, rows):
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True, default=npdefault) + "\n")


def restore_test(run, frozen_path):
    """Rebuild every frozen state rule from the exported checkpoint and replay the test decisions."""
    run = Path(run)
    settings = json.loads(Path(frozen_path).read_text())
    data = pop.load_restricted(run / "private/population.json")
    cases, tabs = prepare(data, data["test_keys"])
    rows = {(r["case"], int(r["depth"]), int(r["calls"])): r for r in csv.DictReader(open(run / "summary/test_cases.csv"))}
    checked = mismatched = 0
    for key in data["test_keys"]:
        c, t = cases[key], tabs[key]
        for H in DEPTHS:
            for K in QUOTAS:
                fz = Frozen(settings, H, K)
                _, calls, _ = tm.run_state_rule(c, t[H], t[REVIEWER_DEPTH]["policy"], K, fz.model, fz.threshold, fz.names)
                checked += 1
                mismatched += " ".join(map(str, calls)) != rows[(data["run_ids"][key], H, K)]["state_call_visits"]
    # closed loop: re-score every exported trajectory and compare with the episode ledger
    eps = {(r["model"], r["arm"], r["case"]): float(r["gain_1e3"]) for r in csv.DictReader(open(run / "summary/closed_loop_episodes.csv"))}
    by_id = {data["run_ids"][k]: k for k in data["test_keys"]}
    rescored = bad = 0
    for m in MODELS:
        steps = {}
        for sh in sorted((run / "gpu" / safe(m)).glob("shard*")):
            for line in (sh / "steps.jsonl").read_text().splitlines():
                r = json.loads(line)
                steps[r["id"]] = r
        for arm in ARMS:
            for cid, key in by_id.items():
                c = cases[key]
                acts = [c.units.index(steps[f"cl/{arm}/{cid}/{v:02d}"]["executed_units"]) for v in range(16)]
                gain = (c.rollout(acts) - c.rollout(c.follow(tabs[key][3]["policy"]))) * 1000
                rescored += 1
                bad += abs(gain - eps[(SHORT[m], arm, cid)]) > 1e-9
    return {"state_rule_decisions_checked": int(checked), "state_rule_mismatches": int(mismatched),
            "closed_loop_episodes_rescored": int(rescored), "closed_loop_mismatches": int(bad),
            "checkpoint_sha256": sha(frozen_path), "passed": bool(mismatched == 0 and bad == 0)}


def oracle_diagnostics(run):
    data = pop.load_restricted(Path(run) / "private/population.json")
    cases, tabs = prepare(data, data["test_keys"])
    out = {}
    for key in data["test_keys"]:
        c, t = cases[key], tabs[key]
        rec = {"units": list(c.units), "initial_budget": c.B, "oracle_value_minus_base": {}, "depths": {}}
        for H in DEPTHS:
            base = t[H]["policy"]
            F, act, spent = c.ceilings(base, c.n)
            Fr, actr, spentr = c.ceilings(base, max(QUOTAS), t[REVIEWER_DEPTH]["policy"])
            b0 = c.rollout(c.follow(base))
            d = {"base_units": [c.units[j] for j in c.follow(base)],
                 "free_ceiling_1e3": [(F[0, k, c.B] - b0) * 1000 for k in range(c.n + 1)],
                 "reviewer_ceiling_1e3": [(Fr[0, k, c.B] - b0) * 1000 for k in range(max(QUOTAS) + 1)], "witnesses": {}}
            for K in (1, 2, 4, 16):
                acts, calls = c.witness(F, act, spent, K)
                d["witnesses"][f"free_K{K}"] = {"units": [c.units[j] for j in acts], "change_visits": calls}
            for K in QUOTAS:
                acts, calls = c.witness(Fr, actr, spentr, K)
                d["witnesses"][f"reviewer_K{K}"] = {"units": [c.units[j] for j in acts], "change_visits": calls}
            q = []
            b = c.B
            for v, j in enumerate(c.follow(base)):
                qs = c.qstar(v, b)
                q.append({"visit": v, "budget": int(b), "q_minus_base_1e3": [None if not np.isfinite(x) else (x - qs[j]) * 1000 for x in qs],
                          "top_two_gap_1e3": float(np.diff(np.sort(qs[np.isfinite(qs)])[-2:])[0] * 1000) if np.isfinite(qs).sum() > 1 else None})
                b -= c.units[j]
            d["base_path_qstar"] = q
            rec["depths"][str(H)] = d
        out[data["run_ids"][key]] = rec
    return out


def bootstrap_outputs(run):
    """Replicate means for every estimate in results.json that has an interval (same index set, same seed)."""
    run = Path(run)
    ids = sorted({r["case"] for r in csv.DictReader(open(run / "summary/test_cases.csv"))})
    idx = boot_index(len(ids))
    out = {"draws": BOOT, "seed": BOOT_SEED, "patients": ids, "replicates": {}}
    rows = list(csv.DictReader(open(run / "summary/test_cases.csv")))
    for H in DEPTHS:
        for K in QUOTAS:
            g = sorted((r for r in rows if (int(r["depth"]), int(r["calls"])) == (H, K)), key=lambda r: r["case"])
            for col in ("fixed_gain", "intake_gain", "state_gain", "random_exact_gain", "free_ceiling", "reviewer_ceiling"):
                v = np.array([float(r[col]) for r in g])
                out["replicates"][f"H{H}_K{K}/{col}"] = [round(x, 10) for x in v[idx].mean(1)]
    eps = list(csv.DictReader(open(run / "summary/closed_loop_episodes.csv")))
    for model in ("deeper_planner", "qwen", "llama"):
        for arm in ("json_random", "json_fixed", "json_state", "json_always", "english_state"):
            per = {}
            for r in eps:
                a = "json_random" if "_random_r" in r["arm"] else r["arm"]
                if r["model"] == model and a == arm:
                    per.setdefault(r["case"], []).append(float(r["gain_1e3"]))
            if per:
                v = np.array([np.mean(per[c]) for c in ids])
                out["replicates"][f"closed_loop/{model}/{arm}"] = [round(x, 10) for x in v[idx].mean(1)]
    return out


def sanitized_journals(run):
    rows = []
    for m in MODELS:
        for sh in sorted((Path(run) / "gpu" / safe(m)).glob("shard*")):
            meta, jr = journal_rows(sh / "journal.sqlite")
            for r in jr:
                rows.append({"model": m, "shard": sh.name, "id": r["id"], "state": r["state"],
                             "request_sha256": rv.request_sha(r["request"]), "allowed_doses": r["request"].get("allowed_doses"),
                             "reply": r["reply"]})
    return rows


def scan(paths, forbidden):
    problems = []
    for p in paths:
        raw = Path(p).read_bytes()
        blobs = [raw]
        if str(p).endswith(".gz"):
            blobs.append(gzip.decompress(raw))
        if str(p).endswith(".tar.gz"):
            with tarfile.open(p) as tf:
                blobs += [tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()]
        for b in blobs:
            if any(pt.search(b) for pt in SECRET_PATTERNS):
                problems.append(f"credential-shaped content: {Path(p).name}")
            for token in forbidden:
                if token.encode() in b:
                    problems.append(f"restricted identifier in {Path(p).name}")
                    break
    return sorted(set(problems))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--assets", type=Path, required=True)
    ap.add_argument("--extra", type=Path, nargs="*", default=[], help="extra report files (copied flat into report/)")
    a = ap.parse_args()
    run, rep, A = a.run, a.report, a.assets
    rid = rep.name
    for d in (rep, A):
        if d.exists() and any(d.iterdir()):
            raise SystemExit(f"refusing to write into non-empty {d}")
        d.mkdir(parents=True, exist_ok=True)
    S = run / "summary"
    (rep / "results").mkdir()
    for name in SUMMARY_TO_REPORT:
        shutil.copy2(S / name, rep / "results" / name)
    with gzip.open(S / "classical_trace_H3_K2.csv.gz", "rt") as f:
        (rep / "results/classical_trace_H3_K2.csv").write_text(f.read())
    shutil.copy2(S / "latency_cpu_rows.csv", rep / "results/latency_cpu_rows.csv")
    for m in MODELS:
        lat = json.loads((run / "gpu" / safe(m) / "latency/latency.json").read_text())
        (rep / "results" / f"latency_gpu_{SHORT[m]}.json").write_text(json.dumps(lat, indent=1, sort_keys=True))
        for sh in sorted((run / "gpu" / safe(m)).glob("shard*")):
            ident = json.loads((sh / "identity.json").read_text())
            (rep / "results" / f"worker_{SHORT[m]}_{sh.name}.json").write_text(json.dumps(
                {"identity": ident, "done": json.loads((sh / "done.json").read_text())}, indent=1, sort_keys=True))
    for name in ("ETA.json", "exit_codes.txt"):
        shutil.copy2(run / "gpu/logs" / name, rep / "results" / name)
    for p in a.extra:
        shutil.copy2(p, rep / p.name)
    (rep / "code/icaps27").mkdir(parents=True)
    for p in sorted(Path("icaps27").glob("*")):
        if p.suffix in (".py", ".sh"):
            shutil.copy2(p, rep / "code/icaps27" / p.name)
    (rep / "paper/figures").mkdir(parents=True)
    (rep / "paper/generated").mkdir()
    for name in ("main.tex", "supplement.tex", "main.pdf", "supplement.pdf", "references.bib"):
        shutil.copy2(Path("paper") / name, rep / "paper" / name)
    for p in sorted(Path("paper/figures").glob("*")):
        if p.suffix in (".pdf", ".py"):
            shutil.copy2(p, rep / "paper/figures" / p.name)
    for p in sorted(Path("paper/generated").glob("*")):
        shutil.copy2(p, rep / "paper/generated" / p.name)
    # ---------------- restore test of the trigger/calendar checkpoint as it will be released
    ck = A / f"{rid}-trigger-checkpoint.json"
    shutil.copy2(S / "frozen_settings.json", ck)
    restore = restore_test(run, ck)
    (rep / "results/restore_test.json").write_text(json.dumps(restore, indent=1, sort_keys=True, default=npdefault))
    if not restore["passed"]:
        raise SystemExit(f"restore test failed: {restore}")
    # ---------------- release assets
    steps = []
    for m in MODELS:
        for sh in sorted((run / "gpu" / safe(m)).glob("shard*")):
            for line in (sh / "steps.jsonl").read_text().splitlines():
                steps.append({"model": m, "shard": sh.name, **json.loads(line)})
    gz_lines(A / f"{rid}-closed-loop-steps.jsonl.gz", steps)
    gz_lines(A / f"{rid}-reviewer-journals.jsonl.gz", sanitized_journals(run))
    for name, src in (("classical-episodes.csv.gz", "test_cases.csv"), ("closed-loop-episodes.csv.gz", "closed_loop_episodes.csv"),
                      ("common-state-rows.csv.gz", "common_state_rows.csv"), ("advice-rows.csv.gz", "advice_rows.csv"),
                      ("classical-trace-H3-K2.csv.gz", "classical_trace_H3_K2.csv.gz"), ("latency-cpu-rows.csv.gz", "latency_cpu_rows.csv")):
        data = (S / src).read_bytes()
        (A / f"{rid}-{name}").write_bytes(data if src.endswith(".gz") else gzip.compress(data))
    gz_json(A / f"{rid}-oracle-diagnostics.json.gz", oracle_diagnostics(run))
    gz_json(A / f"{rid}-bootstrap.json.gz", bootstrap_outputs(run))
    gz_json(A / f"{rid}-latency-gpu.json.gz", {m: json.loads((run / "gpu" / safe(m) / "latency/latency.json").read_text()) for m in MODELS})
    plan = json.loads((run / "private/gpu_plan.json").read_text())
    split = json.loads((S / "split_manifest.json").read_text())
    settings = json.loads((S / "frozen_settings.json").read_text())
    gz_json(A / f"{rid}-splits-and-folds.json.gz", {
        "test_case_ids": split["test_case_ids"], "dev_case_fold_map": settings["fold_map"], "exclusion_ledger": split["exclusion_ledger"],
        "grid_mapping": split["grid_mapping"], "task_mix": {"test": split["test_task_mix"], "dev": split["dev_task_mix"]},
        "digests": {k: split[k] for k in ("test_key_digest", "dev_key_digest", "historical_panel_digests", "prior_digest", "simulator_inputs")}})
    gz_json(A / f"{rid}-rng-state.json.gz", {
        "random_calendar_draws": plan["closed_loop"]["random_draws"], "fixed_calendar_H3_K2": plan["closed_loop"]["fixed_calendar"],
        "bootstrap": {"draws": BOOT, "seed": BOOT_SEED}, "decoding_seed": 0, "role_hash_namespace": pop.NAMESPACE,
        "env_seed_rule": "followup24.permissions.typed_seed('icaps27','env',<restricted episode key>) -- values omitted (derived from restricted keys)"})
    ident = json.loads((run / "gpu" / safe(MODELS[0]) / "shard0/identity.json").read_text())
    gz_json(A / f"{rid}-configs-and-templates.json.gz", {
        "template": rv.template_text(), "backends": {m: json.loads((run / "gpu" / safe(m) / "shard0/identity.json").read_text())["backend"] for m in MODELS},
        "frozen_settings": settings, "worker_identity_example": ident,
        "model_manifests": {m: json.loads((run / "private/models" / f"{safe(m)}.json").read_text()) for m in MODELS},
        "gpu_env_freeze": Path("/data/rtxw01/nbak/robot_intel/kztrgg/envs/icaps27_gpu.freeze.txt").read_text()})
    # logs: CPU stages, worker logs, smoke/resume test ledgers (replies and executed actions only)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for p in sorted((run / "gpu/logs").glob("*")):
            tf.add(p, arcname=f"gpu_logs/{p.name}")
        for p in sorted(Path("../icaps27_ops/logs").rglob("*.log")):
            tf.add(p, arcname=f"cpu_logs/{p.relative_to('../icaps27_ops/logs')}")
        for d in sorted((run / "gpu_smoke").glob("*_*")):
            if d.is_dir():
                tf.add(d / "steps.jsonl", arcname=f"smoke/{d.name}/steps.jsonl")
                tf.add(d / "done.json", arcname=f"smoke/{d.name}/done.json")
    (A / f"{rid}-logs.tar.gz").write_bytes(buf.getvalue())
    # ---------------- scans
    data = pop.load_restricted(run / "private/population.json")
    forbidden = set(data["dev_keys"] + data["test_keys"]) | {e.patient_cluster for e in data["episode_objects"].values()} | {"atlas" + "_patient_", "atlas" + "_0"}  # split so this file does not match itself
    files = sorted(A.iterdir()) + sorted(p for p in rep.rglob("*") if p.is_file())
    problems = scan(files, forbidden)
    if problems:
        raise SystemExit(f"scan failed: {problems}")
    names = sorted(p.name for p in A.iterdir())
    (rep / "RELEASE_FILES").write_text("\n".join(names) + "\n")
    inventory = {"release_assets": {n: {"bytes": (A / n).stat().st_size, "sha256": sha(A / n)} for n in names},
                 "restore_order": ["trigger-checkpoint.json", "rng-state.json.gz", "splits-and-folds.json.gz", "configs-and-templates.json.gz",
                                   "reviewer-journals.jsonl.gz", "closed-loop-steps.jsonl.gz"],
                 "omitted": {
                     "per-patient simulator parameters and visit-gap schedules": "restricted source-derived inputs; restore from the private HF dataset pinned in configs/remotes.json and rebuild with icaps27.cpu_study freeze (deterministic)",
                     "filled prompts and full SQLite journals": "requests embed observed gap/outcome histories; kept on the producing filer under outputs/runs/<id>/gpu/*/journal.sqlite; the released journal keeps request SHA-256, legal-dose list and the complete reply",
                     "environment seeds and episode keys": "derived from restricted atlas keys; reproduced by icaps27.cpu_study from the private inputs",
                     "model weights": "no model was trained; upstream revisions and per-file SHA-256 manifests are in configs-and-templates.json.gz"},
                 "conditions": {"classical": "H in {1,3,5} x K in {1,2,4}: random(exact and 8 draws), fixed, intake, state; H3K2 ablations; always-review; full planner",
                                "gpu": "2 models x 12 closed-loop arms x 32 patients; common-state 64 histories x 2 views x 2 queries; advice 179 histories x 2 views x 4 queries",
                                "unsuccessful_attempts": "smoke attempt 1 failed before any request (Triton could not compile with system Python headers); logs in logs.tar.gz cpu_logs/failed_smoke1; no request was journaled"},
                 "scan": {"credential_patterns": "rehab_benchmark.delivery.SECRET_PATTERNS", "restricted_identifiers_checked": len(forbidden), "problems": problems}}
    (rep / "INVENTORY.json").write_text(json.dumps(inventory, indent=1, sort_keys=True, default=npdefault))
    print(json.dumps({"assets": len(names), "bytes": sum(v["bytes"] for v in inventory["release_assets"].values()), "restore": restore}, indent=1, default=npdefault))


if __name__ == "__main__":
    main()
