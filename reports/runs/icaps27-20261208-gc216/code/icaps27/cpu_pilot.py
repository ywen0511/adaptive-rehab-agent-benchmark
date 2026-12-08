"""Development-only opportunity audit. Run from the project root (see the handoff)."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from fullstudy.atlas_build import assign_splits, build_episodes

from followup24.audit_evidence import Oracle
from followup24.permissions import assert_no_truth, build_priors, planning_prior
from rehab_benchmark.planning import allocation, expected_values


def select(metadata, count):
    """Stable episode order, one per validation patient; never use a response or value."""
    eligible = sorted(
        (m for m in metadata if m["validation"]), key=lambda m: m["source_episode_sha256"]
    )
    selected = {}
    for m in eligible:
        selected.setdefault(m["patient_cluster"], m)
        if len(selected) == count:
            return list(selected.values())
    raise ValueError("Too few distinct validation patients")


def proposals(values, units, budget, depths):
    """Unit indices for every feasible state. Terminal policy spends residual dose uniformly."""
    n = len(values)
    budgets = np.arange(budget + 1)
    tail = np.zeros((n + 1, budget + 1))
    legal = []
    for t in range(n):
        legal.append([budgets >= u + (n - t - 1) * units[0] for u in units])
    for t in reversed(range(n)):
        distance = np.stack(
            [
                np.where(valid, abs(budgets / (n - t) - u), np.inf)
                for u, valid in zip(units, legal[t])
            ]
        )
        chosen = distance.argmin(axis=0)
        tail[t] = -np.inf
        for j, u in enumerate(units):
            b = budgets[(chosen == j) & legal[t][j]]
            tail[t, b] = values[t, j] + tail[t + 1, b - u]
    previous = tail
    policies = {}
    for depth in range(1, max(depths) + 1):
        current = np.zeros_like(tail)
        policy = np.full((n, budget + 1), -1, dtype=int)
        for t in reversed(range(n)):
            options = np.full((len(units), budget + 1), -np.inf)
            for j, u in enumerate(units):
                b = budgets[legal[t][j]]
                options[j, b] = values[t, j] + previous[t + 1, b - u]
            current[t] = options.max(axis=0)
            good = np.isfinite(current[t])
            policy[t, good] = options.argmax(axis=0)[good]
        if depth in depths:
            policies[depth] = policy
        previous = current
    return policies, previous[0, budget]


def ceilings(values, units, budget, base, reviewer=None):
    """Best expected episode return for 0..T changes, counting departures from current base."""
    n = len(values)
    budgets = np.arange(budget + 1)
    following = np.zeros((n + 1, budget + 1))
    for t in reversed(range(n)):
        current = np.full_like(following, -np.inf)
        for j, u in enumerate(units):
            legal = budgets >= u + (n - t - 1) * units[0]
            same = budgets[legal & (base[t] == j)]
            current[:, same] = np.maximum(current[:, same], values[t, j] + following[:, same - u])
            change = legal & (base[t] != j)
            if reviewer is not None:
                change &= reviewer[t] == j
            b = budgets[change]
            current[1:, b] = np.maximum(current[1:, b], values[t, j] + following[:-1, b - u])
        following = current
    return following[:, budget]


def scheduled_value(values, units, budget, base, reviewer, visits):
    result = 0.0
    for t in range(len(values)):
        j = int((reviewer if t in visits else base)[t, budget])
        assert j >= 0
        result += values[t, j]
        budget -= units[j]
    return result


def evaluate(e, ctx):
    n, units, budget = len(e.gaps), e.action_units, e.budget_units
    prior = planning_prior(ctx)
    forecast = expected_values(prior, prior.candidate_probabilities, n, units, e.dose_unit) / n
    ordinary, full = proposals(forecast, units, budget, {1, 3, 5, 8, n})
    assert np.isclose(full, allocation(forecast, units, budget)[1], atol=1e-12, rtol=0)
    scorer = Oracle(e)
    truth = scorer.a / n
    rows = []
    for h in (1, 3, 5):
        p, deep = ordinary[h], ordinary[8]
        free = ceilings(truth, units, budget, p)
        restricted = ceilings(truth, units, budget, p, deep)
        base = scheduled_value(truth, units, budget, p, deep, ())
        assert abs(base - free[0]) < 1e-11 and abs(base - restricted[0]) < 1e-11
        assert abs(free[-1] - scorer.value / n) < 1e-11
        assert np.all(np.diff(free) >= -1e-11) and np.all(np.diff(restricted) >= -1e-11)
        assert np.all(restricted <= free + 1e-11)
        # Independent exhaustive timing check at K=2, including the option to make no change.
        returns = [
            scheduled_value(truth, units, budget, p, deep, pair)
            for pair in combinations(range(n), 2)
        ]
        best = max(
            [base]
            + returns
            + [scheduled_value(truth, units, budget, p, deep, [t]) for t in range(n)]
        )
        assert abs(best - restricted[2]) < 1e-11
        rows.append(
            dict(
                depth=h,
                base_regret=free[-1] - base,
                free1=free[1] - base,
                free2=free[2] - base,
                free4=free[4] - base,
                reviewer2=restricted[2] - base,
                random2=np.mean(returns) - base,
            )
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="Directory for aggregate CSV and provenance"
    )
    parser.add_argument(
        "--restricted", type=Path, required=True, help="Private per-case evidence directory"
    )
    args = parser.parse_args()
    episodes, meta, inputs = build_episodes()
    assign_splits(meta, inputs["tasks"])
    by_key = {e.key: e for e in episodes}
    for m in meta:
        m["patient_cluster"] = by_key[m["key"]].patient_cluster
    cases = select(meta, 32)
    by_meta = {m["key"]: m for m in meta}
    priors = build_priors(by_key, meta, {m["patient_cluster"] for m in cases})
    local = []
    for m in cases:
        e = by_key[m["key"]]
        ctx = priors[f"task/{e.task_code}"]
        assert_no_truth(ctx, e, by_meta)
        for row in evaluate(e, ctx):
            local.append(dict(patient=e.patient_cluster, key=e.key, **row))
    grouped = defaultdict(list)
    for row in local:
        grouped[row["depth"]].append(row)
    summary = []
    for h, rows in sorted(grouped.items()):
        summary.append(
            dict(
                depth=h,
                patients=len(rows),
                **{
                    key: 1000 * float(np.mean([r[key] for r in rows]))
                    for key in rows[0]
                    if key not in {"key", "patient", "depth"}
                },
            )
        )
    args.out.mkdir(parents=True, exist_ok=True)
    args.restricted.mkdir(parents=True, exist_ok=True)
    for path, rows in (
        (args.out / "development_opportunity.csv", summary),
        (args.restricted / "per_case.csv", local),
    ):
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (args.restricted / "priors.json").write_text(json.dumps(priors, sort_keys=True))
    ids = [m["key"] for m in cases]
    (args.restricted / "pilot_cases.json").write_text(json.dumps(ids))
    receipt = dict(
        status="measured_development_only",
        units="0.001 reps/s, all gains vs same depth",
        cohort="historical atlas; validation episodes only, one per patient",
        grid="historical temporal-training grid, across patients; refit on patient-training data for final",
        cases=len(ids),
        atlas_episodes=len(meta),
        simulator_inputs=inputs["supplement_manifest_sha256"],
        ordered_case_digest=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
        bootstrap="none; exploratory development pilot",
        passed=[
            "full prior DP",
            "C0 equals base",
            "C16 equals oracle",
            "monotone ceilings",
            "reviewer ceiling <= free ceiling",
            "exhaustive timing vs reviewer DP at K=2",
        ],
    )
    (args.out / "pilot_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
