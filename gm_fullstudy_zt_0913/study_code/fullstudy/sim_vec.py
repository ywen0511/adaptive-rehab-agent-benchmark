"""Vectorized M1 dose environment for RL training/selection + the shared RL feature map.

Dynamics replicate `rehab_benchmark.model.generate_step` / `DoseEnvironment` exactly (tested
against the owner's environment on identical noise tapes). Evaluation of trained policies always
uses the owner's `DoseEnvironment`; this simulator is only for training/selection rollouts.
"""

from __future__ import annotations

import math

import numpy as np

MAX_H = 16
MAX_A = 5
N_FEATURES = 3 + 2 + 1 + 3 + MAX_A + MAX_A + 4 * MAX_H + 4


class Batch:
    """Static per-episode arrays for a batch of Episode objects."""

    def __init__(self, episodes):
        n = len(episodes)
        self.n = n
        self.b = np.array([e.parameters.b for e in episodes])
        self.D = np.array([e.parameters.D for e in episodes])
        self.kappa = np.array([e.parameters.kappa for e in episodes])
        self.tau = np.array([e.parameters.tau for e in episodes])
        self.sigma = np.array([e.parameters.sigma for e in episodes])
        self.q = np.array([e.parameters.q for e in episodes])
        self.go = np.array([e.parameters.observation_gamma for e in episodes])
        self.gl = np.array([e.parameters.learning_gamma for e in episodes])
        self.horizon = np.array([len(e.gaps) for e in episodes])
        self.gaps = np.zeros((n, MAX_H))
        self.units = np.full((n, MAX_A), -1, dtype=np.int64)
        for i, e in enumerate(episodes):
            if len(e.gaps) > MAX_H or len(e.action_units) > MAX_A:
                raise ValueError("Episode exceeds vectorized limits")
            self.gaps[i, : len(e.gaps)] = e.gaps
            self.units[i, : len(e.action_units)] = e.action_units
        self.unit_valid = self.units >= 0
        self.min_unit = np.array([e.action_units[0] for e in episodes])
        self.max_unit = np.array([e.action_units[-1] for e in episodes])
        self.dose_unit = np.array([e.dose_unit for e in episodes])
        self.budget = np.array([e.budget_units for e in episodes])
        self.stationary = np.array([e.initialization == "stationary_ou" for e in episodes])


def dose_power(dose, gamma):
    return np.where(dose > 0, np.power(np.maximum(dose, 0), gamma), 0.0)


class VecEnv:
    def __init__(self, batch: Batch, rng: np.random.Generator | None = None, tapes=None):
        self.s = batch
        self.rng = rng
        self.tapes = tapes  # optional dict of arrays: process (n,H), observation (n,H), initial (n,)
        self.reset()

    def reset(self):
        s = self.s
        initial = self.tapes["initial"] if self.tapes else self.rng.standard_normal(s.n)
        self.post = np.where(s.stationary, np.sqrt(s.q * s.tau / 2) * initial, 0.0)
        self.mean_post = np.zeros(s.n)  # noise-free expected state for variance-reduced rewards
        self.t = np.zeros(s.n, dtype=np.int64)
        self.remaining = s.budget.astype(np.int64).copy()
        self.hist = np.zeros((s.n, MAX_H, 4))  # visit, gap, dose, outcome (chronological, left-aligned)
        self.done = np.zeros(s.n, dtype=bool)
        return self.features()

    def mask(self):
        s = self.s
        left = np.maximum(s.horizon - self.t - 1, 0)
        reserve = left * s.min_unit
        m = s.unit_valid & (s.units + reserve[:, None] <= self.remaining[:, None])
        return m & ~self.done[:, None]

    def step(self, action_index):
        s = self.s
        idx = np.asarray(action_index)
        rows = np.arange(s.n)
        m = self.mask()
        live = ~self.done
        if not m[rows[live], idx[live]].all():
            raise ValueError("Infeasible action submitted to vectorized env")
        units = np.where(live, s.units[rows, np.clip(idx, 0, MAX_A - 1)], 0)
        dose = units * s.dose_unit
        t = np.minimum(self.t, MAX_H - 1)
        gap = s.gaps[rows, t]
        phi = np.exp(-gap / s.tau)
        var = s.q * s.tau / 2 * -np.expm1(-2 * gap / s.tau)
        if self.tapes:
            pn = self.tapes["process"][rows, t]
            on = self.tapes["observation"][rows, t]
        else:
            pn = self.rng.standard_normal(s.n)
            on = self.rng.standard_normal(s.n)
        prior = phi * self.post + np.sqrt(var) * pn
        outcome = s.b + prior + s.D * dose_power(dose, s.go) + s.sigma * on
        mean_prior = phi * self.mean_post
        expected_outcome = s.b + mean_prior + s.D * dose_power(dose, s.go)
        impulse = s.kappa * dose_power(dose, s.gl)
        self.post = np.where(live, prior + impulse, self.post)
        self.mean_post = np.where(live, mean_prior + impulse, self.mean_post)
        self.hist[rows[live], t[live]] = np.column_stack([t, gap, dose, outcome])[live]
        self.remaining = np.where(live, self.remaining - units, self.remaining)
        self.t = np.where(live, self.t + 1, self.t)
        reward = np.where(live, outcome / s.horizon, 0.0)
        expected_reward = np.where(live, expected_outcome / s.horizon, 0.0)
        self.done = self.t >= s.horizon
        return reward, expected_reward, units, outcome

    def features(self, norm=(0.9, 0.6)):
        return features_from_arrays(
            self.s, self.t, self.remaining, self.hist, self.mask(), self.done, *norm
        )


