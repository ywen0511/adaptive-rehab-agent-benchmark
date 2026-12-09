"""Local CPU replay of the released Qwen fixed-calendar decisions."""

import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from icaps27.analysis import boot_index, summarize
from icaps27.extension import RUN, pop, prep


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_assets", type=Path, help="Directory of downloaded Release assets")
    parser.add_argument("--population", type=Path, default=RUN / "private/population.json")
    args = parser.parse_args()
    report = Path("reports/runs/icaps27-extension-20261208031814")
    asset = args.release_assets / "Qwen--Qwen3-8B-steps.jsonl.gz"
    expected = dict(
        line.strip().split()[::-1]
        for line in (report / "RELEASE_SHA256SUMS").read_text().splitlines()
    )
    assert hashlib.sha256(asset.read_bytes()).hexdigest() == expected[asset.name]
    csvfile = report / "gpu_episodes.csv"
    assert (
        hashlib.sha256(csvfile.read_bytes()).hexdigest()
        == json.loads((report / "SHA256.json").read_text())[csvfile.name]
    )
    data = pop.load_restricted(args.population)
    with csvfile.open() as f:
        gains = {
            r["case"]: float(r["gain"])
            for r in csv.DictReader(f)
            if r["arm"] == "json_fixed" and r["model"] == "Qwen/Qwen3-8B"
        }
    steps = defaultdict(list)
    with gzip.open(asset, "rt") as f:
        for line in f:
            row = json.loads(line)
            if row["arm"] == "json_fixed":
                steps[row["case"]].append(row)
    assert len(steps) == len(gains) == 153 and set(steps) == set(gains)
    rows = []
    for key in data["test_keys"]:
        cid = data["run_ids"][key]
        c, plans = prep(data, key, [1])
        policy = plans[1]["policy"]
        log = sorted(steps[cid], key=lambda x: x["visit"])
        assert [r["visit"] for r in log] == list(range(c.n))
        assert [r["visit"] for r in log if r["call"]] == [0, 1]
        actions = [c.units.index(r["executed_units"]) for r in log]
        budget = c.B
        differences = []
        optimal = []
        for t, r in enumerate(log):
            base = int(policy[t, budget])
            assert c.units[base] == r["base_units"] and r["budget_before"] == budget
            if t < 2:
                q = c.qstar(t, budget)
                optimal.append(float(q[actions[t]] - q[base]) * 1000)
                differences.append(r["executed_units"] - r["base_units"])
            budget -= r["executed_units"]

        def trajectory(k):
            prefix = actions[:k]
            remaining = c.B - sum(c.units[j] for j in prefix)
            return prefix + c.follow(policy, k, remaining)

        paths = [trajectory(k) for k in range(3)]
        assert paths[2] == actions
        v0, v1, v2 = [c.rollout(path) for path in paths]
        first, second, total = (v1 - v0) * 1000, (v2 - v1) * 1000, (v2 - v0) * 1000
        assert abs(total - gains[cid]) < 1e-9 and abs(first + second - total) < 1e-9
        rows.append(
            dict(
                case=cid,
                dose_delta_1=differences[0],
                dose_delta_2=differences[1],
                oracle_delta_1=optimal[0],
                oracle_delta_2=optimal[1],
                first_only=first,
                second_given_first=second,
                both=total,
                released=gains[cid],
            )
        )
    assert len(rows) == 153 and {r["case"] for r in rows} == set(gains)
    rows.sort(key=lambda r: r["case"])
    folder = Path("reports/icaps27_replanning_followup")
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "patient_replay.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summaries = {}
    for label, subset in [("all", rows), ("first_changed", [r for r in rows if r["dose_delta_1"]])]:
        idx = boot_index(len(subset))
        summaries[label] = {}
        for col in ("first_only", "second_given_first", "both", "oracle_delta_1", "oracle_delta_2"):
            values = np.array([r[col] for r in subset])
            summaries[label][col] = dict(
                **summarize(values, idx),
                positive=int(sum(values > 1e-9)),
                negative=int(sum(values < -1e-9)),
                tie=int(sum(abs(values) <= 1e-9)),
            )
    result = dict(
        unit="0.001 repetitions/s",
        subset="Qwen3-8B, H1/K2, JSON fixed calendar",
        verified_steps=sum(map(len, steps.values())),
        max_abs_published_difference=max(abs(r["both"] - r["released"]) for r in rows),
        max_abs_decomposition_difference=max(
            abs(r["first_only"] + r["second_given_first"] - r["both"]) for r in rows
        ),
        estimates=summaries,
    )
    (folder / "qwen_summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
