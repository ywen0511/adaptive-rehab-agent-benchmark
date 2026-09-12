"""Durable single-request dispatch. No implicit retries, credentials or provider imports."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .data import json_hash
from .pilot_adapter import Reply


class StopRun(RuntimeError):
    pass


class Journal:
    """Reserve durably BEFORE dispatch. Uncertain dispatch is never automatically retried.

    SQLite transactions + exclusive writer transaction prevent two simultaneous calls.
    A committed response is reused exactly; summaries never determine resume state.
    """

    def __init__(self, path, identity, plan, limits):
        if set(limits) != {"attempts", "request_bytes", "response_bytes", "total_tokens"}:
            raise ValueError("Explicit resource limits required")
        if any(type(v) is not int or v <= 0 for v in limits.values()):
            raise ValueError("Positive integer limits required")
        if len({r["id"] for r in plan}) != len(plan) or len(plan) > limits["attempts"]:
            raise ValueError("Duplicate IDs or excessive plan")
        self.plan, self.limits = plan, limits
        self.db = sqlite3.connect(Path(path), timeout=0, isolation_level=None)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS metadata (id INTEGER PRIMARY KEY, body TEXT)")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, request TEXT, state TEXT, reply TEXT)"
        )
        metadata = json.dumps(
            {"identity": identity, "plan": plan, "limits": limits}, sort_keys=True
        )
        self.db.execute("BEGIN IMMEDIATE")
        old = self.db.execute("SELECT body FROM metadata WHERE id=1").fetchone()
        if old is not None and old[0] != metadata:
            self.db.rollback()
            raise ValueError("Resume identity, plan or limits changed")
        self.db.execute("INSERT OR IGNORE INTO metadata VALUES (1, ?)", (metadata,))
        self.db.commit()

    def close(self):
        self.db.close()

    def events(self):
        return [
            {
                "id": r[0],
                "request": json.loads(r[1]),
                "state": r[2],
                "reply": json.loads(r[3]) if r[3] else None,
            }
            for r in self.db.execute("SELECT id,request,state,reply FROM calls ORDER BY rowid")
        ]

    def dispatch(self, request_id, request, transport):
        # Caller audits full request against canonical record/prior before this boundary.
        matches = [r for r in self.plan if r["id"] == request_id]
        if len(matches) != 1:
            raise ValueError("Unscheduled request")
        body = json.dumps(request, sort_keys=True, allow_nan=False)
        if len(body.encode()) > self.limits["request_bytes"]:
            raise StopRun("request_byte_limit")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old = self.db.execute(
                "SELECT request,state,reply FROM calls WHERE id=?", (request_id,)
            ).fetchone()
            if old:
                if old[0] != body:
                    raise ValueError("Resume request mismatch")
                if old[1] != "response_saved":
                    raise StopRun("uncertain_dispatch_requires_review_no_retry")
                self.db.commit()
                return json.loads(old[2])
            rows = self.events()
            if self.plan[len(rows)]["id"] != request_id:
                raise ValueError("Request order differs from frozen plan")
            if len(rows) >= self.limits["attempts"] or len(rows) >= len(self.plan):
                raise StopRun("attempt_limit")
            if any(r["state"] != "response_saved" for r in rows):
                raise StopRun("uncertain_dispatch_requires_review_no_retry")
            used = 0
            for row in rows:
                reply = row["reply"]["reply"]
                counts = (reply["input_tokens"], reply["output_tokens"])
                if any(type(n) is not int or n < 0 for n in counts):
                    raise StopRun("unknown_usage_no_new_calls")
                used += sum(counts)
                if row["reply"].get("stop"):
                    raise StopRun("recorded_backend_stop")
            reserve = transport.reserve_tokens(request)
            if (
                type(reserve) is not int
                or reserve <= 0
                or used + reserve > self.limits["total_tokens"]
            ):
                raise StopRun("token_reservation_limit")
            self.db.execute("INSERT INTO calls VALUES (?,?,'dispatched',NULL)", (request_id, body))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        # The durable dispatched marker remains after timeout, crash or exception.
        result = transport(request)
        Reply(**result["reply"])
        encoded = json.dumps(result, sort_keys=True, allow_nan=False)
        if len(encoded.encode()) > self.limits["response_bytes"]:
            raise StopRun("response_size_limit_uncertain_review")
        counts = [result["reply"][k] for k in ("input_tokens", "output_tokens")]
        if any(type(n) is not int or n < 0 for n in counts) or sum(counts) > reserve:
            result = {**result, "stop": "usage_unknown_or_over_reservation"}
            encoded = json.dumps(result, sort_keys=True, allow_nan=False)
        self.db.execute(
            "UPDATE calls SET state='response_saved', reply=? WHERE id=?", (encoded, request_id)
        )
        return result


def run_closed(worlds, backend, path, limits, replay_only=False):
    """Resumable paired M1 rollouts; backend receives selected request only, never world.

    Worlds must be approved/frozen separately for real evaluation. Offline tests reuse
    inspected engineering worlds, not a prospective scientific test sample.
    """
    from .environment import DoseEnvironment
    from .pilot_adapter import audit_request, build_request
    from .pilot_offline import execute_reply, unpack

    plan = [
        {"id": f"{wi}/{arm}/{step}"}
        for wi, w in enumerate(worlds)
        for arm in ("J0", "L0")
        for step in range(len(w["episode"]["gaps"]))
    ]
    journal = Journal(
        path, {"worlds_sha256": json_hash(worlds), "backend": backend.identity}, plan, limits
    )
    rows = []
    try:
        for wi, world in enumerate(worlds):
            episode, prior = unpack(world)
            for arm in ("J0", "L0"):
                env = DoseEnvironment(episode, world["seed"])
                for step in range(len(episode.gaps)):
                    record = env.observe()
                    request = build_request(record, prior, arm, step)
                    audit_request(request, record, prior, arm, step)
                    rid = f"{wi}/{arm}/{step}"
                    if replay_only and rid not in {e["id"] for e in journal.events()}:
                        raise StopRun("incomplete_saved_run")
                    result = journal.dispatch(rid, request, backend)
                    execution = execute_reply(env, Reply(**result["reply"]))
                    rows.append(
                        {
                            "id": rid,
                            "arm": arm,
                            "world": wi,
                            "step": step,
                            "request_sha256": json_hash(request),
                            "execution": execution,
                        }
                    )
                    if result.get("stop"):
                        raise StopRun(result["stop"])
        return {
            "status": "complete_local_unpublished",
            "rows": rows,
            "attempted": len(journal.events()),
            "scheduled": len(plan),
            "metrics": {
                arm: {
                    "utility": sum(r["execution"]["outcome"] for r in rows if r["arm"] == arm)
                    / sum(r["arm"] == arm for r in rows),
                    "failures": sum(
                        not r["execution"]["valid_action"] for r in rows if r["arm"] == arm
                    ),
                }
                for arm in ("J0", "L0")
            },
        }
    finally:
        journal.close()


def run_probes(worlds, backend, path, limits, replay_only=False):
    """Fixed-history canonical probes at visits 3/9; engineering plan, not final study."""
    from .environment import DoseEnvironment
    from .pilot_adapter import audit_request, build_request
    from .pilot_offline import conditional_scores, execute_reply, unpack

    plan = [
        {"id": f"probe/{wi}/{step}/{arm}"}
        for wi in range(len(worlds))
        for step in (3, 9)
        for arm in ("J0", "L0")
    ]
    journal = Journal(
        path, {"worlds_sha256": json_hash(worlds), "backend": backend.identity}, plan, limits
    )
    rows = []
    try:
        for wi, world in enumerate(worlds):
            episode, prior = unpack(world)
            if len(episode.gaps) <= 9:
                raise ValueError("Probe fixture requires horizon >=10")
            env = DoseEnvironment(episode, world["seed"])
            for step in range(len(episode.gaps)):
                record = env.observe()
                if step in (3, 9):
                    scores = conditional_scores(episode, record)
                    for arm in ("J0", "L0"):
                        request = build_request(record, prior, arm, step)
                        audit_request(request, record, prior, arm, step)
                        rid = f"probe/{wi}/{step}/{arm}"
                        if replay_only and rid not in {e["id"] for e in journal.events()}:
                            raise StopRun("incomplete_saved_probe_run")
                        result = journal.dispatch(rid, request, backend)
                        branch = DoseEnvironment(episode, world["seed"])
                        for history, present in zip(record.history, record.padding_mask):
                            if present:
                                branch.step({"normalized_dose": history[2]})
                        execution = execute_reply(branch, Reply(**result["reply"]))
                        rows.append(
                            {
                                "id": rid,
                                "arm": arm,
                                "world": wi,
                                "step": step,
                                "request_sha256": json_hash(request),
                                "execution": execution,
                                "conditional_loss": scores["losses"][
                                    str(execution["executed_units"])
                                ],
                                "scores": scores,
                            }
                        )
                        if result.get("stop"):
                            raise StopRun(result["stop"])
                target = record.remaining_budget_units / (record.horizon - record.visit)
                feasible = [u for u, ok in zip(record.action_units, record.action_mask) if ok]
                action = min(feasible, key=lambda u: (abs(u - target), u)) * record.dose_unit
                env.step({"normalized_dose": action})
        return {
            "status": "complete_local_unpublished",
            "stage": "fixed_history_probes",
            "rows": rows,
            "attempted": len(journal.events()),
            "scheduled": len(plan),
            "metrics": {
                arm: {
                    "failures": sum(
                        not r["execution"]["valid_action"] for r in rows if r["arm"] == arm
                    ),
                    "count": sum(r["arm"] == arm for r in rows),
                }
                for arm in ("J0", "L0")
            },
        }
    finally:
        journal.close()
