"""Stage A evidence audit for followup24_v1 (CPU only, streaming, no model calls).

All locations are explicit CLI arguments. Historical files are opened read-only; nothing
under the GM study root is modified. `.pt` checkpoints are hashed, never deserialized.
Restricted per-item outputs go to --out (outputs/runs/<run_id>/audit); reports get
aggregates only.
"""

from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np

from rehab_benchmark.environment import Episode, Record, parse_action, stream
from rehab_benchmark.model import Parameters, dose_power, generate_step
from rehab_benchmark.policies import exact_oracle, learning_weights
from rehab_benchmark.representations import canonical_hash, render_language, render_vector

EVAL_RUNS = ("eval_v1_primary_nonllm", "eval_v1_primary_rl", "eval_v1_primary_llm",
             "eval_v2_abl_repair_none", "eval_v2_abl_constrained")
LLM_POLICIES = ("llm_direct", "llm_pure_icl", "llm_tool", "llm_retrieval")
STEP_FILE = re.compile(r"^(rows|calls)_shard(\d+)_step(\d+)\.jsonl\.gz$")


def sha256_file(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=1, sort_keys=True, allow_nan=False, default=str))
    tmp.replace(path)


# ---------------------------------------------------------------- A1 inventory

def gzip_lines(path):
    """Full decompression (CRC-checked) and newline count; JSON parsing happens in recompute."""
    n, tail = 0, b""
    with gzip.open(path, "rb") as f:
        while block := f.read(1 << 24):
            n += block.count(b"\n")
            tail = (tail + block)[-65536:]
    last = tail.rstrip(b"\n").rsplit(b"\n", 1)[-1]
    if last:
        json.loads(last)
    return n


def inventory(study_root: Path, out: Path):
    runs, items = study_root / "runs", []
    for run in sorted(p for p in runs.iterdir()):
        entry = {"run": run.name, "files": []}
        if run.is_file():
            entry["kind"] = "file"
            entry["files"].append({"path": run.name, "bytes": run.stat().st_size, "sha256": sha256_file(run)})
            items.append(entry)
            continue
        for f in sorted(run.rglob("*")):
            if not f.is_file():
                continue
            rec = {"path": str(f.relative_to(runs)), "bytes": f.stat().st_size, "sha256": sha256_file(f)}
            if f.name.endswith(".jsonl.gz"):
                try:
                    rec["lines"], rec["status"] = gzip_lines(f), "verified_parse"
                except Exception as exc:  # corrupt evidence is recorded, never repaired
                    rec["status"], rec["error"] = "corrupt", type(exc).__name__
            elif f.suffix == ".json":
                try:
                    json.loads(f.read_text())
                    rec["status"] = "verified_parse"
                except Exception as exc:
                    rec["status"], rec["error"] = "corrupt", type(exc).__name__
            elif f.suffix == ".pt":
                rec["status"] = "present_hash_only_not_deserialized"
            else:
                rec["status"] = "present"
            entry["files"].append(rec)
        items.append(entry)
    write_json(out / "inventory_files.json", items)
    return items


def expected_eval_layout(run_dir: Path):
    manifests = sorted(run_dir.glob("manifest_shard*.json"))
    report = {"run": run_dir.name, "shards": {}}
    for m in manifests:
        man = json.loads(m.read_text())
        shard = int(man["args"]["shard"])
        report["num_shards"] = int(man["args"]["num_shards"])
        steps = {}
        for kind in ("rows", "calls"):
            for f in run_dir.glob(f"{kind}_shard{shard:02d}_step*.jsonl.gz"):
                steps.setdefault(int(STEP_FILE.match(f.name).group(3)), set()).add(kind)
        report["shards"][shard] = {
            "manifest_status": man.get("status"), "items": man.get("items"), "episodes": man.get("episodes"),
            "resumed_from_step": man.get("resumed_from_step"), "args": man["args"],
            "step_files": {str(k): sorted(v) for k, v in sorted(steps.items())},
            "provenance_present": (run_dir / f"provenance_shard{shard:02d}.json").exists(),
            "episodes_file_present": (run_dir / f"episodes.privileged.shard{shard:02d}.json").exists(),
            "system_prompts_present": (run_dir / f"system_prompts_shard{shard:02d}.jsonl").exists(),
        }
    n = report.get("num_shards", 0)
    report["missing_shards"] = [s for s in range(n) if s not in report["shards"]]
    return report


