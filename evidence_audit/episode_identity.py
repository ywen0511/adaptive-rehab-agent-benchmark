"""E1/E2: establish real episode identity by instantiating the environments, not by text matching.

The reviewed audit grouped episodes by their initial observation string and called the groups
"distinct worlds". A repeated partial text observation does not establish an identical full world,
so that inference was too strong. This probe constructs the actual BALROG environments on CPU and
records, for each reset, a privileged full-state hash (grid encoding, agent pose, mission, and the
environment's own seed where exposed) alongside the language observation the agent would receive.

Privileged hashes are evaluator diagnostics: they are never placed in an agent's input.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def _full_state_hash(env) -> dict:
    """Privileged identity of a reset environment, as far as the simulator exposes it."""
    u = env.unwrapped
    parts = {}
    grid = getattr(u, "grid", None)
    if grid is not None and hasattr(grid, "encode"):
        try:
            parts["grid"] = hashlib.sha256(grid.encode().tobytes()).hexdigest()[:16]
        except Exception as exc:
            parts["grid_error"] = type(exc).__name__
    for attr in ("agent_pos", "agent_dir", "mission", "step_count", "max_steps"):
        v = getattr(u, attr, None)
        if v is not None:
            parts[attr] = str(v)
    world = getattr(u, "_world", None) or getattr(u, "world", None)
    if world is not None:
        try:
            parts["world_repr"] = hashlib.sha256(repr(world).encode()).hexdigest()[:16]
        except Exception:
            pass
    blob = json.dumps(parts, sort_keys=True)
    parts["full_state_sha"] = hashlib.sha256(blob.encode()).hexdigest()[:16]
    return parts


def probe(env_name: str, task: str, n: int, seed, out: Path, config_seed_mode: str):
    import harness_attr.balrog_patch  # noqa: F401  installs the nle stub and the fallback patch
    from omegaconf import OmegaConf
    from balrog.environments import make_env

    cfg_path = Path("/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/balrog_src/balrog/config/config.yaml")
    config = OmegaConf.load(cfg_path)
    rows = []
    for i in range(n):
        if config_seed_mode == "fixed":
            config.envs.env_kwargs.seed = int(seed)
        elif config_seed_mode == "per_episode":
            config.envs.env_kwargs.seed = int(seed) + i
        else:
            config.envs.env_kwargs.seed = None
        env = make_env(env_name, task, config)
        try:
            # Reproduce the evaluator's own reset path exactly: balrog/evaluator.py seeds the
            # global RNGs and then calls env.reset(seed=seed). Omitting the seed argument (as an
            # earlier version of this probe did) exercises a path the benchmark never takes.
            import random as _random
            import numpy as _np
            _seed = config.envs.env_kwargs.seed
            if _seed is not None:
                _seed = int(_seed)
                _random.seed(_seed)
                _np.random.seed(_seed)
                obs = env.reset(seed=_seed)
            else:
                obs = env.reset()
            if isinstance(obs, tuple):
                obs = obs[0]
            text = ""
            if isinstance(obs, dict):
                text = str(obs.get("text") or obs.get("long_term_context") or "")
            else:
                text = str(obs)
            ident = _full_state_hash(env)
            rows.append({
                "episode_index": i, "env": env_name, "task": task,
                "config_seed_mode": config_seed_mode,
                "config_seed": str(config.envs.env_kwargs.seed),
                "observation_sha": hashlib.sha256(text.encode()).hexdigest()[:16],
                "observation_prefix": text[:70].replace("\n", " | "),
                **ident,
            })
        finally:
            try:
                env.close()
            except Exception:
                pass
    out.parent.mkdir(parents=True, exist_ok=True)
    distinct_obs = len({r["observation_sha"] for r in rows})
    distinct_full = len({r.get("full_state_sha") for r in rows})
    summary = {
        "env": env_name, "task": task, "resets": n, "config_seed_mode": config_seed_mode,
        "distinct_observation_hashes": distinct_obs,
        "distinct_full_state_hashes": distinct_full,
        "observation_implies_full_state": distinct_obs == distinct_full,
        "grid_hash_available": any("grid" in r for r in rows),
    }
    out.write_text(json.dumps({"summary": summary, "resets": rows}, indent=1, sort_keys=True))
    print(json.dumps(summary, indent=1, sort_keys=True))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--seed", default="7")
    ap.add_argument("--mode", choices=["fixed", "per_episode", "none"], default="fixed")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    probe(a.env, a.task, a.n, a.seed, a.out, a.mode)


if __name__ == "__main__":
    main()
