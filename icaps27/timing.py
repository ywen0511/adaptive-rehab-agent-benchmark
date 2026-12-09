"""Timing rules: state trigger (weighted ridge), fixed calendar, intake calendar, random calendars.

Supplement section "Selecting and Freezing Review Times" is the specification. Gains are in 1e-3 reps/s
(episode-normalized values times 1000). Every rule decides before observing the reviewer.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np

SCALE = 1000.0  # episode-normalized reps/s -> 1e-3 reps/s
PENALTIES = (0.01, 0.1, 1.0, 10.0)
PERCENTILES = (50, 70, 85, 95)
FOLDS = 5
FEATURES = ("visit", "visits_left", "calls_left", "budget_per_visit", "last_gap", "first_visit",
            "feasible_count", "margin", "budget_x_margin")
VARIANTS = {
    "full": FEATURES,
    "visit_only": ("visit", "calls_left"),
    "omit_margin": tuple(f for f in FEATURES if f not in ("margin", "budget_x_margin")),
    "mask_last_gap": FEATURES,
    "optional_calls": FEATURES,
}


def features(case, tab, t, b, k, gap_mean=None):
    n = case.n
    first = t == 0
    gap = 0.0 if first else float(case.e.gaps[t])
    if gap_mean is not None and not first:
        gap = gap_mean
    nl = int(tab["nlegal"][t, b])
    margin = float(tab["top"][t, b] - tab["second"][t, b]) * SCALE if nl > 1 else 0.0
    bpv = b / (n - t)
    return {"visit": t, "visits_left": n - t, "calls_left": k, "budget_per_visit": bpv, "last_gap": gap,
            "first_visit": float(first), "feasible_count": nl, "margin": margin, "budget_x_margin": bpv * margin}


class Ridge:
    def __init__(self, names, penalty):
        self.names, self.penalty = tuple(names), penalty

    def fit(self, X, y, w):
        w = np.asarray(w, float) / np.sum(w)
        self.mu = w @ X
        Xc = X - self.mu
        self.sd = np.sqrt(w @ Xc ** 2)
        const = self.sd < 1e-12
        self.sd[const] = 1.0
        Z = Xc / self.sd
        Z[:, const] = 0.0
        ym = w @ y
        A = (Z * w[:, None]).T @ Z + self.penalty * np.eye(Z.shape[1])
        self.coef = np.linalg.solve(A, (Z * w[:, None]).T @ (y - ym))
        self.coef[const] = 0.0
        self.intercept = ym
        return self

    def score(self, X):
        return self.intercept + ((X - self.mu) / self.sd) @ self.coef

    def export(self):
        return {"features": list(self.names), "penalty": self.penalty, "intercept": float(self.intercept),
                "coef_standardized": [float(c) for c in self.coef], "feature_mean": [float(m) for m in self.mu],
                "feature_scale": [float(s) for s in self.sd]}


def vec(feat, names):
    return np.array([feat[n] for n in names], float)


def training_states(case, tab, F, K, names, gap_mean=None, reviewer=None):
    """Eligible (t, b, k) states with spend-now labels and equal-patient weights."""
    rows, labels, visit_of = [], [], []
    reach = case.reachable()
    base = tab["policy"]
    for t in range(case.n):
        for b in reach[t]:
            if base[t, b] < 0 or tab["nlegal"][t, b] <= 1:
                continue
            for k in range(1, min(K, case.n - t) + 1):
                if case.n - t == k:
                    continue  # compulsory call: explicit deployment rule
                rows.append(vec(features(case, tab, t, b, k, gap_mean), names))
                if reviewer is None:
                    margin = case.spend_margin(F, base, t, b, k)
                else:
                    proposal, advice = base[t, b], reviewer[t, b]
                    spend = case.truth[t, advice] + F[t + 1, k - 1, b - case.units[advice]]
                    save = case.truth[t, proposal] + F[t + 1, k, b - case.units[proposal]]
                    margin = spend - save
                labels.append(margin * SCALE)
                visit_of.append(t)
    if not rows:
        return np.zeros((0, len(names))), np.zeros(0), np.zeros(0)
    visit_of = np.array(visit_of)
    visits = np.unique(visit_of)
    w = np.array([1.0 / len(visits) / np.sum(visit_of == v) for v in visit_of])
    return np.array(rows), np.array(labels), w


def run_state_rule(case, tab, reviewer, K, model, threshold, names, gap_mean=None, optional=False):
    """Closed-loop classical rollout with the trigger. Returns (gain_1e3, calls, forced_calls, call_visits)."""
    b, k, total = case.B, K, 0.0
    calls, forced = [], 0
    for t in range(case.n):
        j0 = int(tab["policy"][t, b])
        call = False
        if k > 0:
            if case.n - t == k and not optional:
                call, forced = True, forced + 1
            elif tab["nlegal"][t, b] <= 1:
                call = False
            else:
                call = float(model.score(vec(features(case, tab, t, b, k, gap_mean), names)[None, :])[0]) > threshold
        j = int(reviewer[t, b]) if call else j0
        if call:
            calls.append(t)
            k -= 1
        total += case.truth[t, j]
        b -= case.units[j]
    return total, calls, forced


def fold_map(patients, hasher):
    order = sorted(patients, key=lambda p: (hasher("fold", p), p))
    return {p: i % FOLDS for i, p in enumerate(order)}


def calendar_returns(case, tab, reviewer, K):
    cals = list(combinations(range(case.n), K))
    return cals, np.array([case.scheduled(tab["policy"], reviewer, set(c))[0] for c in cals])


def best_calendar(returns_by_case, keys, base_by_case):
    """Highest mean development gain; lexicographic order breaks ties (first index)."""
    gains = np.mean([returns_by_case[k] - base_by_case[k] for k in keys], axis=0)
    return int(np.flatnonzero(gains >= gains.max() - 1e-15)[0])


def intake_signature(case):
    return case.e.task_code, case.B, tuple(bool(x) for x in case.legal[0, :, case.B])


def intake_distance(a, b, budget_scale):
    task = float(a[0] != b[0])
    budget = abs(a[1] - b[1]) / budget_scale if budget_scale > 0 else 0.0
    m = max(len(a[2]), len(b[2]))
    ma, mb = list(a[2]) + [False] * (m - len(a[2])), list(b[2]) + [False] * (m - len(b[2]))
    return task + budget + sum(x != y for x, y in zip(ma, mb)) / m


def intake_calendar(target_sig, fit_keys, sigs, returns_by_case, base_by_case, id_order, neighbors=5):
    budgets = np.array([sigs[k][1] for k in fit_keys], float)
    scale = float(budgets.std())
    ranked = sorted(fit_keys, key=lambda k: (intake_distance(target_sig, sigs[k], scale), id_order[k]))
    chosen = ranked[:neighbors]
    return best_calendar(returns_by_case, chosen, base_by_case), chosen, scale


def select_state_rule(cases, tabs, reviewers, Fs, K, keys, folds, names, base_ret, gap_mean=None, optional=False, *, reviewer_targets=False):
    """Grouped five-fold selection of (penalty, percentile); returns frozen model, threshold and CV table."""
    data = {k: training_states(cases[k], tabs[k], Fs[k], K, names, gap_mean,
                               reviewers[k] if reviewer_targets else None) for k in keys}
    cv = []
    for penalty in PENALTIES:
        for pct in PERCENTILES:
            gains = []
            for f in range(FOLDS):
                fit = [k for k in keys if folds[k] != f and len(data[k][1])]
                val = [k for k in keys if folds[k] == f]
                X = np.vstack([data[k][0] for k in fit])
                y = np.concatenate([data[k][1] for k in fit])
                w = np.concatenate([data[k][2] for k in fit])
                m = Ridge(names, penalty).fit(X, y, w)
                thr = float(np.percentile(m.score(X), pct))
                for k in val:
                    total, _, _ = run_state_rule(cases[k], tabs[k], reviewers[k], K, m, thr, names, gap_mean, optional)
                    gains.append((total - base_ret[k]) * SCALE)
            cv.append({"penalty": penalty, "percentile": pct, "cv_mean_gain": float(np.mean(gains)), "cv_patients": len(gains)})
    best = max(cv, key=lambda r: (round(r["cv_mean_gain"], 12), r["penalty"], r["percentile"]))
    fit = [k for k in keys if len(data[k][1])]
    X = np.vstack([data[k][0] for k in fit])
    y = np.concatenate([data[k][1] for k in fit])
    w = np.concatenate([data[k][2] for k in fit])
    model = Ridge(names, best["penalty"]).fit(X, y, w)
    thr = float(np.percentile(model.score(X), best["percentile"]))
    return model, thr, best, cv, {"states": int(len(y)), "patients": len(fit)}