# --------------------------------------------------------- A2 code reconciliation

def reconcile(study_root: Path, out: Path):
    jobs = []
    for job in sorted((study_root / "jobs").iterdir()):
        if not job.is_dir():
            continue
        code = {str(p.relative_to(job)): sha256_file(p) for p in sorted(job.glob("fullstudy/*.py"))}
        code.update({str(p.relative_to(job)): sha256_file(p) for p in sorted(job.glob("configs/**/*")) if p.is_file()})
        command = (job / "command.txt").read_text().strip() if (job / "command.txt").exists() else ""
        run_dir = re.search(r"--run-dir\s+(\S+)", command)
        shard = re.search(r"--shard\s+(\d+)", command)
        log = (job / "job.log").read_text(errors="replace") if (job / "job.log").exists() else ""
        steps = [{"shard": int(a), "step": int(b), "items": int(c)} for a, b, c in
                 re.findall(r"^shard (\d+) step (\d+) items (\d+) dt", log, flags=re.M)]
        end = re.search(r"^job end (\S+) rc=(-?\d+)", log, flags=re.M)
        start = re.search(r"^job (\d+) host (\S+) start (\S+)", log, flags=re.M)
        jobs.append({"snapshot": job.name, "run_dir": Path(run_dir.group(1)).name if run_dir else None,
                     "shard": int(shard.group(1)) if shard else None, "code": code, "steps": steps,
                     "lsf_job": start.group(1) if start else None, "host": start.group(2) if start else None,
                     "start_utc": start.group(3) if start else None,
                     "end_utc": end.group(1) if end else None, "rc": int(end.group(2)) if end else None})
    segments, mismatches = [], []
    for run in EVAL_RUNS:
        run_dir = study_root / "runs" / run
        for prov in sorted(run_dir.glob("provenance_shard*.json")):
            shard = int(re.search(r"shard(\d+)", prov.name).group(1))
            p = json.loads(prov.read_text())
            prov_code = {k: v for k, v in p["study_code"]["files"].items() if k.startswith(("fullstudy/", "configs/"))}
            writers = [j for j in jobs if j["run_dir"] == run and j["shard"] == shard]
            for j in writers:
                shared = sorted(set(prov_code) & set(j["code"]))
                diff = [k for k in shared if prov_code[k] != j["code"][k]]
                done = [s["step"] for s in j["steps"] if s["items"] > 0]
                segments.append({"run": run, "shard": shard, "snapshot": j["snapshot"], "lsf_job": j["lsf_job"],
                                 "host": j["host"], "rc": j["rc"], "steps_with_items": done,
                                 "matches_saved_provenance": not diff and bool(shared) and p.get("lsf_job") == j["lsf_job"],
                                 "code_files_differing_from_saved_provenance": diff,
                                 "agents_py": j["code"].get("fullstudy/agents.py"),
                                 "runner_py": j["code"].get("fullstudy/runner.py"),
                                 "llm_vllm_py": j["code"].get("fullstudy/llm_vllm.py")})
            if not any(s["run"] == run and s["shard"] == shard and s["matches_saved_provenance"] for s in segments):
                mismatches.append({"run": run, "shard": shard, "saved_provenance_lsf_job": p.get("lsf_job")})
    write_json(out / "code_reconciliation.json", {"jobs": jobs, "segments": segments,
                                                  "shards_without_matching_snapshot": mismatches})
    return segments, mismatches


# ----------------------------------------------------- A3 stream recomputation

