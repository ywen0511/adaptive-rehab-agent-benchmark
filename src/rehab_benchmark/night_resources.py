"""Passive in-process RSS guard; supervisor separately enforces wall time and ledger."""

import os
import resource
import sys
import threading
import time


def load_config(name, expected_sha256):
    import json

    from .data import ROOT, json_hash

    value = json.loads((ROOT / f"configs/experiments/{name}.json").read_text())
    if json_hash(value) != expected_sha256:
        raise ValueError(
            "Night configuration changed: declare and review a new version before running"
        )
    return value


def require_supervisor(memory_limit_mib=None):
    if os.environ.get("REHAB_NIGHT_SUPERVISED") != "night_20260911_v1":
        raise ValueError("Use scripts/night_cpu.py for the cumulative night resource guard")
    limit = memory_limit_mib or int(os.environ.get("REHAB_NIGHT_RSS_LIMIT_MIB", "2048"))
    if not 128 <= limit <= 2048:
        raise ValueError("Invalid night memory budget")
    for name in (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "BLIS_NUM_THREADS",
    ):
        if os.environ.get(name) != "1":
            raise ValueError("Numerical libraries must be explicitly single-threaded")

    def monitor():
        while True:
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            mib = rss / (1024**2 if sys.platform == "darwin" else 1024)
            if mib > limit:
                print(f"RESOURCE FAILURE: peak RSS {mib:.1f} MiB exceeds {limit}", flush=True)
                os._exit(137)
            time.sleep(0.1)

    threading.Thread(target=monitor, daemon=True, name="passive-rss-guard").start()
