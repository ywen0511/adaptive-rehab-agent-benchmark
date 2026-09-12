"""Synthetic fake-response integration fixtures and semantic replay, never an LLM eval."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
import shutil
import subprocess
import sys
import uuid
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .artifacts import environment_provenance, file_inventory, utc_now, write_json, write_jsonl
from .data import ROOT, json_hash, sha256
from .environment import DoseEnvironment, Episode, stream
from .language_variants import material
from .model import Parameters
from .pilot_adapter import (
    ARMS,
    Reply,
    ReservationLedger,
    audit_request,
    build_request,
    decode_request,
)
from .planning import PlanningPrior, allocation
from .policies import action_value, learning_weights

CONFIG_HASH = "393c6e902c29afb377117f871520f1e58334bfc52aeed0c081bd5d2defde93db"
FAMILY_HASH = "9dffd17c8b875075c81789fed86fa49560d7a9dec3227ba7a4bbc5dc05fe8e07"
CONFIG_PATH = "configs/experiments/pilot_offline_v1.json"
FAMILY_PATH = "configs/experiments/night_parameter_family.json"
PROMPT_PATH = "configs/prompts/pilot_task_v1.txt"
PROMPT_HASH = "9f65bfabaf875095445a2ee619abaece1fb11a12280ad56e02e7cd8635206082"


def load_inputs():
    config = json.loads((ROOT / CONFIG_PATH).read_text())
    family = json.loads((ROOT / FAMILY_PATH).read_text())
    if json_hash(config) != CONFIG_HASH or json_hash(family) != FAMILY_HASH:
        raise ValueError("Offline pilot config/family mismatch: declare a new reviewed version")
    if sha256(ROOT / PROMPT_PATH) != PROMPT_HASH:
        raise ValueError("Shared prompt hash mismatch")
    return config, family


def seed_for(config, world, name):
    raw = json.dumps([config["study_seed"], config["seed_namespace"], world, name]).encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:16], "little")


def prepare(config, family):
    def profile(alpha, noise):
        return Parameters(
            family["b"],
            family["D_intercept"] + family["D_slope"] * alpha,
            family["kappa_intercept"] + family["kappa_slope"] * alpha,
            family["tau_intercept"] + family["tau_slope"] * alpha,
            family["sigma_base"] * noise,
            family["q_base"] * noise**2,
        )

    worlds = []
    for cell, noise, init, repeat in itertools.product(
        config["cells"],
        config["noise_scales"],
        config["initializations"],
        range(config["replicates"]),
    ):
        key = f"{config['seed_namespace']}/{cell['name']}/{noise}/{init}/{repeat}"
        schedule_seed, env_seed = (
            seed_for(config, key, "schedule"),
            seed_for(config, key, "environment"),
        )
        gaps = (
            0.0,
            *map(
                float,
                np.random.default_rng(schedule_seed).choice(
                    config["gap_values"], size=config["horizon"] - 1, p=config["gap_probabilities"]
                ),
            ),
        )
        alphas = np.linspace(*family[cell["support"]], family["candidate_count"])
        weights = (
            np.ones(len(alphas))
            if cell["weights"] == "uniform"
            else np.exp(family["skew_log_slope"] * alphas)
        )
        weights /= weights.sum()
        prior = PlanningPrior(
            tuple(profile(a, noise) for a in alphas),
            tuple(config["gap_values"]),
            tuple(config["gap_probabilities"]),
            init,
            tuple(map(float, weights)),
        )
        episode = Episode(
            key,
            key,
            0,
            profile(cell["truth"], noise),
            gaps,
            tuple(config["action_units"]),
            config["dose_unit"],
            config["budget_units"],
            config["history_length"],
            init,
            "synthetic_offline_engineering_not_scientific_evaluation",
            True,
        )
        worlds.append(
            {
                "episode": asdict(episode),
                "prior": asdict(prior),
                "seed": env_seed,
                "schedule_seed": schedule_seed,
                "cell": cell["name"],
                "replicate": repeat,
                "noise_tape": {
                    name: stream(env_seed, key, name)
                    .standard_normal(config["horizon"] if name != "initial" else 1)
                    .tolist()
                    for name in ("process", "observation", "initial")
                },
            }
        )
    if len(worlds) != 24 or len({w["seed"] for w in worlds}) != 24:
        raise ValueError("Unexpected world count/seed collision")
    return worlds


def unpack(world):
    e = dict(world["episode"])
    e["parameters"] = Parameters(**e["parameters"])
    p = dict(world["prior"])
    p["candidates"] = tuple(Parameters(**raw) for raw in p["candidates"])
    return Episode(**e), PlanningPrior(**p)


def conditional_scores(episode, record):
    """Trusted scorer only: best continuation after every feasible current action."""
    weights = learning_weights(episode)
    table = np.array(
        [
            [action_value(episode, t, u, weights) for u in episode.action_units]
            for t in range(record.visit, len(episode.gaps))
        ]
    )
    scores = {}
    for j, u in enumerate(episode.action_units):
        if record.action_mask[j]:
            _, continuation = allocation(
                table[1:], episode.action_units, record.remaining_budget_units - u
            )
            scores[str(u)] = float((table[0, j] + continuation) / len(episode.gaps))
    best = max(scores.values())
    return {
        "conditional_values": scores,
        "losses": {u: best - v for u, v in scores.items()},
        "optimal_units": [int(u) for u, v in scores.items() if best - v <= 1e-10],
    }


def fake_reply(request, arm, fixture, index):
    """Deterministic test double, not a language model. Gets only the serialized request."""
    fields = decode_request(request, arm)
    feasible = [u for u, ok in zip(fields["action_units"], fields["action_mask"]) if ok]
    target = fields["remaining_budget_units"] / (fields["horizon"] - fields["visit"])
    dose = min(feasible, key=lambda u: (abs(u - target), u)) * fields["dose_unit"]
    raw, error = json.dumps({"normalized_dose": dose}), None
    if fixture == "mixed_failures":
        if index % 12 == 9:
            raise RuntimeError("Deliberate offline adapter exception fixture")
        cases = {
            1: ("not json", None),
            2: ('{"normalized_dose":0,"normalized_dose":1}', None),
            3: ('{"normalized_dose":true}', None),
            4: ('{"normalized_dose":NaN}', None),
            5: ('{"normalized_dose":0.375}', None),
            6: ('{"normalized_dose":1,"confidence":2}', None),
            7: (None, "timeout"),
            8: ("I cannot answer this fixture.", "refusal"),
            9: (None, "adapter_exception"),
            10: ("", None),
        }
        raw, error = cases.get(index % 12, (raw, error))
    elif fixture != "uniform":
        raise ValueError("Unknown fake-response recipe")
    # BYTES are an intentionally artificial metering unit, not model tokens or prices.
    return Reply(raw, error, len(json.dumps(request).encode()), len((raw or "").encode()))


def invoke_fake(request, arm, fixture, step, ledger):
    input_count = len(json.dumps(request).encode())
    attempt = ledger.reserve(input_count)  # Reserve BEFORE the test double is invoked.
    try:
        reply = fake_reply(request, arm, fixture, step)
    except Exception:
        # Known local fixture: no paid operation occurred, no unrestricted exception text.
        reply = Reply(None, "adapter_exception", input_count, 0)
    return attempt, reply


def execute_reply(env, reply):
    # Retain the provider body separately; errors cannot turn a dose-looking body into success.
    raw = None if reply.error else reply.raw
    _, reward, _, info = env.step(raw)
    return {"reward": reward, **info, "response_error": reply.error}


def metrics(probes, trajectories):
    groups = defaultdict(list)
    for row in trajectories:
        groups[(row["fixture"], row["arm"], row["world"])].append(row)
    episodes = []
    for (fixture, arm, world), rows in sorted(groups.items()):
        episodes.append(
            {
                "fixture": fixture,
                "arm": arm,
                "world": world,
                "steps": len(rows),
                "utility": math.fsum(r["execution"]["outcome"] for r in rows) / 12,
                "reward_sum": math.fsum(r["execution"]["reward"] for r in rows),
                "failures": sum(not r["execution"]["valid_action"] for r in rows),
                "remaining_budget": rows[-1]["execution"]["budget_after"],
            }
        )
    probe_groups = defaultdict(list)
    for row in probes:
        probe_groups[row["arm"]].append(row)
    return {
        "interpretation": "fake_response_engineering_only_not_llm_performance",
        "live_calls": 0,
        "actual_cost": 0,
        "probe_attempts": len(probes),
        "closed_loop_attempts": len(trajectories),
        "episode_metrics": episodes,
        "probe_metrics": {
            arm: {
                "count": len(rows),
                "failures": sum(not r["execution"]["valid_action"] for r in rows),
                "mean_conditional_loss": math.fsum(r["executed_conditional_loss"] for r in rows)
                / len(rows),
            }
            for arm, rows in sorted(probe_groups.items())
        },
    }


def generate(config, worlds, sink=lambda row: None):
    probes, trajectories, schedule = [], [], []
    cap = config["max_fixture_attempts"]
    ledger = ReservationLedger(cap, 32768, 512, cap * (32768 + 512), cap * (32768 + 512))
    for w in worlds:
        episode, prior = unpack(w)
        env = DoseEnvironment(episode, w["seed"])
        for step in range(config["horizon"]):
            record = env.observe()
            if step in config["probe_visits"]:
                scores = conditional_scores(episode, record)
                render_seed = seed_for(config, episode.key, f"render/probe/{step}")
                for arm in config["arms"]:
                    request = build_request(record, prior, arm, render_seed)
                    audit_request(request, record, prior, arm, render_seed)
                    attempt, reply = invoke_fake(request, arm, "uniform", step, ledger)
                    event = {
                        "id": attempt,
                        "stage": "probe",
                        "world": episode.key,
                        "arm": arm,
                        "step": step,
                        "fixture": "uniform",
                        "request": request,
                        "reply": asdict(reply),
                    }
                    sink(event)  # raw evidence before parsing/environment execution
                    ledger.settle(attempt, reply)
                    branch = DoseEnvironment(episode, w["seed"])
                    for row, present in zip(record.history, record.padding_mask):
                        if present:
                            branch.step({"normalized_dose": row[2]})
                    execution = execute_reply(branch, reply)
                    probes.append(
                        {
                            **event,
                            "render_seed": render_seed,
                            "canonical_record": asdict(record),
                            "changes": material(record, ARMS[arm][0], render_seed)["changes"],
                            "execution": execution,
                            "scores": scores,
                            "executed_conditional_loss": scores["losses"][
                                str(execution["executed_units"])
                            ],
                        }
                    )
                    schedule.append({"id": attempt, "status": "attempted"})
            request = build_request(record, prior, "J0", 0)
            env.step(fake_reply(request, "J0", "uniform", step).raw)
        for fixture in config["closed_loop_fixtures"]:
            for arm in config["closed_loop_arms"]:
                env = DoseEnvironment(episode, w["seed"])
                for step in range(config["horizon"]):
                    record = env.observe()
                    render_seed = seed_for(config, episode.key, f"render/closed/{step}")
                    request = build_request(record, prior, arm, render_seed)
                    audit_request(request, record, prior, arm, render_seed)
                    attempt, reply = invoke_fake(request, arm, fixture, step, ledger)
                    event = {
                        "id": attempt,
                        "stage": "closed",
                        "world": episode.key,
                        "arm": arm,
                        "step": step,
                        "fixture": fixture,
                        "request": request,
                        "reply": asdict(reply),
                    }
                    sink(event)
                    ledger.settle(attempt, reply)
                    execution = execute_reply(env, reply)
                    trajectories.append(
                        {
                            **event,
                            "render_seed": render_seed,
                            "canonical_record": asdict(record),
                            "execution": execution,
                        }
                    )
                    schedule.append({"id": attempt, "status": "attempted"})
    if ledger.stopped:
        raise ValueError(f"Unexpected fake fixture accounting stop: {ledger.stopped}")
    return probes, trajectories, schedule, asdict(ledger)


def request_plan(config, worlds):
    """Runner-only complete denominator, created before any fake response is requested."""
    plan = []
    for world in worlds:
        key = world["episode"]["key"]
        for step, arm in itertools.product(config["probe_visits"], config["arms"]):
            plan.append(
                {
                    "id": len(plan),
                    "stage": "probe",
                    "world": key,
                    "arm": arm,
                    "step": step,
                    "fixture": "uniform",
                }
            )
        for fixture, arm, step in itertools.product(
            config["closed_loop_fixtures"], config["closed_loop_arms"], range(config["horizon"])
        ):
            plan.append(
                {
                    "id": len(plan),
                    "stage": "closed",
                    "world": key,
                    "arm": arm,
                    "step": step,
                    "fixture": fixture,
                }
            )
    return plan


def record_interruption(run_dir):
    """Partial artifact has no complete metrics; preserve all planned and raw-response IDs."""
    planned_path = run_dir / "request_plan.json"
    raw_path = run_dir / "raw_events.jsonl"
    planned = json.loads(planned_path.read_text()) if planned_path.exists() else []
    recorded = {r["id"] for r in read_jsonl(raw_path)} if raw_path.exists() else set()
    write_json(
        run_dir / "interruption.json",
        {
            "planned": len(planned),
            "response_recorded": len(recorded),
            "not_attempted": len(planned) - len(recorded),
            "execution_status": "partial_unvalidated_reconstruct_from_raw_responses",
            "requests": [
                {**r, "status": "response_recorded" if r["id"] in recorded else "not_attempted"}
                for r in planned
            ],
        },
    )


def run():
    if os.environ.get("REHAB_PILOT_OFFLINE_SUPERVISED") != "offline_v1":
        raise ValueError("Use scripts/pilot_offline.py to enforce the separate resource ledger")
    config, family = load_inputs()
    run_dir = (
        ROOT
        / "outputs/runs"
        / (
            utc_now().replace(":", "").replace("-", "")[:15]
            + "_pilot_offline_"
            + uuid.uuid4().hex[:8]
        )
    )
    run_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "artifact_type": "pilot_offline_v1",
        "status": "running",
        "live_calls": 0,
        "run_id": run_dir.name,
        "config_sha256": json_hash(config),
        "remote_revision": None,
        "created_at": utc_now(),
    }
    write_json(run_dir / "manifest.json", manifest)
    try:
        worlds = prepare(config, family)
        write_json(run_dir / "config.resolved.json", config)
        write_json(run_dir / "worlds.json", worlds)
        write_json(run_dir / "request_plan.json", request_plan(config, worlds))
        write_json(
            run_dir / "input_provenance.json",
            {
                "source": "synthetic_only",
                "atlas": "not_used_not_hydrated_by_this_run",
                "clinical_data_sent": False,
                "files": [
                    {"path": p, "sha256": sha256(ROOT / p)}
                    for p in (CONFIG_PATH, FAMILY_PATH, PROMPT_PATH)
                ],
            },
        )
        shutil.copyfile(ROOT / PROMPT_PATH, run_dir / "prompt.snapshot.txt")
        shutil.copyfile(
            ROOT / "docs/REPRESENTATION_PILOT_PROTOCOL.md", run_dir / "protocol.draft.snapshot.md"
        )
        write_json(run_dir / "environment.json", environment_provenance())
        with (run_dir / "raw_events.jsonl").open("x") as log:

            def sink(row):
                log.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
                log.flush()

            probes, trajectories, scheduled, ledger = generate(config, worlds, sink)
        write_jsonl(run_dir / "probes.jsonl", probes)
        write_jsonl(run_dir / "trajectories.jsonl", trajectories)
        write_json(run_dir / "scheduled.json", scheduled)
        write_json(run_dir / "fake_accounting.json", ledger)
        write_json(run_dir / "metrics.json", metrics(probes, trajectories))
        write_jsonl(
            run_dir / "errors.jsonl",
            [
                {
                    "id": r["id"],
                    "stage": r["stage"],
                    "response_error": r["reply"]["error"],
                    "violation": r["execution"]["violation_reason"],
                }
                for r in probes + trajectories
                if not r["execution"]["valid_action"]
            ],
        )
        manifest.update(status="complete_local_unpublished", files=file_inventory(run_dir))
        write_json(run_dir / "manifest.json", manifest)
        replay(run_dir)
    except Exception as exc:
        record_interruption(run_dir)
        manifest.update(
            status="failed",
            failure_type=type(exc).__name__,
            failure_message=str(exc),
            files=file_inventory(run_dir),
        )
        write_json(run_dir / "manifest.json", manifest)
        raise
    return run_dir


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def replay_saved_responses(worlds, trajectories, config):
    """Reconstruct from cached raw responses only; never call even the fake provider."""
    grouped = defaultdict(list)
    for row in trajectories:
        grouped[(row["world"], row["fixture"], row["arm"])].append(row)
    expected = set(
        itertools.product(
            [w["episode"]["key"] for w in worlds],
            config["closed_loop_fixtures"],
            config["closed_loop_arms"],
        )
    )
    if set(grouped) != expected:
        raise ValueError("Missing/extra closed-loop groups")
    total = 0
    for w in worlds:
        episode, prior = unpack(w)
        for fixture, arm in itertools.product(
            config["closed_loop_fixtures"], config["closed_loop_arms"]
        ):
            rows = grouped[(episode.key, fixture, arm)]
            if [r["step"] for r in rows] != list(range(config["horizon"])):
                raise ValueError("Incomplete or nonchronological saved trajectory")
            env = DoseEnvironment(episode, w["seed"])
            for row in rows:
                r = env.observe()
                expected_seed = seed_for(config, episode.key, f"render/closed/{r.visit}")
                if row["render_seed"] != expected_seed or row["canonical_record"] != json.loads(
                    json.dumps(asdict(r))
                ):
                    raise ValueError("Saved observable history/seed mismatch")
                audit_request(row["request"], r, prior, arm, expected_seed)
                executed = execute_reply(env, Reply(**row["reply"]))
                if executed != row["execution"]:
                    raise ValueError("Saved raw-response execution mismatch")
                total += 1
    return total


def replay(run_dir):
    run_dir = Path(run_dir).resolve()
    manifest = json.loads((run_dir / "manifest.json").read_text())
    if (
        manifest["artifact_type"] != "pilot_offline_v1"
        or manifest["status"] != "complete_local_unpublished"
    ):
        raise ValueError("Not a complete offline pilot bundle")
    if manifest["live_calls"] != 0 or manifest["remote_revision"] is not None:
        raise ValueError("Offline artifact cannot claim live calls or remote publication")
    if manifest["files"] != file_inventory(run_dir):
        raise ValueError("Offline bundle inventory mismatch")
    config, family = load_inputs()
    expected_provenance = {
        "source": "synthetic_only",
        "atlas": "not_used_not_hydrated_by_this_run",
        "clinical_data_sent": False,
        "files": [
            {"path": p, "sha256": sha256(ROOT / p)} for p in (CONFIG_PATH, FAMILY_PATH, PROMPT_PATH)
        ],
    }
    if json.loads((run_dir / "input_provenance.json").read_text()) != expected_provenance:
        raise ValueError("Input/template provenance mismatch")
    if (run_dir / "prompt.snapshot.txt").read_bytes() != (ROOT / PROMPT_PATH).read_bytes():
        raise ValueError("Prompt snapshot mismatch")
    if json.loads((run_dir / "config.resolved.json").read_text()) != config or manifest[
        "config_sha256"
    ] != json_hash(config):
        raise ValueError("Saved config mismatch")
    worlds = prepare(config, family)
    if json.loads(json.dumps(worlds)) != json.loads((run_dir / "worlds.json").read_text()):
        raise ValueError("World/seed/prior semantic mismatch")
    replay_saved_responses(worlds, read_jsonl(run_dir / "trajectories.jsonl"), config)
    planned = request_plan(config, worlds)
    if json.loads((run_dir / "request_plan.json").read_text()) != planned:
        raise ValueError("Preplanned request denominator mismatch")
    events = []
    probes, trajectories, scheduled, ledger = generate(config, worlds, events.append)
    expected = {
        "probes.jsonl": probes,
        "trajectories.jsonl": trajectories,
        "raw_events.jsonl": events,
    }
    for name, rows in expected.items():
        if read_jsonl(run_dir / name) != json.loads(json.dumps(rows)):
            raise ValueError(f"Semantic request/response/action/score replay mismatch: {name}")
    for name, value in {
        "scheduled.json": scheduled,
        "fake_accounting.json": ledger,
        "metrics.json": metrics(probes, trajectories),
    }.items():
        if json.loads((run_dir / name).read_text()) != value:
            raise ValueError(f"Semantic accounting/metric mismatch: {name}")
    expected_errors = [
        {
            "id": r["id"],
            "stage": r["stage"],
            "response_error": r["reply"]["error"],
            "violation": r["execution"]["violation_reason"],
        }
        for r in probes + trajectories
        if not r["execution"]["valid_action"]
    ]
    if read_jsonl(run_dir / "errors.jsonl") != expected_errors:
        raise ValueError("Failure denominator/error inventory mismatch")
    # Independent reward reconstruction from SAVED outcomes, not the cached summary.
    totals = defaultdict(list)
    for row in read_jsonl(run_dir / "trajectories.jsonl"):
        totals[(row["fixture"], row["arm"], row["world"])].append(row["execution"]["outcome"])
    for row in json.loads((run_dir / "metrics.json").read_text())["episode_metrics"]:
        mean = math.fsum(totals[(row["fixture"], row["arm"], row["world"])]) / 12
        if not math.isclose(mean, row["reward_sum"], abs_tol=1e-12):
            raise ValueError("Outcome/reward reconstruction mismatch")
    return {
        "status": "passed",
        "probes": len(probes),
        "trajectory_steps": len(trajectories),
        "live_calls": 0,
        "scope": "fake-response regeneration and semantic replay",
    }


def portable():
    """Same-machine isolated venv/copied checkout, offline and no private data copy."""
    config, _ = load_inputs()
    destination = ROOT / ".handoff_checks" / ("pilot_" + uuid.uuid4().hex[:12])
    checkout = destination / "checkout"
    checkout.mkdir(parents=True)
    for name in ("src", "configs", "schemas", "docs"):
        shutil.copytree(ROOT / name, checkout / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("pyproject.toml", "uv.lock", "README.md", "LICENSE", ".python-version"):
        shutil.copyfile(ROOT / name, checkout / name)
    # Reinstall into a fresh venv from the public offline cache; no dependency symlinks.
    (checkout / "scripts").mkdir()
    shutil.copyfile(ROOT / "scripts/pilot_offline.py", checkout / "scripts/pilot_offline.py")
    uv_candidates = [ROOT / ".bootstrap/bin/uv", Path(sys.executable).parent / "uv"]
    executable = shutil.which("uv") or next((str(p) for p in uv_candidates if p.is_file()), None)
    if not executable:
        raise ValueError(
            "Isolated uv executable must be on PATH for portability; no download attempted"
        )
    cache_result = subprocess.run(
        [executable, "cache", "dir"], capture_output=True, text=True, check=True, timeout=10
    )
    cache = destination / "public_dependency_cache"
    shutil.copytree(Path(cache_result.stdout.strip()), cache)
    result = subprocess.run(
        [
            executable,
            "--cache-dir",
            str(cache),
            "sync",
            "--offline",
            "--locked",
            "--all-groups",
            "--python",
            sys.executable,
        ],
        cwd=checkout,
        capture_output=True,
        text=True,
        timeout=90,
    )
    (destination / "install.log").write_text(result.stdout + result.stderr)
    if result.returncode:
        raise ValueError("Copied checkout offline install failed; inspect retained install.log")
    python = checkout / ".venv/bin/python"
    import_check = subprocess.run(
        [
            str(python),
            "-I",
            "-c",
            "import sys; from pathlib import Path; from rehab_benchmark import pilot_offline as p; "
            "assert p.ROOT == Path(sys.argv[1]); assert Path(sys.prefix) == p.ROOT / '.venv'; "
            "print(p.__file__)",
            str(checkout),
        ],
        cwd=destination,
        capture_output=True,
        text=True,
        timeout=15,
    )
    (destination / "isolated_import.log").write_text(import_check.stdout + import_check.stderr)
    if import_check.returncode:
        raise ValueError("Installed isolated import resolves outside copied checkout")
    result = subprocess.run(
        [str(python), "-I", str(checkout / "scripts/pilot_offline.py"), "run", "--child"],
        cwd=destination,
        capture_output=True,
        text=True,
        timeout=90,
    )
    (destination / "run_replay.log").write_text(result.stdout + result.stderr)
    if result.returncode or str(checkout) not in result.stdout:
        raise ValueError("Isolated copied import/run/replay failed")
    return {
        "checkout": str(checkout.relative_to(ROOT)),
        "status": "passed",
        "source_config": json_hash(config),
        "limitation": "same macOS machine; cached public deps; no remote inputs",
    }
