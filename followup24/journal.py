"""Durable batched reserve-before-dispatch journal (same semantics as rehab_benchmark.runtime.Journal,
extended to batches so a local engine can serve <=32 in-flight requests).

- The frozen identity, request-plan hash, plan IDs and limits are stored once; any change on resume refuses.
- A batch's rows are committed as `dispatched` (with token reservations) BEFORE the backend is called.
- Replies are committed durably before the caller may apply any action.
- A `dispatched` row without a reply (crash, timeout, exception) makes every later dispatch stop: an
  uncertain request is never retried automatically.
- Saved replies are reused exactly; the backend is not called for them.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

LIMIT_KEYS = {"attempts", "reserved_tokens", "request_bytes", "response_bytes"}
REPLY_KEYS = {"raw", "error", "input_tokens", "output_tokens", "finish_reason"}


class StopRun(RuntimeError):
    pass


def _dumps(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


class BatchJournal:
    def __init__(self, path, identity: dict, plan_ids: list[str], plan_sha256: str, limits: dict):
        if set(limits) != LIMIT_KEYS or any(type(v) is not int or v <= 0 for v in limits.values()):
            raise ValueError("explicit positive integer limits required")
        if len(set(plan_ids)) != len(plan_ids):
            raise ValueError("duplicate plan IDs")
        self.plan = set(plan_ids)
        self.limits = limits
        self.db = sqlite3.connect(Path(path), timeout=0, isolation_level=None)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA journal_mode=DELETE")
        self.db.execute("CREATE TABLE IF NOT EXISTS metadata (id INTEGER PRIMARY KEY, body TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS calls (seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE, "
                        "batch INTEGER, request TEXT, reserve INTEGER, state TEXT, reply TEXT)")
        meta = _dumps({"identity": identity, "plan_ids": plan_ids, "plan_sha256": plan_sha256, "limits": limits})
        self.db.execute("BEGIN IMMEDIATE")
        old = self.db.execute("SELECT body FROM metadata WHERE id=1").fetchone()
        if old is not None and old[0] != meta:
            self.db.rollback()
            raise ValueError("resume identity, plan or limits changed")
        self.db.execute("INSERT OR IGNORE INTO metadata VALUES (1, ?)", (meta,))
        self.db.commit()

    def close(self):
        self.db.close()

    def rows(self):
        return [{"seq": r[0], "id": r[1], "batch": r[2], "request": json.loads(r[3]), "reserve": r[4], "state": r[5],
                 "reply": json.loads(r[6]) if r[6] else None}
                for r in self.db.execute("SELECT seq,id,batch,request,reserve,state,reply FROM calls ORDER BY seq")]

    def saved(self, request_id):
        row = self.db.execute("SELECT state, reply FROM calls WHERE id=?", (request_id,)).fetchone()
        if row is None:
            return None
        if row[0] != "response_saved":
            raise StopRun("uncertain_dispatch_requires_review_no_retry")
        return json.loads(row[1])

    def usage(self):
        attempts, tokens = 0, 0
        for r in self.rows():
            attempts += 1
            if r["state"] != "response_saved":
                tokens += r["reserve"]
                continue
            counts = (r["reply"]["input_tokens"], r["reply"]["output_tokens"])
            if any(type(n) is not int or n < 0 for n in counts):
                raise StopRun("unknown_usage_no_new_calls")
            tokens += max(r["reserve"], sum(counts))
        return attempts, tokens

    def dispatch_batch(self, items, backend):
        """items: [(request_id, request)]; backend has reserve_tokens(request) and generate(requests)."""
        ids = [i for i, _ in items]
        if len(set(ids)) != len(ids) or any(i not in self.plan for i in ids):
            raise ValueError("unscheduled or duplicate request in batch")
        bodies = {i: _dumps(req) for i, req in items}
        if any(len(b.encode()) > self.limits["request_bytes"] for b in bodies.values()):
            raise StopRun("request_byte_limit")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.db.execute("SELECT COUNT(*) FROM calls WHERE state!='response_saved'").fetchone()[0]:
                raise StopRun("uncertain_dispatch_requires_review_no_retry")
            if self.db.execute("SELECT COUNT(*) FROM calls WHERE reply LIKE '%\"stop\":%'").fetchone()[0]:
                raise StopRun("recorded_backend_stop")
            existing = {r[0]: (r[1], r[2]) for r in self.db.execute(
                f"SELECT id, request, reply FROM calls WHERE id IN ({','.join('?' * len(ids))})", ids)} if ids else {}
            for rid, (body, _) in existing.items():
                if body != bodies[rid]:
                    raise ValueError(f"resume request mismatch for {rid}")
            new = [(rid, req) for rid, req in items if rid not in existing]
            reserves = {}
            if new:
                attempts, tokens = self.usage()
                if attempts + len(new) > self.limits["attempts"]:
                    raise StopRun("attempt_limit")
                for rid, req in new:
                    n = backend.reserve_tokens(req)
                    if type(n) is not int or n <= 0:
                        raise StopRun("invalid_token_reservation")
                    reserves[rid] = n
                if tokens + sum(reserves.values()) > self.limits["reserved_tokens"]:
                    raise StopRun("token_reservation_limit")
                batch = (self.db.execute("SELECT COALESCE(MAX(batch), -1) FROM calls").fetchone()[0]) + 1
                self.db.executemany("INSERT INTO calls (id,batch,request,reserve,state,reply) VALUES (?,?,?,?,'dispatched',NULL)",
                                    [(rid, batch, bodies[rid], reserves[rid]) for rid, _ in new])
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        replies = {rid: json.loads(existing[rid][1]) for rid in existing}
        if new:
            # Durable dispatched markers now exist; an exception here leaves them uncertain on purpose.
            results = backend.generate([req for _, req in new])
            if len(results) != len(new):
                raise StopRun("backend_returned_wrong_count_uncertain")
            encoded = []
            for (rid, _), res in zip(new, results):
                if not REPLY_KEYS <= set(res):
                    raise StopRun("malformed_backend_reply_uncertain")
                counts = (res["input_tokens"], res["output_tokens"])
                if any(type(n) is not int or n < 0 for n in counts) or sum(counts) > reserves[rid]:
                    res = {**res, "stop": "usage_unknown_or_over_reservation"}
                body = _dumps(res)
                if len(body.encode()) > self.limits["response_bytes"]:
                    raise StopRun("response_size_limit_uncertain_review")
                encoded.append((body, rid))
                replies[rid] = res
            self.db.execute("BEGIN IMMEDIATE")
            self.db.executemany("UPDATE calls SET state='response_saved', reply=? WHERE id=?", encoded)
            self.db.commit()
        return [replies[rid] for rid in ids]
