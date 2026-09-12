"""Connected model -> saved responses -> M1 -> replay -> publication workflow.

Offline demo uses an explicit fake transport. Live factories are locked independently
of this orchestration; choosing a config never grants authority or verifies billing.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from .artifacts import environment_provenance
from .data import json_hash
from .delivery import inventory
from .runtime import run_closed, run_probes


class FakeTransport:
    identity = {"backend": "runtime_fixture_fake_v1_not_llm"}

    def reserve_tokens(self, request):
        return 33280

    def __call__(self, request):
        from dataclasses import asdict

        from .pilot_offline import fake_reply

        arm = "J0" if request["messages"][1]["content"].startswith("{") else "L0"
        return {
            "reply": asdict(fake_reply(request, arm, "uniform", 0)),
            "metadata": {"fake": True, "metering": "artificial_bytes_not_tokens"},
        }


def write(path, data):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temp.replace(path)


def execute(directory, worlds, backend, limits, stage="probes"):
    if stage not in {"probes", "closed"}:
        raise ValueError("Unsupported runtime stage")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    config = {"worlds": worlds, "backend": backend.identity, "limits": limits, "stage": stage}
    config = json.loads(json.dumps(config, allow_nan=False))
    if (directory / "config.json").exists():
        if json.loads((directory / "config.json").read_text()) != config:
            raise ValueError("Resume configuration changed")
    else:
        if any(directory.iterdir()):
            raise ValueError("New run directory must be empty")
        write(directory / "config.json", config)
        write(directory / "environment.json", environment_provenance())
    manifest = {
        "artifact_type": "runtime_workflow_v1",
        "status": "running",
        "config_sha256": json_hash(config),
        "remote_revision": None,
        "backend": backend.identity,
    }
    write(directory / "manifest.json", manifest)
    try:
        runner = run_probes if stage == "probes" else run_closed
        result = runner(worlds, backend, directory / "responses.sqlite", limits)
        write(directory / "result.json", result)
        manifest["status"] = "complete_local_unpublished"
    except Exception as error:
        manifest.update(status="interrupted", failure_type=type(error).__name__)
        raise
    finally:
        # SQLite is the durable request/response journal, including uncertain attempts.
        # Export for human/portable inspection after the journal connection is closed.
        import sqlite3

        db = sqlite3.connect(directory / "responses.sqlite")
        try:
            rows = (
                db.execute("SELECT id,request,state,reply FROM calls ORDER BY rowid").fetchall()
                if db.execute("SELECT name FROM sqlite_master WHERE name='calls'").fetchone()
                else []
            )
            with (directory / "events.jsonl").open("w") as out:
                for rid, req, state, reply in rows:
                    out.write(
                        json.dumps(
                            {
                                "id": rid,
                                "request": json.loads(req),
                                "state": state,
                                "reply": json.loads(reply) if reply else None,
                            },
                            sort_keys=True,
                        )
                        + "\n"
                    )
        finally:
            db.close()
        manifest["files"] = [r for r in inventory(directory) if r["path"] != "manifest.json"]
        write(directory / "manifest.json", manifest)
    validate(directory)
    return directory


def validate(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    if (
        manifest["artifact_type"] != "runtime_workflow_v1"
        or manifest["status"] != "complete_local_unpublished"
    ):
        raise ValueError("Incomplete/unsupported runtime bundle")
    if manifest["files"] != [r for r in inventory(directory) if r["path"] != "manifest.json"]:
        raise ValueError("Runtime bundle inventory mismatch")
    config = json.loads((directory / "config.json").read_text())
    if json_hash(config) != manifest["config_sha256"] or config["backend"] != manifest["backend"]:
        raise ValueError("Runtime configuration mismatch")

    class SavedOnly:
        identity = config["backend"]

        def __call__(self, request):
            raise AssertionError("Replay must not invoke any transport")

        def reserve_tokens(self, request):
            raise AssertionError("Replay must not reserve a new call")

    # Do not let SQLite touch immutable original bytes during reconstruction.
    with tempfile.TemporaryDirectory(prefix="runtime_replay_", dir=directory.parent) as scratch:
        database = Path(scratch) / "responses.sqlite"
        shutil.copyfile(directory / "responses.sqlite", database)
        runner = run_probes if config["stage"] == "probes" else run_closed
        rebuilt = runner(
            config["worlds"], SavedOnly(), database, config["limits"], replay_only=True
        )
        if rebuilt != json.loads((directory / "result.json").read_text()):
            raise ValueError("Runtime semantic result mismatch")
        import sqlite3

        db = sqlite3.connect(database)
        rows = db.execute("SELECT id,request,state,reply FROM calls ORDER BY rowid").fetchall()
        db.close()
        events = [
            {
                "id": rid,
                "request": json.loads(req),
                "state": state,
                "reply": json.loads(reply) if reply else None,
            }
            for rid, req, state, reply in rows
        ]
        if events != [
            json.loads(line) for line in (directory / "events.jsonl").read_text().splitlines()
        ]:
            raise ValueError("Exported raw events differ from durable journal")
    return {
        "status": "semantic_replay_passed",
        "attempts": rebuilt["attempted"],
        "new_model_calls": 0,
    }


def demo(directory):
    from .pilot_offline import load_inputs, prepare

    config, family = load_inputs()
    worlds = prepare(config, family)[:1]
    return execute(
        directory,
        worlds,
        FakeTransport(),
        {"attempts": 24, "request_bytes": 32768, "response_bytes": 65536, "total_tokens": 1000000},
    )
