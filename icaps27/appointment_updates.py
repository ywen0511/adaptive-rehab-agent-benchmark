"""Rolling confirmed-interval study. Run development before validation. CPU only."""

import argparse
import csv
import gzip
import json
from dataclasses import replace
from hashlib import sha256
from itertools import combinations
from pathlib import Path

import numpy as np

from followup24.permissions import planning_prior
from rehab_benchmark.planning import expected_values
from icaps27.analysis import boot_index, summarize
from icaps27.extension import RUN, TOL, pop, read, schedule_values, tm
from icaps27.planner import Case
from icaps27.trigger_sensitivity import write_rows

OUT = Path("reports/icaps27_appointment_updates")
PAIRS = list(combinations(range(16), 2))
FUTURES = ("early", "middle", "late")


def futures(gaps):
    intervals = gaps[1:]
    indices = set(sorted(range(15), key=lambda i: (intervals[i], i))[:3])
    block = [g for i, g in enumerate(intervals) if i in indices]
    rest = [g for i, g in enumerate(intervals) if i not in indices]
    versions = [tuple([0.0, *rest[:i], *block, *rest[i:]]) for i in (2, 6, 10)]
    assert all(sorted(v) == sorted(gaps) and v[:3] == versions[0][:3] for v in versions)
    return versions


def laws(data):
    groups = {}
    for key in data["dev_keys"]:
        ep = data["episode_objects"][key]
        assert len(ep.gaps) == 16
        for label in ("all", str(ep.task_code)):
            groups.setdefault(label, []).extend(ep.gaps[1:])
    return {k: np.asarray(v) for k, v in groups.items()}


class RollingPlanner:
    """The confirmed gap affects the current dose's future learning, not later doses' own effects."""

    def __init__(self, ep, ctx, dev_law):
        prior = planning_prior(ctx, ep.initialization)
        support, w = np.unique(dev_law, return_counts=True)
        prior = replace(prior, gap_values=tuple(support), gap_probabilities=tuple(w / w.sum()))
        self.forecast = (
            expected_values(prior, prior.candidate_probabilities, 16, ep.action_units, ep.dose_unit)
            / 16
        )
        self.ordinary = Case(ep, forecast=self.forecast, privileged=False)
        self.tails = (
            self.ordinary.uniform_tail(self.forecast),
            self.ordinary.planners({7})[7]["top"],
        )
        par = prior.candidates
        self.tau = np.array([p.tau for p in par])
        self.laplace = np.exp(-support[None, :] / self.tau[:, None]) @ (w / w.sum())
        self.kappa = (
            np.asarray(prior.candidate_probabilities) * np.array([p.kappa for p in par]) / 16
        )
        dose = np.array(ep.action_units) * ep.dose_unit
        self.dose_power = dose[None, :] ** np.array([p.learning_gamma for p in par])[:, None]

    def values_now(self, t, gap):
        if t == 15:
            return self.forecast[t]
        # Replace only the first of the n-t-1 iid gap factors in the learning term.
        discount_sum = sum(self.laplace**i for i in range(15 - t))
        delta = (np.exp(-gap / self.tau) - self.laplace) * discount_sum * self.kappa
        return self.forecast[t] + delta @ self.dose_power

    def tables(self, gaps):
        c = self.ordinary
        policies = [np.full((16, c.B + 1), -1, dtype=int) for _ in self.tails]
        margin = np.zeros_like(policies[0], dtype=float)
        nlegal = c.legal.sum(axis=1)
        for t in range(16):
            values = self.values_now(t, gaps[t + 1] if t < 15 else 0.0)
            for depth, (tail, policy) in enumerate(zip(self.tails, policies)):
                opts = np.full((c.J, c.B + 1), -np.inf)
                for j, u in enumerate(c.units):
                    b = c.budgets[c.legal[t, j]]
                    continuation = 0.0 if t == 15 else tail[t + 1, b - u]
                    opts[j, b] = values[j] + continuation
                ok = nlegal[t] > 0
                policy[t, ok] = opts.argmax(axis=0)[ok]
                if depth == 0:
                    multi = nlegal[t] > 1
                    sorted_values = np.sort(opts[:, multi], axis=0)
                    margin[t, multi] = (sorted_values[-1] - sorted_values[-2]) * 1000
        return policies[0], policies[1], margin


def split_rows(data, keys):
    by_case = {}
    gap_laws = laws(data)
    for key in keys:
        ep = data["episode_objects"][key]
        law = gap_laws.get(str(ep.task_code), gap_laws["all"])
        planner = RollingPlanner(ep, data["priors"][f"task/{ep.task_code}"], law)
        cid = data["run_ids"][key]
        by_case[cid] = []
        for gaps in futures(ep.gaps):
            c = Case(replace(ep, gaps=gaps), forecast=planner.forecast)
            base, rev, margin = planner.tables(gaps)
            v0 = c.rollout(c.follow(base))
            gains = (schedule_values(c, base, rev, PAIRS) - v0) * 1000
            for j in (0, 57, 119):
                scalar = (c.scheduled(base, rev, set(PAIRS[j]))[0] - v0) * 1000
                assert abs(gains[j] - scalar) < 1e-9
            by_case[cid].append((c, base, rev, margin, gains))
        for full in by_case[cid][1:]:
            for col in (1, 2, 3):
                np.testing.assert_array_equal(by_case[cid][0][col][:2], full[col][:2])
    return by_case


def as_matrix(items):
    return np.stack([item[4] for item in items])


def best(v):
    return int(np.flatnonzero(v >= v.max() - 1e-12)[0])


