"""C1: locate the first divergence between two runs that differ only in an unused fallback.

If a fallback policy never fires, it cannot change what is executed, so two runs of the same model
on the same environment and seed must produce identical traces. Where they do not, the reviewed
write-up attributed the difference to serving nondeterminism without establishing it. This module
finds the first step at which two paired episodes differ and classifies what differs there:

- `model_output` — identical observation histories up to the step, different action chosen.
- `environment` — identical action taken from an identical observation, different next observation.
- `substitution` — a substitution actually occurred at or before the step, so the fallback is not
  unused and the invariant does not apply.
- `length_only` — one trace is a prefix of the other.

Classification uses only saved artefacts; where a field needed to separate two causes is absent, the
episode is reported as `undetermined` with the missing field named rather than assigned a cause.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path


def episodes(results_dir: Path):
    """Map (task, run index) -> {'json': path, 'csv': path or None}."""
    out = {}
    for j in sorted(results_dir.glob("**/*_run_*.json")):
        m = re.search(r"(.+)_run_(\d+)\.json$", j.name)
        if not m:
            continue
        key = (j.parent.name, int(m.group(2)))
        csv_path = j.with_suffix(".csv")
        out[key] = {"json": j, "csv": csv_path if csv_path.exists() else None}
    return out


def read_trace(path: Path):
    with open(path) as fh:
        return list(csv.DictReader(fh))


def compare(dir_a: Path, dir_b: Path, label_a: str, label_b: str):
    ea, eb = episodes(dir_a), episodes(dir_b)
    shared = sorted(set(ea) & set(eb))
    rows, causes = [], Counter()
    for key in shared:
        ja = json.loads(ea[key]["json"].read_text())
        jb = json.loads(eb[key]["json"].read_text())
        subs_a = len(ja.get("failed_candidates") or [])
        subs_b = len(jb.get("failed_candidates") or [])
        row = {
            "task": key[0], "run": key[1],
            "seed_a": ja.get("seed"), "seed_b": jb.get("seed"),
            "substitutions_a": subs_a, "substitutions_b": subs_b,
            "steps_a": ja.get("num_steps"), "steps_b": jb.get("num_steps"),
            "progression_a": ja.get("progression"), "progression_b": jb.get("progression"),
            "identical_outcome": int(ja.get("progression") == jb.get("progression")
                                     and ja.get("num_steps") == jb.get("num_steps")),
        }
        if subs_a or subs_b:
            row.update(first_divergence_step="NA", cause="substitution_occurred",
                       detail="a fallback fired, so the unused-fallback invariant does not apply")
            causes["substitution_occurred"] += 1
            rows.append(row); continue
        if not ea[key]["csv"] or not eb[key]["csv"]:
            row.update(first_divergence_step="NA", cause="undetermined",
                       detail="no saved trajectory; cannot locate a divergence step")
            causes["undetermined"] += 1
            rows.append(row); continue
        ta, tb = read_trace(ea[key]["csv"]), read_trace(eb[key]["csv"])
        n = min(len(ta), len(tb))
        first = None
        for i in range(n):
            if ta[i].get("Action") != tb[i].get("Action") or \
               ta[i].get("Observation") != tb[i].get("Observation"):
                first = i
                break
        if first is None:
            if len(ta) == len(tb):
                row.update(first_divergence_step="NA", cause="identical_trace", detail="")
                causes["identical_trace"] += 1
            else:
                row.update(first_divergence_step=n, cause="length_only",
                           detail=f"{label_a} has {len(ta)} steps, {label_b} has {len(tb)}")
                causes["length_only"] += 1
            rows.append(row); continue
        same_obs = ta[first].get("Observation") == tb[first].get("Observation")
        same_act = ta[first].get("Action") == tb[first].get("Action")
        if same_obs and not same_act:
            cause = "model_output"
            detail = "identical observation at the divergent step, different action chosen"
        elif same_act and not same_obs:
            cause = "environment"
            detail = "identical action, different observation at the same index"
        else:
            cause = "observation_and_action"
            detail = "both differ at the first divergent step"
        row.update(first_divergence_step=first, cause=cause, detail=detail)
        causes[cause] += 1
        rows.append(row)
    return rows, causes


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir-a", type=Path, required=True)
    ap.add_argument("--dir-b", type=Path, required=True)
    ap.add_argument("--label-a", default="A")
    ap.add_argument("--label-b", default="B")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tag", required=True)
    a = ap.parse_args(argv)
    rows, causes = compare(a.dir_a, a.dir_b, a.label_a, a.label_b)
    a.out.mkdir(parents=True, exist_ok=True)
    if rows:
        with open(a.out / f"divergence_{a.tag}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
    summary = {"tag": a.tag, "condition_a": a.label_a, "condition_b": a.label_b,
               "paired_episodes": len(rows), "causes": dict(sorted(causes.items())),
               "episodes_with_identical_outcome": sum(r["identical_outcome"] for r in rows),
               "zero_substitution_episodes": sum(1 for r in rows
                                                 if r["substitutions_a"] == 0 == r["substitutions_b"])}
    (a.out / f"divergence_{a.tag}.json").write_text(json.dumps(summary, indent=1, sort_keys=True))
    print(json.dumps(summary, indent=1, sort_keys=True))
    for r in rows[:6]:
        print("  %-8s run %-3s subs=%s/%s steps=%s/%s prog=%.4f/%.4f first_div=%s cause=%s" % (
            r["task"], r["run"], r["substitutions_a"], r["substitutions_b"], r["steps_a"],
            r["steps_b"], float(r["progression_a"]), float(r["progression_b"]),
            r["first_divergence_step"], r["cause"]))


if __name__ == "__main__":
    main()
