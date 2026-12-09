"""Paired CPU timing and untimed gain checks for two policies on the 153-case extension."""

import csv
import json
import os
import platform
import sys
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from icaps27.analysis import boot_index, summarize
from icaps27.extension import REPORT, RUN, pop
from icaps27.planner import Case

OUT = Path("reports/icaps27_replanning_followup")
METHODS = ("fixed_P1_P8", "direct_P2")


def timed_episode(episode, prior, method):
    start = perf_counter_ns()
    case = Case(episode, prior, privileged=False)
    if method == "direct_P2":
        policy = case.planners({2})[2]["policy"]
        actions = case.follow(policy)
    else:
        tables = case.planners({1, 8})
        deeper, base = tables[8]["policy"], tables[1]["policy"]
        budget = case.B
        actions = []
        for visit in range(case.n):
            policy = deeper if visit < 2 else base
            action = int(policy[visit, budget])
            actions.append(action)
            budget -= case.units[action]
    elapsed = (perf_counter_ns() - start) / 1e6
    return actions, elapsed


def main():
    threads = {
        k: os.environ.get(k)
        for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
    }
    if set(threads.values()) != {"1"}:
        raise RuntimeError("Run with all three numerical thread limits set to 1")
    data = pop.load_restricted(RUN / "private/population.json")
    with (REPORT / "extension153_cells.csv").open() as f:
        cells = {(r["case"], int(r["depth"])): r for r in csv.DictReader(f) if r["calls"] == "2"}
    assert len(data["test_keys"]) == 153
    rows, patients = [], []
    for i, key in enumerate(data["test_keys"]):
        cid = data["run_ids"][key]
        episode = data["episode_objects"][key]
        prior = data["priors"][f"task/{episode.task_code}"]
        score = Case(episode, prior)
        plans = score.planners({1, 2, 8})
        expected = {
            METHODS[0]: score.scheduled(plans[1]["policy"], plans[8]["policy"], {0, 1})[1],
            METHODS[1]: score.follow(plans[2]["policy"]),
        }
        if i == 0:
            for method in METHODS:
                timed_episode(episode, prior, method)
        times = {m: [] for m in METHODS}
        for repeat in range(3):
            order = METHODS if (i + repeat) % 2 == 0 else METHODS[::-1]
            for slot, method in enumerate(order):
                actions, ms = timed_episode(episode, prior, method)
                assert actions == expected[method]
                times[method].append(ms)
                rows.append(
                    dict(case=cid, repeat=repeat + 1, position=slot + 1, method=method, total_ms=ms)
                )
        regret = [(score.vstar[0, score.B] - score.rollout(expected[m])) * 1000 for m in METHODS]
        r1, r2 = cells[cid, 1], cells[cid, 2]
        assert abs(regret[0] - (float(r1["base_regret"]) - float(r1["fixed_gain"]))) < 1e-9
        assert abs(regret[1] - float(r2["base_regret"])) < 1e-9
        patients.append((cid, np.median(times[METHODS[0]]) - np.median(times[METHODS[1]]), *regret))
    patients.sort()
    stats = {}
    for method, col in zip(METHODS, (2, 3)):
        ms = [r["total_ms"] for r in rows if r["method"] == method]
        stats[method] = dict(
            median_ms=float(np.median(ms)),
            p95_ms=float(np.percentile(ms, 95)),
            mean_regret=float(np.mean([p[col] for p in patients])),
        )
    idx = boot_index(len(patients))
    result = dict(
        platform=platform.platform(),
        processor=platform.processor(),
        python=sys.version.split()[0],
        numpy=np.__version__,
        threads=threads,
        cases=len(patients),
        repeats=3,
        timings=len(rows),
        methods=stats,
        fixed_minus_direct_ms=summarize([p[1] for p in patients], idx),
        direct_minus_fixed_return=summarize([p[2] - p[3] for p in patients], idx),
    )
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "paired_cpu_latency.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (OUT / "timing_summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