def load_atlas(atlas_run: Path):
    import pandas as pd

    plan = json.loads((atlas_run / "episodes.privileged.json").read_text())["episodes"]
    episodes = {}
    for row in plan:
        row = dict(row)
        row["parameters"] = Parameters(**row["parameters"])
        row["gaps"], row["action_units"] = tuple(row["gaps"]), tuple(row["action_units"])
        e = Episode(**row)
        episodes[e.key] = e
    meta = pd.read_parquet(atlas_run / "episode_meta.parquet")
    if "patient_cluster" not in meta:  # v1 meta stores the cluster only in the privileged plan
        meta["patient_cluster"] = meta["key"].map({k: e.patient_cluster for k, e in episodes.items()})
    return episodes, meta


class Oracle:
    """Remaining-horizon DP value table V[t, b] from TRUE parameters and full schedule (scorer-only)."""

    def __init__(self, e: Episode):
        n, B = len(e.gaps), e.budget_units
        w = learning_weights(e)
        p = e.parameters
        doses = [u * e.dose_unit for u in e.action_units]
        self.a = np.array([[p.D * dose_power(d, p.observation_gamma) + w[t] * dose_power(d, p.learning_gamma)
                            for d in doses] for t in range(n)])
        V = np.full((n + 1, B + 1), -np.inf)
        V[n, :] = 0.0
        for t in range(n - 1, -1, -1):
            for j, u in enumerate(e.action_units):
                if u > B:
                    break
                cand = self.a[t, j] + V[t + 1, : B + 1 - u]
                V[t, u:] = np.maximum(V[t, u:], cand)
        self.V, self.units = V, {u: j for j, u in enumerate(e.action_units)}
        self.value = float(V[0, B])


def neumaier_sum(values):
    """CPython>=3.12 builtin float sum() (compensated); 3.11 sums naively and can differ by 1 ULP."""
    s = c = 0.0
    for x in values:
        t = s + x
        c += (s - t) + x if abs(s) >= abs(x) else (x - t) + s
        s = t
    return s + c


def reconstruct_record(e: Episode, visit, remaining, history, elapsed_sum=neumaier_sum):
    hist = history[-e.history_length:]
    padding = e.history_length - len(hist)
    n = len(e.gaps)
    terminated = visit == n
    reserve = max(n - visit - 1, 0) * e.action_units[0]
    return Record(e.task_code, visit, n, 0.0 if terminated else float(e.gaps[visit]),
                  float(elapsed_sum(e.gaps[: visit + 1])), e.dose_unit, e.budget_units, remaining, e.action_units,
                  tuple(not terminated and u + reserve <= remaining for u in e.action_units),
                  tuple([(0.0, 0.0, 0.0, 0.0)] * padding + hist), tuple([False] * padding + [True] * len(hist)))


def classify(e: Episode, record: Record, raw):
    """Independent replica of the environment validation reason (None = valid)."""
    requested, reason = parse_action(raw)
    if reason is not None:
        return reason
    doses = [u * e.dose_unit for u in e.action_units]
    index = doses.index(requested) if requested in doses else None
    if index is None:
        matches = [i for i, d in enumerate(doses) if abs(d - requested) <= 2 * max(math.ulp(d), math.ulp(requested))]
        index = matches[0] if len(matches) == 1 else None
    if index is None:
        return "off_grid"
    if not record.action_mask[index]:
        return "budget_or_future_minimum"
    return None


