"""GPU worker for the ICAPS 2027 reviewer panels and paired closed loop (one model replica per process).

  python -m icaps27.gpu_worker manifests --run RUN                       # CPU: frozen model manifests
  python -m icaps27.gpu_worker run --run RUN --model M --shard i --shards R [--cases test03] [--crash-after-visit t]
  python -m icaps27.gpu_worker latency --run RUN --model M

Each worker owns RUN/gpu/<model>/shard<i>/ (journal.sqlite, steps.jsonl, identity.json, done.json). Whole
episodes are partitioned by a stable hash of the run-scoped case id. Raw replies are committed to the journal
before any action is applied; executed steps are appended durably after each committed batch. A restart replays
every saved trajectory from the initial tape and its accepted prefix and verifies outcomes and record hashes.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import time
from pathlib import Path

import numpy as np

from followup24.backend import snapshot_manifest
from followup24.journal import BatchJournal, StopRun
from followup24.live_release import ALLOWED_MODELS
from icaps27 import population as pop
from icaps27 import reviewers as rv
from icaps27 import timing as tm
from icaps27.cpu_study import PRIMARY, REVIEWER_DEPTH, Frozen, base_path_records, dump, prepare, sha
from rehab_benchmark.environment import DoseEnvironment
from rehab_benchmark.representations import canonical_hash

HUB = Path(os.environ.get("HF_HUB_CACHE", "/data/rtxw01/nbak/robot_intel/hf_cache/hub"))
CHUNK = 64
LIMITS = {"attempts": 40000, "reserved_tokens": 400_000_000, "request_bytes": 400_000, "response_bytes": 100_000}
ARMS = [f"json_random_r{r}" for r in range(8)] + ["json_fixed", "json_state", "json_always", "english_state"]


def safe(model):
    return model.replace("/", "--")


class Study:
    def __init__(self, run):
        self.run = Path(run)
        self.settings = json.loads((self.run / "summary/frozen_settings.json").read_text())
        self.plan = json.loads((self.run / "private/gpu_plan.json").read_text())
        self.data = pop.load_restricted(self.run / "private/population.json")
        self.keys = self.data["test_keys"]
        self.rid = self.data["run_ids"]
        self.key_of = {self.rid[k]: k for k in self.keys}
        self.cases, self.tabs = prepare(self.data, self.keys)
        self.H = self.plan.get("base_depth", PRIMARY[0])
        self.K = self.plan.get("calls", PRIMARY[1])
        self.frozen = Frozen(self.settings, self.H, self.K)
        self.records = {}

    def ctx(self, case_id):
        e = self.data["episode_objects"][self.key_of[case_id]]
        return self.data["priors"][f"task/{e.task_code}"]

    def base_records(self, case_id):
        if case_id not in self.records:
            k = self.key_of[case_id]
            self.records[case_id] = base_path_records(self.cases[k], self.tabs[k][self.H], self.plan["closed_loop"]["env_seeds"][case_id])
        return self.records[case_id]

    def identity(self):
        return {"settings_sha256": sha(self.run / "summary/frozen_settings.json"),
                "gpu_plan_sha256": sha(self.run / "private/gpu_plan.json"),
                "population_sha256": sha(self.run / "private/population.json"), "template": rv.TEMPLATE_VERSION}


def shard_of(case_id, shards):
    return int(pop.h("shard", case_id) * shards)


# ------------------------------------------------------------------ static panels (common state + advice)

def static_requests(st, cases):
    """{request_id: (request, meta)} for the frozen common-state histories and the controlled advice panel."""
    out = {}

    def add(item, kind, offered):
        case_id, t = item["case"], item["visit"]
        if case_id not in cases:
            return
        rec = st.base_records(case_id)[t]
        if rec.remaining_budget_units != item["budget"]:
            raise ValueError("frozen history does not replay")
        e = st.data["episode_objects"][st.key_of[case_id]]
        for view in st.plan.get("static_views", rv.VIEWS):
            units = None if offered is None else rec.action_units[offered]
            rid = f"u/{case_id}/{t:02d}/{view}" if offered is None else f"a/{case_id}/{t:02d}/{view}/j{offered}"
            req = rv.request(rec, view, st.ctx(case_id), units, True, e.initialization)
            rv.audit(req, rec, view, e, st.ctx(case_id), units, case_id)
            if rid in out and out[rid][0] != req:
                raise ValueError("conflicting request for one id")
            meta = out.get(rid, (None, {"panels": []}))[1]
            meta["panels"] = sorted(set(meta["panels"]) | {kind})
            meta.update(case=case_id, visit=t, view=view, offered=offered, record_sha256=canonical_hash(rec))
            out[rid] = (req, meta)

    for item in st.plan["common_states"]:
        add(item, "common", None)
        add(item, "common", item["base_index"])
    for item in st.plan["advice"]:
        add(item, "advice", None)
        for name in ("optimal_index", "visible_index", "hindsight_index"):
            add(item, "advice", item[name])
    return out


# ------------------------------------------------------------------ closed loop

class Episode:
    def __init__(self, st, case_id, arm):
        self.st, self.case_id, self.arm = st, case_id, arm
        key = st.key_of[case_id]
        self.case, self.tab = st.cases[key], st.tabs[key]
        self.e = st.data["episode_objects"][key]
        self.env = DoseEnvironment(self.e, st.plan["closed_loop"]["env_seeds"][case_id], "strict")
        self.view = arm.split("_")[0]
        self.k = 16 if arm.endswith("always") else st.K
        cl = st.plan["closed_loop"]
        if "_random_r" in arm:
            self.calendar = set(cl["random_draws"][case_id][int(arm.rsplit("r", 1)[1])])
        elif arm.endswith("fixed"):
            self.calendar = set(cl["fixed_calendar"])
        else:
            self.calendar = None

    def rid(self, t):
        return f"cl/{self.arm}/{self.case_id}/{t:02d}"

    def decide(self):
        """Trigger decision before observing the reviewer: (record, base_units, call, forced, score, margin)."""
        r = self.env.observe()
        t, b = r.visit, r.remaining_budget_units
        th = self.tab[self.st.H]
        j0 = int(th["policy"][t, b])
        if not r.action_mask[j0]:
            raise StopRun("base proposal illegal")
        feat = tm.features(self.case, th, t, b, self.k)
        if t > 0 and abs(feat["last_gap"] - r.gap_days) > 0:
            raise StopRun("trigger gap differs from the observed record")
        score, forced = None, False
        if self.k <= 0:
            call = False
        elif self.arm.endswith("always"):
            call = True
        elif self.calendar is not None:
            call = t in self.calendar
        else:
            fz = self.st.frozen
            score = float(fz.model.score(tm.vec(feat, fz.names)[None, :])[0])
            if self.case.n - t == self.k:
                call = forced = True
            elif th["nlegal"][t, b] <= 1:
                call = False
            else:
                call = score > fz.threshold
        return r, r.action_units[j0], call, forced, score, feat["margin"]

    def apply(self, r, base_units, call, forced, score, margin, reply):
        if call:
            units, source, status, recommended = rv.resolve(r, reply, base_units)
            self.k -= 1
        else:
            units, source, status, recommended = base_units, "base", "not_called", None
        _, _, _, info = self.env.step({"normalized_dose": units * r.dose_unit})
        if info["executed_units"] != units or not info["valid_action"]:
            raise StopRun("environment did not execute the validated action")
        return {"id": self.rid(r.visit), "arm": self.arm, "case": self.case_id, "visit": r.visit,
                "record_sha256": canonical_hash(r), "budget_before": r.remaining_budget_units,
                "calls_left_before": self.k + int(call), "base_units": base_units, "margin_1e3": margin,
                "gate_score": score, "call": call, "forced": forced, "raw": reply["raw"] if reply else None,
                "error": reply["error"] if reply else None, "parser_status": status, "recommended_units": recommended,
                "executed_units": units, "source": source, "outcome": info["outcome"],
                "input_tokens": reply["input_tokens"] if reply else 0, "output_tokens": reply["output_tokens"] if reply else 0}


def read_steps(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()] if Path(path).exists() else []


def append(path, rows):
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def replay(ep, saved):
    """Rebuild an episode from the initial tape and accepted prefix; verify outcomes and record hashes."""
    for t in range(16):
        row = saved.get(ep.rid(t))
        if row is None:
            break
        r = ep.env.observe()
        if canonical_hash(r) != row["record_sha256"]:
            raise StopRun("resumed observation differs from the saved record")
        _, _, _, info = ep.env.step({"normalized_dose": row["executed_units"] * r.dose_unit})
        if abs(info["outcome"] - row["outcome"]) > 1e-12:
            raise StopRun("saved trajectory does not replay")
        ep.k -= int(row["call"])


def device_info():
    info = {"host": socket.getfqdn(), "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
            "lsf_job": os.environ.get("LSB_JOBID")}
    try:
        info["nvidia_smi"] = subprocess.run(["nvidia-smi", "--query-gpu=index,uuid,name,memory.total,driver_version",
                                             "--format=csv,noheader"], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as exc:
        info["nvidia_smi"] = f"probe_failed:{type(exc).__name__}"
    return info


def make_backend(st, model):
    from followup24.backend import VLLMBackend

    manifest = json.loads((st.run / "private/models" / f"{safe(model)}.json").read_text())
    return VLLMBackend(HUB, model, ALLOWED_MODELS[model], manifest)


def run_worker(st, model, shard, shards, case_filter=None, crash_after_visit=None, out=None, arms=None):
    started = time.time()
    cases = sorted(c for c in st.key_of if shard_of(c, shards) == shard and (case_filter is None or c in case_filter))
    arms = arms or st.plan.get("arms", ARMS)
    out = Path(out or st.run / "gpu" / safe(model) / f"shard{shard}")
    out.mkdir(parents=True, exist_ok=True)
    static = static_requests(st, set(cases)) if case_filter is None or arms == st.plan.get("arms", ARMS) else {}
    episodes = [Episode(st, c, a) for c in cases for a in arms]
    plan_ids = sorted(static) + [ep.rid(t) for ep in episodes for t in range(16)]
    backend = make_backend(st, model)
    ready = time.time()
    identity = {**st.identity(), "model": model, "revision": ALLOWED_MODELS[model], "shard": shard, "shards": shards,
                "cases": cases, "arms": arms, "backend": {k: v for k, v in backend.identity.items()}}
    dump(out / "identity.json", {**identity, "device": device_info(), "engine_ready_seconds": ready - started})
    journal = BatchJournal(out / "journal.sqlite", identity, plan_ids,
                           pop.digest({"static": {k: rv.request_sha(v[0]) for k, v in static.items()}, "episodes": plan_ids}), LIMITS)
    try:
        dump(out / "static_meta.json", {k: v[1] for k, v in static.items()})
        items = sorted(static.items(), key=lambda kv: len(json.dumps(kv[1][0])))
        gen_seconds = 0.0
        for i in range(0, len(items), CHUNK):
            t0 = time.time()
            journal.dispatch_batch([(k, v[0]) for k, v in items[i:i + CHUNK]], backend)
            gen_seconds += time.time() - t0
        steps = out / "steps.jsonl"
        saved = {r["id"]: r for r in read_steps(steps)}
        for ep in episodes:
            replay(ep, saved)
        for t in range(16):
            batch, pending = [], []
            for ep in episodes:
                if ep.rid(t) in saved:
                    continue
                if ep.env.observe().visit != t:
                    raise StopRun("trajectory step gap on resume")
                r, base_units, call, forced, score, margin = ep.decide()
                req = None
                if call:
                    req = rv.request(r, ep.view, st.ctx(ep.case_id), base_units, True, ep.e.initialization)
                    rv.audit(req, r, ep.view, ep.e, st.ctx(ep.case_id), base_units, ep.case_id)
                    batch.append((ep.rid(t), req))
                pending.append((ep, r, base_units, call, forced, score, margin))
            replies = {}
            for i in range(0, len(batch), CHUNK):
                t0 = time.time()
                got = journal.dispatch_batch(batch[i:i + CHUNK], backend)
                gen_seconds += time.time() - t0
                replies.update({rid: rep for (rid, _), rep in zip(batch[i:i + CHUNK], got)})
            if crash_after_visit is not None and t == crash_after_visit:
                raise RuntimeError("injected crash after durable reply commit, before applying actions")
            rows = [ep.apply(r, bu, call, forced, score, margin, replies.get(ep.rid(t)))
                    for ep, r, bu, call, forced, score, margin in pending]
            append(steps, rows)
            saved.update({row["id"]: row for row in rows})
        attempts, tokens = journal.usage()
        dump(out / "done.json", {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "steps": len(saved),
                                 "static_requests": len(static), "episodes": len(episodes), "journal_attempts": attempts,
                                 "journal_tokens": tokens, "generation_wall_seconds": gen_seconds,
                                 "worker_wall_seconds": time.time() - started})
    finally:
        journal.close()


# ------------------------------------------------------------------ latency (idle device, not observations)

def latency(st, model, cases=8, repeats=3):
    t_start = time.time()
    backend = make_backend(st, model)
    cold = time.time() - t_start
    out = st.run / "gpu" / safe(model) / "latency"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for rep in range(repeats):
        for case_id in sorted(st.key_of)[:cases]:
            for arm in ("json_state", "json_always"):
                key = st.key_of[case_id]
                t0 = time.perf_counter()
                tp = time.perf_counter()
                from icaps27.planner import Case

                e = st.data["episode_objects"][key]
                case = Case(e, st.data["priors"][f"task/{e.task_code}"], privileged=False)  # tables rebuilt (cold planner), no truth
                case.planners({st.H})
                planner_s = time.perf_counter() - tp
                ep = Episode(st, case_id, arm)
                parts = {"planner_tables": planner_s, "trigger": 0.0, "prompt": 0.0, "generate": 0.0, "parse_env": 0.0}
                calls = 0
                for t in range(16):
                    a = time.perf_counter()
                    r, bu, call, forced, score, margin = ep.decide()
                    parts["trigger"] += time.perf_counter() - a
                    reply = None
                    if call:
                        a = time.perf_counter()
                        req = rv.request(r, ep.view, st.ctx(case_id), bu, True, ep.e.initialization)
                        parts["prompt"] += time.perf_counter() - a
                        a = time.perf_counter()
                        reply = backend.generate([req])[0]
                        parts["generate"] += time.perf_counter() - a
                        calls += 1
                    a = time.perf_counter()
                    ep.apply(r, bu, call, forced, score, margin, reply)
                    parts["parse_env"] += time.perf_counter() - a
                rows.append({"model": model, "case": case_id, "arm": arm, "repeat": rep, "calls": calls,
                             "episode_seconds": time.perf_counter() - t0, **{f"{k}_seconds": v for k, v in parts.items()}})
    dump(out / "latency.json", {"model": model, "cold_start_seconds": cold, "device": device_info(),
                                "tables": "planner tables rebuilt per episode (cold planner); engine warm after cold start",
                                "single_episode_batch_size": 1, "rows": rows,
                                "note": "latency replies are timing probes only and are never counted as observations"})


def write_manifests(st):
    for model, rev in ALLOWED_MODELS.items():
        path = st.run / "private/models" / f"{safe(model)}.json"
        if path.exists():
            continue
        m = snapshot_manifest(HUB, model, rev)
        if not (m["all_shards_present"] and m["all_blob_ids_match"]):
            raise SystemExit(f"snapshot incomplete or mismatched: {model}")
        dump(path, m)
        print(model, rev, len(m["files"]), "files")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("manifests", "run", "latency"))
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--model", choices=sorted(ALLOWED_MODELS))
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--shards", type=int, default=1)
    ap.add_argument("--cases", nargs="*")
    ap.add_argument("--arms", nargs="*")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--crash-after-visit", type=int)
    a = ap.parse_args()
    st = Study(a.run)
    if a.mode == "manifests":
        write_manifests(st)
    elif a.mode == "run":
        run_worker(st, a.model, a.shard, a.shards, set(a.cases) if a.cases else None, a.crash_after_visit, a.out, a.arms)
    else:
        latency(st, a.model)


if __name__ == "__main__":
    main()