def write_panel(name, cases):
    rows = []
    with gzip.open(OUT / (name + "_calendars.csv.gz"), "wt", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["case", "future", "first", "second", "gain"])
        for cid, items in sorted(cases.items()):
            values = as_matrix(items)
            for label, gains in zip(FUTURES, values):
                wr.writerows(
                    (cid, label, t + 1, u + 1, float(g)) for (t, u), g in zip(PAIRS, gains)
                )
            common = values.mean(axis=0)
            j = best(common)
            perfect = float(values.max(axis=1).mean())
            gap = perfect - common.max()
            assert gap >= -1e-9
            rows.append(
                dict(
                    case=cid,
                    common_first=PAIRS[j][0] + 1,
                    common_second=PAIRS[j][1] + 1,
                    future_specific=perfect,
                    common=float(common.max()),
                    opportunity=max(0.0, gap),
                )
            )
    write_rows(OUT / (name + "_opportunity.csv"), rows)
    v = np.array([r["opportunity"] for r in rows])
    out = dict(
        **summarize(v, boot_index(len(v))),
        zero=int(sum(v <= TOL)),
        at_least_001=int(sum(v >= 0.01)),
        median=float(np.median(v)),
        p95=float(np.percentile(v, 95)),
        maximum=float(v.max()),
        future_specific=float(np.mean([r["future_specific"] for r in rows])),
        common=float(np.mean([r["common"] for r in rows])),
    )
    out["passes_design_screen"] = bool(out["mean"] >= 0.01 and out["at_least_001"] >= 0.05 * len(v))
    (OUT / (name + "_screen.json")).write_text(json.dumps(out, indent=2) + "\n")
    print(name, out, flush=True)
    return out


def development():
    data = pop.load_restricted(RUN / "private/population.json")
    cases = split_rows(data, data["dev_keys"])
    assert len(cases) == 298
    screen = write_panel("development", cases)
    means = {k: as_matrix(v).mean(axis=0) for k, v in cases.items()}
    j = best(np.mean(list(means.values()), axis=0))
    rules = dict(
        global_pair_index=j,
        global_visits=[i + 1 for i in PAIRS[j]],
        nearest_development_patients=5,
        development_calendar_sha256=sha256(
            (OUT / "development_calendars.csv.gz").read_bytes()
        ).hexdigest(),
        protocol_commit="d8e6e66",
    )
    (OUT / "calendar_rules.json").write_text(json.dumps(rules, indent=2) + "\n")
    return screen


def validation():
    screen = read(OUT / "development_screen.json")
    if screen["passes_design_screen"]:
        raise RuntimeError(
            "This branch implements the prespecified low-opportunity stopping path only."
        )
    data = pop.load_restricted(RUN / "private/population.json")
    cases = split_rows(data, data["test_keys"])
    assert len(cases) == 153
    write_panel("validation", cases)
    rules = read(OUT / "calendar_rules.json")
    path = OUT / "development_calendars.csv.gz"
    assert sha256(path.read_bytes()).hexdigest() == rules["development_calendar_sha256"]
    gains = {}
    with gzip.open(path, "rt") as f:
        reader = csv.DictReader(f)
        for r in reader:
            gains.setdefault(r["case"], []).append(float(r["gain"]))
    means = {cid: np.array(vals).reshape(3, 120).mean(axis=0) / 1000 for cid, vals in gains.items()}
    zeros = {cid: 0.0 for cid in means}
    ids = {cid: cid for cid in means}
    sigs = {}
    for key in data["dev_keys"]:
        ep = data["episode_objects"][key]
        c = Case(ep, forecast=np.zeros((16, len(ep.action_units))), privileged=False)
        sigs[data["run_ids"][key]] = tm.intake_signature(c)
    assert set(sigs) == set(means) and set(sigs).isdisjoint(cases)
    global_j = rules["global_pair_index"]
    all_rows = []
    patient_means = []
    different_base = 0
    different_fixed = 0
    for cid, items in sorted(cases.items()):
        signature = tm.intake_signature(items[0][0])
        intake_j, _, _ = tm.intake_calendar(signature, list(sigs), sigs, means, zeros, ids)
        mat = as_matrix(items)
        same_future_base = []
        same_future_fixed = []
        for label, (c, base, reviewer, _, values) in zip(FUTURES, items):
            all_rows.append(
                dict(
                    case=cid,
                    future=label,
                    intake_first=PAIRS[intake_j][0] + 1,
                    intake_second=PAIRS[intake_j][1] + 1,
                    global_gain=values[global_j],
                    intake_gain=values[intake_j],
                    first_two_gain=values[0],
                )
            )
            same_future_base.append(tuple(c.follow(base)))
            same_future_fixed.append(tuple(c.scheduled(base, reviewer, set(PAIRS[global_j]))[1]))
        different_base += int(len(set(same_future_base)) > 1)
        different_fixed += int(len(set(same_future_fixed)) > 1)
        patient_means.append(mat[:, [global_j, intake_j, 0]].mean(axis=0))
    write_rows(OUT / "validation_policies.csv", all_rows)
    v = np.array(patient_means)
    idx = boot_index(len(v))
    out = {}
    for name, values in (
        ("global", v[:, 0]),
        ("intake", v[:, 1]),
        ("first_two", v[:, 2]),
        ("intake_minus_global", v[:, 1] - v[:, 0]),
    ):
        out[name] = dict(
            **summarize(values, idx),
            wins=int(sum(values > TOL)),
            ties=int(sum(abs(values) <= TOL)),
            losses=int(sum(values < -TOL)),
        )
    out.update(
        base_action_paths_vary=different_base, global_policy_action_paths_vary=different_fixed
    )
    (OUT / "validation_policy_summary.json").write_text(json.dumps(out, indent=2) + "\n")
    print(out, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["development", "validation"])
    {"development": development, "validation": validation}[parser.parse_args().stage]()