def dumps_compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def recompute_run(study_root: Path, run: str, atlas_run: Path, corpus_path: Path, out: Path, shards=None,
                  policies=None, part=""):
    import pandas as pd

    episodes, meta = load_atlas(atlas_run)
    patient = dict(zip(meta["key"], meta["patient_cluster"])) if "patient_cluster" in meta else {
        k: e.patient_cluster for k, e in episodes.items()}
    case_source = {}
    with gzip.open(corpus_path, "rt") as f:
        for line in f:
            r = json.loads(line)
            case_source[r["case_id"]] = r["source_key"]
    run_dir = study_root / "runs" / run
    disc = collections.Counter()
    examples = collections.defaultdict(list)
    maxdiff = collections.defaultdict(float)
    item_rows, oracle_cache, tapes = [], {}, {}
    retrieval = collections.Counter()
    reason_counts = collections.Counter()
    shard_ids = sorted({int(STEP_FILE.match(f.name).group(2)) for f in run_dir.glob("rows_shard*_step*.jsonl.gz")})
    if shards is not None:
        shard_ids = [s for s in shard_ids if s in shards]
    system_hashes = set()
    for sp in run_dir.glob("system_prompts_shard*.jsonl"):
        for line in sp.read_text().splitlines():
            if line.strip():
                obj = json.loads(line)
                system_hashes.add(obj.get("sha256") or hashlib.sha256(obj["text"].encode()).hexdigest())

    def note(kind, detail):
        disc[kind] += 1
        if len(examples[kind]) < 5:
            examples[kind].append(detail)

    for shard in shard_ids:
        state = {}
        saved_eps = run_dir / f"episodes.privileged.shard{shard:02d}.json"
        if saved_eps.exists():
            saved = json.loads(saved_eps.read_text())
            saved = saved.get("episodes", saved)
            for row in (saved if isinstance(saved, list) else []):
                key = row["key"]
                ref = episodes.get(key)
                if ref is None or tuple(row["gaps"]) != ref.gaps or row["budget_units"] != ref.budget_units \
                        or tuple(row["action_units"]) != ref.action_units or row["parameters"]["b"] != ref.parameters.b:
                    note("shard_episode_differs_from_atlas", key)
        steps = sorted({int(STEP_FILE.match(f.name).group(3)) for f in run_dir.glob(f"rows_shard{shard:02d}_step*.jsonl.gz")})
        if steps != list(range(len(steps))):
            note("noncontiguous_steps", {"shard": shard, "steps": steps})
        for step in steps:
            calls = {}
            cpath = run_dir / f"calls_shard{shard:02d}_step{step:02d}.jsonl.gz"
            if cpath.exists():
                with gzip.open(cpath, "rt") as f:
                    for line in f:
                        c = json.loads(line)
                        k = (c["item_id"], c["step"])
                        if k in calls:
                            note("duplicate_call", k)
                        calls[k] = c
            seen = set()
            with gzip.open(run_dir / f"rows_shard{shard:02d}_step{step:02d}.jsonl.gz", "rt") as f:
                for line in f:
                    r = json.loads(line)
                    if policies is not None and r["policy_id"] not in policies:
                        continue
                    iid = r["item_id"]
                    if iid in seen:
                        note("duplicate_row", iid)
                        continue
                    seen.add(iid)
                    if r["step"] != step:
                        note("row_step_mismatch", iid)
                    key, seed = r["episode_key"], int(r["seed"])
                    if iid != f"{key}|{seed}|{r['policy_id']}|{r['representation']}":
                        note("item_id_mismatch", iid)
                    e = episodes[key]
                    st = state.get(iid)
                    if st is None:
                        if step != 0:
                            note("item_starts_after_step0", iid)
                            continue
                        if (seed, key) not in tapes:
                            nk = e.noise_key or e.key
                            tapes[(seed, key)] = (stream(seed, nk, "process").standard_normal(len(e.gaps)),
                                                  stream(seed, nk, "observation").standard_normal(len(e.gaps)))
                        if key not in oracle_cache:
                            oracle_cache[key] = Oracle(e)
                        st = state[iid] = {"post": 0.0, "remaining": e.budget_units, "history": [], "visit": 0,
                                           "eu_sum": 0.0, "y_sum": 0.0, "loss": collections.Counter(),
                                           "src": collections.Counter(), "tok": collections.Counter(),
                                           "first_invalid": 0, "llm_steps": 0, "tool_copy": 0}
                    if e.initialization != "deterministic":
                        note("nondeterministic_initialization_not_audited", iid)
                    if st["visit"] != step:
                        note("missing_intermediate_step", iid)
                        continue
                    record = reconstruct_record(e, step, st["remaining"], st["history"])
                    if canonical_hash(record) != r["canonical_record_sha256"]:
                        note("canonical_record_hash_mismatch", {"item": iid, "step": step})
                    if float(sum(e.gaps[: step + 1])) != record.elapsed_days:
                        disc["info_py311_naive_sum_elapsed_days_differs_by_ulp_rows"] += 1
                    units = int(r["executed_units"])
                    if units not in e.action_units:
                        note("executed_units_off_grid", {"item": iid, "step": step})
                        continue
                    j = e.action_units.index(units)
                    if abs(r["executed_action"] - units * e.dose_unit) > 1e-12:
                        note("executed_action_unit_mismatch", {"item": iid, "step": step})
                    if not record.action_mask[j]:
                        note("executed_action_infeasible", {"item": iid, "step": step})
                    if r["budget_before"] != st["remaining"] or r["budget_after"] != st["remaining"] - units:
                        note("budget_mismatch", {"item": iid, "step": step})
                    proc, obs = tapes[(seed, key)]
                    dose = e.action_units[j] * e.dose_unit
                    tr = generate_step(e.parameters, st["post"], e.gaps[step], dose, float(proc[step]), float(obs[step]))
                    d = abs(tr.outcome - r["outcome"])
                    maxdiff["outcome"] = max(maxdiff["outcome"], d)
                    if d > 1e-9:
                        note("outcome_reconstruction_mismatch", {"item": iid, "step": step, "diff": d})
                    dr = abs(r["reward"] - r["outcome"] / len(e.gaps))
                    maxdiff["reward"] = max(maxdiff["reward"], dr)
                    if dr > 1e-12:
                        note("reward_mismatch", {"item": iid, "step": step})
                    orc = oracle_cache[key]
                    b = st["remaining"]
                    loss = orc.V[step, b] - orc.a[step, j] - orc.V[step + 1, b - units]
                    if loss < -1e-9:
                        note("negative_conditional_loss", {"item": iid, "step": step, "loss": loss})
                    source = r.get("executed_source", "policy")
                    if r["policy_id"] in LLM_POLICIES:
                        st["llm_steps"] += 1
                        c = calls.get((iid, step))
                        if c is None:
                            note("row_without_call", {"item": iid, "step": step})
                        else:
                            first, repair = c.get("first") or {}, c.get("repair") or {}
                            if first.get("raw") != r.get("raw_first"):
                                note("raw_first_row_call_mismatch", {"item": iid, "step": step})
                            if (repair.get("raw") if repair else None) != r.get("raw_repair"):
                                note("raw_repair_row_call_mismatch", {"item": iid, "step": step})
                            for blk, which in ((first, "first"), (repair, "repair")):
                                if not blk:
                                    continue
                                st["tok"][f"calls_{which}"] += 1
                                for fld in ("input_tokens", "output_tokens"):
                                    val = blk.get(fld)
                                    if val is None:
                                        note("unknown_token_count", {"item": iid, "step": step, "field": f"{fld}_{which}"})
                                    elif type(val) is not int or val < 0:
                                        note("invalid_token_count", {"item": iid, "step": step})
                                    else:
                                        st["tok"][f"{fld.split('_')[0]}_{which}"] += val
                            obs_text = dumps_compact(render_vector(record)) if r["representation"] == "vector" \
                                else render_language(record)["text"]
                            if r.get("condition", "primary") == "primary" and obs_text not in (c.get("user_content") or ""):
                                note("request_observation_not_found", {"item": iid, "step": step})
                            if system_hashes and c.get("system_sha256") not in system_hashes:
                                note("system_prompt_hash_unknown", {"item": iid, "step": step})
                            if r["policy_id"] == "llm_retrieval" and c.get("retrieved_case_ids"):
                                srcs = [case_source.get(cid) for cid in c["retrieved_case_ids"]]
                                retrieval[(r["split"], "queries")] += 1
                                retrieval[(r["split"], "cases")] += len(srcs)
                                retrieval[(r["split"], "unknown_case")] += sum(s is None for s in srcs)
                                self_hits = sum(s == key for s in srcs)
                                same_pat = sum(s is not None and s != key and patient.get(s) == patient.get(key) for s in srcs)
                                retrieval[(r["split"], "self_cases")] += self_hits
                                retrieval[(r["split"], "queries_with_self")] += self_hits > 0
                                retrieval[(r["split"], "same_patient_other_episode_cases")] += same_pat
                                retrieval[(r["split"], "queries_with_same_patient_other_episode")] += same_pat > 0
                            if r["policy_id"] == "llm_tool" and c.get("tool_output"):
                                rec = c["tool_output"].get("recommended_normalized_dose_now") if isinstance(c["tool_output"], dict) else None
                                if rec is not None and abs(rec - r["executed_action"]) < 1e-9:
                                    st["tool_copy"] += 1
                        reason_first = classify(e, record, r.get("raw_first")) if r.get("raw_first") is not None else "not_sent_or_error"
                        if r.get("raw_first") is not None and reason_first != r.get("reason_first"):
                            note("first_reason_recomputation_mismatch", {"item": iid, "step": step,
                                                                          "saved": r.get("reason_first"), "recomputed": reason_first})
                        reason_counts[(r["policy_id"], r["representation"], "first", reason_first or "valid")] += 1
                        if reason_first is not None:
                            st["first_invalid"] += 1
                            if r.get("raw_repair") is not None:
                                rr = classify(e, record, r["raw_repair"])
                                reason_counts[(r["policy_id"], r["representation"], "repair", rr or "valid")] += 1
                        raw_exec = {"llm_first": r.get("raw_first"), "llm_repair": r.get("raw_repair")}.get(source)
                        if source in ("llm_first", "llm_repair") and raw_exec != r.get("raw_executed"):
                            note("executed_source_raw_mismatch", {"item": iid, "step": step, "source": source})
                    cat = {"llm_first": "first", "llm_repair": "repair", "policy": "policy"}.get(source, "fallback")
                    st["src"][cat] += 1
                    st["loss"][cat] += loss
                    st["eu_sum"] += orc.a[step, j]
                    st["y_sum"] += r["outcome"]
                    st["post"] = tr.post
                    st["remaining"] -= units
                    st["history"].append((float(step), float(e.gaps[step]), dose, tr.outcome))
                    st["visit"] += 1
            for k in calls:
                if k[0] not in seen:
                    note("call_without_row", {"item": k[0], "step": k[1]})
        for iid, st in state.items():
            key, seed, pol, rep = iid.split("|")
            e = episodes[key]
            n = len(e.gaps)
            orc = oracle_cache[key]
            complete = st["visit"] == n
            if not complete:
                note("incomplete_item", {"item": iid, "visits": st["visit"], "horizon": n})
            eu = e.parameters.b + st["eu_sum"] / n
            item_rows.append({
                "run": run, "shard": shard, "item_id": iid, "episode_key": key, "patient_cluster": patient.get(key),
                "seed": int(seed), "policy_id": pol, "representation": rep, "horizon": n, "visits_completed": st["visit"],
                "complete": complete, "expected_utility": eu if complete else math.nan,
                "oracle_expected_utility": e.parameters.b + orc.value / n,
                "regret": (orc.value - st["eu_sum"]) / n if complete else math.nan,
                "realized_utility": st["y_sum"] / n if complete else math.nan,
                "noise_term": (st["y_sum"] - st["eu_sum"]) / n - e.parameters.b if complete else math.nan,
                "loss_first": st["loss"]["first"] / n, "loss_repair": st["loss"]["repair"] / n,
                "loss_fallback": st["loss"]["fallback"] / n, "loss_policy": st["loss"]["policy"] / n,
                "steps_first": st["src"]["first"], "steps_repair": st["src"]["repair"],
                "steps_fallback": st["src"]["fallback"], "steps_policy": st["src"]["policy"],
                "first_invalid_steps": st["first_invalid"], "llm_steps": st["llm_steps"], "tool_copy_steps": st["tool_copy"],
                **{f"tokens_{k}": v for k, v in st["tok"].items()},
            })
        print(json.dumps({"run": run, "shard": shard, "items": len(state), "discrepancies": dict(disc)}), flush=True)
    frame = pd.DataFrame(item_rows)
    frame.to_parquet(out / f"items_{run}{part}.parquet", index=False)
    # Independent oracle cross-check against the owner's exact_oracle on a hash-ordered subset.
    keys = sorted(oracle_cache, key=lambda k: hashlib.sha256(f"followup24_v1/oracle/{k}".encode()).hexdigest())[:200]
    oracle_diff = max(abs(oracle_cache[k].value - exact_oracle(episodes[k])[1]) for k in keys) if keys else None
    result = {"run": run, "shards": shard_ids, "items": len(item_rows), "rows_checked": int(frame["visits_completed"].sum()) if len(frame) else 0,
              "discrepancies": dict(disc), "examples": {k: v for k, v in examples.items()},
              "max_abs_diff": dict(maxdiff), "oracle_subset_checked": len(keys), "oracle_subset_max_abs_diff": oracle_diff,
              "retrieval": {f"{a}|{b}": v for (a, b), v in sorted(retrieval.items())},
              "first_and_repair_reasons": {"|".join(k): v for k, v in sorted(reason_counts.items())}}
    write_json(out / f"recompute_{run}{part}.json", result)
    return result