def features_from_arrays(s, t, remaining, hist, mask, done, outcome_center=0.9, outcome_scale=0.6):
    """Fixed-length features from observable quantities only (no parameters, no future gaps)."""
    n = s.n
    H = s.horizon.astype(float)
    tt = t.astype(float)
    gap_now = np.where(t < s.horizon, s.gaps[np.arange(n), np.minimum(t, MAX_H - 1)], 0.0)
    cum = np.cumsum(s.gaps, axis=1)
    elapsed = cum[np.arange(n), np.minimum(t, s.horizon - 1)]
    left = np.maximum(H - tt, 1.0)
    f = [
        tt / MAX_H,
        (H - tt) / MAX_H,
        H / MAX_H,
        np.log1p(gap_now) / math.log(31.0),
        np.log1p(elapsed) / math.log(366.0),
        s.dose_unit * 10.0,
        remaining / np.maximum(s.budget, 1),
        remaining / np.maximum(left * s.max_unit, 1),
        s.budget / np.maximum(H * s.max_unit, 1),
    ]
    feats = np.column_stack(f)
    unit_doses = np.where(s.unit_valid, s.units * s.dose_unit[:, None], 0.0)
    present = np.arange(MAX_H)[None, :] < t[:, None]
    # history right-aligned: most recent completed visit occupies the last slot
    shift = MAX_H - t
    order = (np.arange(MAX_H)[None, :] - shift[:, None]) % MAX_H
    aligned = hist[np.arange(n)[:, None], order]
    aligned_present = np.take_along_axis(present, order, axis=1) & (np.arange(MAX_H)[None, :] >= shift[:, None])
    h_dose = np.where(aligned_present, aligned[:, :, 2], 0.0)
    h_out = np.where(aligned_present, (aligned[:, :, 3] - outcome_center) / outcome_scale, 0.0)
    h_gap = np.where(aligned_present, np.log1p(aligned[:, :, 1]) / math.log(31.0), 0.0)
    count = present.sum(1)
    outs = np.where(present, (hist[:, :, 3] - outcome_center) / outcome_scale, 0.0)
    mean_out = np.where(count > 0, outs.sum(1) / np.maximum(count, 1), 0.0)
    last_out = np.where(count > 0, h_out[:, -1], 0.0)
    doses = np.where(present, hist[:, :, 2], 0.0)
    mean_dose = np.where(count > 0, doses.sum(1) / np.maximum(count, 1), 0.0)
    summary = np.column_stack([mean_out, last_out, count / MAX_H, mean_dose])
    out = np.concatenate(
        [feats, unit_doses, mask.astype(float), h_dose, h_out, h_gap, aligned_present.astype(float), summary],
        axis=1,
    )
    assert out.shape[1] == N_FEATURES
    return out


def features_from_records(records, norm=(0.9, 0.6)):
    """Same map, built from owner Record views decoded by the evaluation runner."""
    n = len(records)

    class S:
        pass

    s = S()
    s.n = n
    s.horizon = np.array([r.horizon for r in records])
    s.gaps = np.zeros((n, MAX_H))
    s.units = np.full((n, MAX_A), -1, dtype=np.int64)
    t = np.array([r.visit for r in records])
    hist = np.zeros((n, MAX_H, 4))
    mask = np.zeros((n, MAX_A), dtype=bool)
    for i, r in enumerate(records):
        rows = [row for row, present in zip(r.history, r.padding_mask) if present]
        if len(rows) != r.visit or r.horizon > MAX_H:
            raise ValueError("RL features require complete cold-start history and horizon <= 16")
        for j, row in enumerate(rows):
            hist[i, j] = row
            s.gaps[i, j] = row[1]
        if r.visit < r.horizon:
            s.gaps[i, r.visit] = r.gap_days
        s.units[i, : len(r.action_units)] = r.action_units
        mask[i, : len(r.action_mask)] = r.action_mask
    s.unit_valid = s.units >= 0
    s.max_unit = np.array([max(r.action_units) for r in records])
    s.dose_unit = np.array([r.dose_unit for r in records])
    s.budget = np.array([r.initial_budget_units for r in records])
    remaining = np.array([r.remaining_budget_units for r in records])
    done = t >= s.horizon
    # elapsed uses cumulative gaps through the current visit, identical to the vector env
    return features_from_arrays(s, t, remaining, hist, mask, done, *norm)


def expected_utility_batch(batch: Batch, units_seq):
    """Action-dependent expected mean outcome for full unit sequences (n, H)."""
    s = batch
    doses = units_seq * s.dose_unit[:, None]
    times = np.cumsum(s.gaps, axis=1)
    H = s.horizon
    valid = np.arange(MAX_H)[None, :] < H[:, None]
    fo = dose_power(doses, s.go[:, None]) * valid
    fl = dose_power(doses, s.gl[:, None]) * valid
    diff = times[:, None, :] - times[:, :, None]  # [s, t] = T_t - T_s
    later = (np.arange(MAX_H)[None, :] > np.arange(MAX_H)[:, None])[None] & valid[:, None, :] & valid[:, :, None]
    retention = np.where(later, np.exp(-np.maximum(diff, 0) / s.tau[:, None, None]), 0.0)
    persistent = ((s.kappa[:, None] * fl)[:, :, None] * retention).sum((1, 2))
    direct = (s.D[:, None] * fo).sum(1)
    return s.b + (direct + persistent) / H
