"""vector_rl: masked double-DQN and masked PPO on the vector observation (GPU training).

Training uses training-pool episodes and seeds >= 10,000 only. Selection uses validation episodes
and validation seeds (oracle regret of the executed allocation). Training reward is the
action-dependent expected reward minus the unobservable per-episode constant b/H (policy-invariant
variance reduction; privileged information is used only in the training signal, never as input).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from .common import derive_seed, file_inventory, new_run_dir, provenance, utc_now, write_json
from .sim_vec import MAX_A, MAX_H, N_FEATURES, Batch, VecEnv, expected_utility_batch

REWARD_SCALE = 100.0


def load(atlas_run):
    from .atlas_build import load_atlas

    episodes, meta = load_atlas(atlas_run)
    train = [e for e, m in zip(episodes, meta) if m["pool"] == "train" and not m["validation"]]
    val = [(e, m) for e, m in zip(episodes, meta) if m["validation"]]
    # Outcome scale from simulated uniform rollouts on training episodes with a training seed.
    env = VecEnv(Batch(train), rng=np.random.default_rng(derive_seed("gm_fullstudy_v1", "rl_norm", 10000)))
    outcomes = []
    while not env.done.all():
        live = ~env.done
        _, _, _, y = env.step(np.where(live, uniform_index(env), 0))
        outcomes.append(y[live])
    y = np.concatenate(outcomes)
    norm = (float(np.median(y)), float(np.std(y) + 1e-6))
    return train, val, norm


def make_net(kind):
    import torch.nn as nn

    trunk = nn.Sequential(nn.Linear(N_FEATURES, 256), nn.ReLU(), nn.Linear(256, 256), nn.ReLU())
    if kind == "dqn":
        return nn.Sequential(trunk, nn.Linear(256, MAX_A))

    class AC(nn.Module):
        def __init__(self):
            super().__init__()
            self.trunk = trunk
            self.pi = nn.Linear(256, MAX_A)
            self.v = nn.Linear(256, 1)

        def forward(self, x):
            h = self.trunk(x)
            return self.pi(h), self.v(h).squeeze(-1)

    return AC()


def masked_logits(logits, mask):
    import torch

    return logits.masked_fill(~mask, torch.finfo(logits.dtype).min / 2)


def greedy_actions(net, kind, obs, mask, device):
    import torch

    with torch.no_grad():
        x = torch.as_tensor(obs, dtype=torch.float32, device=device)
        m = torch.as_tensor(mask, dtype=torch.bool, device=device)
        out = net(x)
        logits = out if kind == "dqn" else out[0]
        return masked_logits(logits, m).argmax(-1).cpu().numpy()


class Validator:
    """Fixed validation episodes x seeds with pre-generated tapes; deterministic metric."""

    def __init__(self, val, seeds=(10001, 10002, 10003)):
        self.episodes = [e for e, _ in val] * len(seeds)
        self.oracle = np.array([m["oracle_expected_utility"] for _, m in val] * len(seeds))
        self.batch = Batch(self.episodes)
        n = len(self.episodes)
        rng = np.random.default_rng(derive_seed("gm_fullstudy_v1", "rl_validation_tapes", list(seeds)))
        self.tapes = {"process": rng.standard_normal((n, MAX_H)), "observation": rng.standard_normal((n, MAX_H)),
                      "initial": rng.standard_normal(n)}

    def evaluate(self, act_fn, norm):
        env = VecEnv(self.batch, tapes=self.tapes)
        units = np.zeros((self.batch.n, MAX_H), dtype=np.int64)
        obs = env.features(norm)
        for t in range(MAX_H):
            mask = env.mask()
            live = ~env.done
            if not live.any():
                break
            idx = act_fn(obs, mask)
            idx = np.where(live, idx, 0)
            _, _, u, _ = env.step(idx)
            units[live, t] = u[live]
            obs = env.features(norm)
        eu = expected_utility_batch(self.batch, units)
        regret = self.oracle - eu
        if (regret < -1e-9).any():
            raise ValueError("Validation policy above oracle")
        return float(regret.mean())


def uniform_index(env):
    s = env.s
    left = np.maximum(s.horizon - env.t, 1)
    target = env.remaining / left
    mask = env.mask()
    cost = np.where(mask, np.abs(s.units - target[:, None]) * 1e6 + s.units, np.inf)
    return cost.argmin(1)


def train(algo, atlas_run, rounds, envs, device="cuda", run_dir=None):
    import torch

    torch.manual_seed(derive_seed("gm_fullstudy_v1", "rl_torch", algo) % 2**31)
    train_eps, val, norm = load(atlas_run)
    validator = Validator(val)
    run_dir = Path(run_dir)
    ckpt_dir = run_dir / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(derive_seed("gm_fullstudy_v1", "rl_train_env", algo, 10000))
    net = make_net(algo).to(device)
    opt = torch.optim.Adam(net.parameters(), lr=1e-4 if algo == "dqn" else 3e-4)
    history, best = [], (np.inf, None)
    # uniform reference on validation (scripted, same tapes)
    env_u = VecEnv(validator.batch, tapes=validator.tapes)
    units = np.zeros((validator.batch.n, MAX_H), dtype=np.int64)
    for t in range(MAX_H):
        live = ~env_u.done
        if not live.any():
            break
        idx = np.where(live, uniform_index(env_u), 0)
        _, _, u, _ = env_u.step(idx)
        units[live, t] = u[live]
    uniform_regret = float((validator.oracle - expected_utility_batch(validator.batch, units)).mean())
    if algo == "dqn":
        cap = min(4_000_000, rounds * envs * MAX_H)
        buf = {
            "obs": torch.zeros((cap, N_FEATURES), device=device),
            "act": torch.zeros(cap, dtype=torch.long, device=device),
            "rew": torch.zeros(cap, device=device),
            "nobs": torch.zeros((cap, N_FEATURES), device=device),
            "nmask": torch.zeros((cap, MAX_A), dtype=torch.bool, device=device),
            "done": torch.zeros(cap, device=device),
        }
        size, ptr, updates = 0, 0, 0
        target = make_net("dqn").to(device)
        target.load_state_dict(net.state_dict())
    started = time.monotonic()
    for rnd in range(rounds):
        chosen = [train_eps[i] for i in rng.integers(len(train_eps), size=envs)]
        env = VecEnv(Batch(chosen), rng=rng)
        b_over_h = env.s.b / env.s.horizon
        obs = env.features(norm)
        traj = []
        eps = max(0.02, 1.0 - rnd / (0.4 * rounds)) if algo == "dqn" else 0.0
        for t in range(MAX_H):
            mask = env.mask()
            live = ~env.done
            if not live.any():
                break
            x = torch.as_tensor(obs, dtype=torch.float32, device=device)
            m = torch.as_tensor(mask, dtype=torch.bool, device=device)
            with torch.no_grad():
                if algo == "dqn":
                    idx = masked_logits(net(x), m).argmax(-1).cpu().numpy()
                    explore = rng.random(envs) < eps
                    rand = np.where(mask, rng.random((envs, MAX_A)), -1.0).argmax(1)
                    idx = np.where(explore, rand, idx)
                    logp = value = None
                else:
                    logits, value = net(x)
                    dist = torch.distributions.Categorical(logits=masked_logits(logits, m))
                    a = dist.sample()
                    logp = dist.log_prob(a).cpu().numpy()
                    value = value.cpu().numpy()
                    idx = a.cpu().numpy()
            idx = np.where(live, idx, 0)
            _, exp_rew, _, _ = env.step(idx)
            rew = np.where(live, (exp_rew - b_over_h) * REWARD_SCALE, 0.0)
            nobs = env.features(norm)
            traj.append((obs, mask, idx, rew, nobs, env.mask(), env.done.copy(), live, logp, value))
            obs = nobs
        if algo == "dqn":
            for (o, mk, a, r, no, nm, d, live, _, _) in traj:
                k = int(live.sum())
                sl = (np.arange(k) + ptr) % cap
                sel = np.flatnonzero(live)
                buf["obs"][sl] = torch.as_tensor(o[sel], dtype=torch.float32, device=device)
                buf["act"][sl] = torch.as_tensor(a[sel], device=device)
                buf["rew"][sl] = torch.as_tensor(r[sel], dtype=torch.float32, device=device)
                buf["nobs"][sl] = torch.as_tensor(no[sel], dtype=torch.float32, device=device)
                buf["nmask"][sl] = torch.as_tensor(nm[sel], device=device)
                buf["done"][sl] = torch.as_tensor(d[sel].astype(np.float32), device=device)
                ptr = (ptr + k) % cap
                size = min(cap, size + k)
            for _ in range(32):
                j = torch.randint(0, size, (8192,), device=device)
                q = net(buf["obs"][j]).gather(1, buf["act"][j][:, None]).squeeze(1)
                with torch.no_grad():
                    na = masked_logits(net(buf["nobs"][j]), buf["nmask"][j]).argmax(-1)
                    nq = target(buf["nobs"][j]).gather(1, na[:, None]).squeeze(1)
                    nq = torch.where(buf["nmask"][j].any(-1), nq, torch.zeros_like(nq))
                    y = buf["rew"][j] + (1 - buf["done"][j]) * nq
                loss = torch.nn.functional.smooth_l1_loss(q, y)
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 10.0)
                opt.step()
                updates += 1
                if updates % 1000 == 0:
                    target.load_state_dict(net.state_dict())
        else:
            T = len(traj)
            obs_a = np.stack([tr[0] for tr in traj])
            mask_a = np.stack([tr[1] for tr in traj])
            act_a = np.stack([tr[2] for tr in traj])
            rew_a = np.stack([tr[3] for tr in traj])
            live_a = np.stack([tr[7] for tr in traj])
            logp_a = np.stack([tr[8] for tr in traj])
            val_a = np.stack([tr[9] for tr in traj])
            adv = np.zeros_like(rew_a)
            gae = np.zeros(envs)
            for t in reversed(range(T)):
                if t + 1 < T:
                    next_live = live_a[t + 1].astype(float)
                    next_v = val_a[t + 1] * next_live
                else:
                    next_live = np.zeros(envs)
                    next_v = np.zeros(envs)
                delta = rew_a[t] + next_v - val_a[t]  # gamma = 1 (undiscounted mean outcome)
                gae = np.where(live_a[t], delta + 0.95 * gae * next_live, 0.0)
                adv[t] = gae
            ret = adv + val_a
            sel = live_a.reshape(-1)
            O = torch.as_tensor(obs_a.reshape(-1, N_FEATURES)[sel], dtype=torch.float32, device=device)
            M = torch.as_tensor(mask_a.reshape(-1, MAX_A)[sel], device=device)
            A = torch.as_tensor(act_a.reshape(-1)[sel], device=device)
            LP = torch.as_tensor(logp_a.reshape(-1)[sel], dtype=torch.float32, device=device)
            ADV = torch.as_tensor(adv.reshape(-1)[sel], dtype=torch.float32, device=device)
            RET = torch.as_tensor(ret.reshape(-1)[sel], dtype=torch.float32, device=device)
            ADV = (ADV - ADV.mean()) / (ADV.std() + 1e-8)
            n = len(A)
            for _ in range(4):
                perm = torch.randperm(n, device=device)
                for s0 in range(0, n, 16384):
                    j = perm[s0 : s0 + 16384]
                    logits, v = net(O[j])
                    dist = torch.distributions.Categorical(logits=masked_logits(logits, M[j]))
                    ratio = torch.exp(dist.log_prob(A[j]) - LP[j])
                    pg = -torch.min(ratio * ADV[j], torch.clamp(ratio, 0.8, 1.2) * ADV[j]).mean()
                    vl = torch.nn.functional.mse_loss(v, RET[j])
                    ent = dist.entropy().mean()
                    loss = pg + 0.5 * vl - 0.01 * ent
                    opt.zero_grad()
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                    opt.step()
        if rnd % 50 == 0 or rnd == rounds - 1:
            net.eval()
            regret = validator.evaluate(lambda o, m: greedy_actions(net, algo, o, m, device), norm)
            net.train()
            history.append({"round": rnd, "validation_regret": regret, "elapsed_s": time.monotonic() - started,
                            "epsilon": eps})
            print(f"{algo} round {rnd} val_regret {regret:.6f} uniform {uniform_regret:.6f} t={time.monotonic()-started:.0f}s", flush=True)
            if regret < best[0]:
                path = ckpt_dir / f"{algo}_round{rnd:05d}.pt"
                torch.save({"state_dict": net.state_dict(), "algo": algo, "norm": norm, "round": rnd,
                            "validation_regret": regret, "n_features": N_FEATURES}, path)
                best = (regret, path.name)
            write_json(run_dir / f"{algo}_history.json", {"history": history, "best": best, "uniform_validation_regret": uniform_regret})
    return {"algo": algo, "best_validation_regret": best[0], "best_checkpoint": best[1],
            "uniform_validation_regret": uniform_regret, "rounds": rounds, "envs_per_round": envs, "norm": norm}


class RLPolicy:
    """Evaluation-time wrapper: owner view -> decoded Record -> features -> masked argmax."""

    def __init__(self, checkpoint):
        import torch

        blob = torch.load(checkpoint, map_location="cpu", weights_only=False)
        self.algo, self.norm = blob["algo"], tuple(blob["norm"])
        self.net = make_net(self.algo)
        self.net.load_state_dict(blob["state_dict"])
        self.net.eval()
        self.identity = {"checkpoint": str(checkpoint), "algo": self.algo, "round": blob["round"],
                         "validation_regret": blob["validation_regret"]}

    def act_records(self, records):
        from .sim_vec import features_from_records

        obs = features_from_records(records, self.norm)
        mask = np.zeros((len(records), MAX_A), dtype=bool)
        for i, r in enumerate(records):
            mask[i, : len(r.action_mask)] = r.action_mask
        idx = greedy_actions(self.net, self.algo, obs, mask, "cpu")
        return [{"normalized_dose": r.action_units[i] * r.dose_unit} for r, i in zip(records, idx)]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--atlas-run", type=Path, required=True)
    parser.add_argument("--algo", choices=["dqn", "ppo"], required=True)
    parser.add_argument("--rounds", type=int, default=3000)
    parser.add_argument("--envs", type=int, default=4096)
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args(argv)
    run_dir = args.run_dir or new_run_dir(f"rl_{args.algo}")
    run_dir.mkdir(parents=True, exist_ok=True)
    write_json(run_dir / "provenance.json", provenance())
    result = train(args.algo, args.atlas_run, args.rounds, args.envs, device=args.device, run_dir=run_dir)
    result["completed_utc"] = utc_now()
    write_json(run_dir / f"{args.algo}_result.json", result)
    write_json(run_dir / "manifest.json", {"artifact_type": "gm_vector_rl_v1", "status": "complete", "files": file_inventory(run_dir)})
    print("RL_DONE", json.dumps(result))
    return 0


if __name__ == "__main__":
    import os
    import sys

    code = main()
    sys.stdout.flush()
    os._exit(code)