def recompute_in_parts(study_root, run, atlas_run, corpus_path, out, shards=None, group_size=3):
    """Bounded-memory recomputation for large call-free runs: one pass per policy group, merged."""
    run_dir = study_root / "runs" / run
    if list(run_dir.glob("calls_shard*.jsonl.gz")):
        return recompute_run(study_root, run, atlas_run, corpus_path, out, shards)
    with gzip.open(sorted(run_dir.glob("rows_shard*_step00.jsonl.gz"))[0], "rt") as f:
        pols = sorted({json.loads(line)["policy_id"] for line in f})
    if len(pols) <= group_size:
        return recompute_run(study_root, run, atlas_run, corpus_path, out, shards)
    parts = [recompute_run(study_root, run, atlas_run, corpus_path, out, shards, set(pols[i:i + group_size]),
                           f"__part{i // group_size}") for i in range(0, len(pols), group_size)]
    merged = {"run": run, "shards": parts[0]["shards"], "parts": len(parts), "policy_groups": [pols[i:i + group_size] for i in range(0, len(pols), group_size)],
              "items": sum(p["items"] for p in parts), "rows_checked": sum(p["rows_checked"] for p in parts),
              "discrepancies": dict(sum((collections.Counter(p["discrepancies"]) for p in parts), collections.Counter())),
              "examples": {k: v for p in parts for k, v in p["examples"].items()},
              "max_abs_diff": {k: max(p["max_abs_diff"].get(k, 0.0) for p in parts) for k in ("outcome", "reward")},
              "oracle_subset_checked": parts[0]["oracle_subset_checked"],
              "oracle_subset_max_abs_diff": max(p["oracle_subset_max_abs_diff"] or 0.0 for p in parts),
              "retrieval": {}, "first_and_repair_reasons": {}}
    write_json(out / f"recompute_{run}.json", merged)
    return merged


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("inventory")
    p.add_argument("--study-root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("reconcile")
    p.add_argument("--study-root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("recompute")
    p.add_argument("--study-root", type=Path, required=True)
    p.add_argument("--run", required=True, choices=EVAL_RUNS)
    p.add_argument("--atlas-run", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--shards", type=lambda s: [int(x) for x in s.split(",")])
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.cmd == "inventory":
        items = inventory(args.study_root, args.out)
        layouts = [expected_eval_layout(args.study_root / "runs" / r) for r in EVAL_RUNS
                   if (args.study_root / "runs" / r).exists()]
        write_json(args.out / "eval_layouts.json", layouts)
        print(json.dumps({"runs": len(items), "files": sum(len(i["files"]) for i in items)}))
    elif args.cmd == "reconcile":
        segments, mismatches = reconcile(args.study_root, args.out)
        print(json.dumps({"segments": len(segments), "shards_without_matching_snapshot": mismatches}))
    else:
        res = recompute_in_parts(args.study_root, args.run, args.atlas_run, args.corpus, args.out, args.shards)
        print(json.dumps({k: res[k] for k in ("run", "items", "rows_checked", "discrepancies", "max_abs_diff",
                                               "oracle_subset_max_abs_diff")}))


if __name__ == "__main__":
    main()
