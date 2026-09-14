"""Vectorized simulator parity with the owner's DoseEnvironment on identical noise tapes."""

import json
import math

import numpy as np

from fullstudy import common  # noqa: F401  (adds owner src to sys.path)
from fullstudy.pilot_analysis import expected_utility
from fullstudy.sim_vec import MAX_H, Batch, VecEnv, expected_utility_batch, features_from_records
from rehab_benchmark.environment import DoseEnvironment, Episode, stream
from rehab_benchmark.model import Parameters


def episodes():
    rng = np.random.default_rng(7)
    out = []
    for i in range(40):
        h = int(rng.integers(3, 17))
        units = tuple(sorted(set(int(u) for u in rng.integers(1, 12, size=5))))
        gaps = (0.0,) + tuple(float(g) for g in rng.choice([1.0, 2.5, 7.0, 14.0, 30.0], size=h - 1))
        budget = int(rng.integers(units[0] * h, units[-1] * h + 1))
        out.append(
            Episode(
                key=f"test_{i}",
                patient_cluster=f"p{i % 7}",
                task_code=i % 3,
                parameters=Parameters(float(rng.uniform(0.2, 2)), float(rng.uniform(0, 1)), float(rng.uniform(0, 0.3)),
                                      float(rng.uniform(3, 60)), float(rng.uniform(0.02, 0.3)), float(rng.uniform(1e-4, 1e-2))),
                gaps=gaps,
                action_units=units,
                dose_unit=0.05,
                budget_units=budget,
                history_length=16,
                initialization="stationary_ou" if i % 2 else "deterministic",
            )
        )
    return out


def test_vec_env_matches_owner_environment():
    eps = episodes()
    seed = 12345
    tapes = {"process": np.zeros((len(eps), MAX_H)), "observation": np.zeros((len(eps), MAX_H)), "initial": np.zeros(len(eps))}
    for i, e in enumerate(eps):
        tapes["process"][i, : len(e.gaps)] = stream(seed, e.key, "process").standard_normal(len(e.gaps))
        tapes["observation"][i, : len(e.gaps)] = stream(seed, e.key, "observation").standard_normal(len(e.gaps))
        tapes["initial"][i] = stream(seed, e.key, "initial").standard_normal()
    batch = Batch(eps)
    vec = VecEnv(batch, tapes=tapes)
    owners = [DoseEnvironment(e, seed, "strict") for e in eps]
    rng = np.random.default_rng(3)
    units_seq = np.zeros((len(eps), MAX_H), dtype=np.int64)
    norm = (0.8, 0.5)
    for t in range(MAX_H):
        records = [env.observe() for env in owners]
        live = ~vec.done
        f_vec = vec.features(norm)
        f_rec = features_from_records(records, norm)
        assert np.allclose(f_vec[live], f_rec[live], atol=1e-9), np.abs(f_vec - f_rec)[live].max()
        mask = vec.mask()
        for i, r in enumerate(records):
            if live[i]:
                assert list(mask[i, : len(r.action_mask)]) == list(r.action_mask)
        if not live.any():
            break
        idx = np.where(mask, rng.random(mask.shape), -1).argmax(1)
        idx = np.where(live, idx, 0)
        _, _, u, outcome = vec.step(idx)
        for i, env in enumerate(owners):
            if live[i]:
                e = eps[i]
                _, _, _, info = env.step(json.dumps({"normalized_dose": e.action_units[idx[i]] * e.dose_unit}))
                assert info["valid_action"]
                assert math.isclose(info["outcome"], outcome[i], rel_tol=0, abs_tol=1e-12)
                units_seq[i, t] = u[i]
    eu = expected_utility_batch(batch, units_seq)
    for i, e in enumerate(eps):
        assert math.isclose(eu[i], expected_utility(e, list(units_seq[i, : len(e.gaps)])), abs_tol=1e-12)
