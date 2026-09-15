"""Sanity check that zero feedback gain is not an implementation artifact."""
import gzip, json, sys
from pathlib import Path
import numpy as np
bundle = Path(sys.argv[1])
rows = [json.loads(l) for l in gzip.open(bundle / "trajectories.restricted.jsonl.gz", "rt")]
by = {(r["key"], r["seed_index"], r["policy"]): r for r in rows}
moved = total = 0
ent_first, ent_last = [], []
for (k, s, p), r in by.items():
    if p != "posterior_unknown_schedule":
        continue
    fixed = by[(k, s, "prior_unknown_schedule")]
    for a, b in zip(r["steps"][1:], fixed["steps"][1:]):
        total += 1
        moved += a["planning_probabilities_sha256"] != b["planning_probabilities_sha256"]
    ent_first.append(r["steps"][0]["posterior_entropy"]); ent_last.append(r["steps"][-1]["posterior_entropy"])
print(json.dumps({"steps_after_first": total, "steps_where_posterior_weights_differ_from_fixed": moved,
                  "mean_posterior_entropy_step0": float(np.mean(ent_first)), "mean_posterior_entropy_last_step": float(np.mean(ent_last)),
                  "max_entropy_K32": float(np.log(32))}))
# Constructed check: can posterior weighting change the first remaining action at all?
from rehab_benchmark.model import Parameters
from rehab_benchmark.planning import PlanningPrior, FinitePriorPlanner
from rehab_benchmark.environment import DoseEnvironment, Episode
from rehab_benchmark.representations import render_vector
cands = (Parameters(1.0, 0.02, 0.30, 60.0, 0.05, 0.001), Parameters(1.0, 0.60, 0.0, 1.0, 0.05, 0.001))
prior = PlanningPrior(cands, (1.0,), (1.0,), "deterministic", (0.5, 0.5))
for truth in cands:
    e = Episode("s", "p", 0, truth, (0.0,) + (1.0,) * 11, (1, 4, 8), 0.05, 48, history_length=12)
    env = DoseEnvironment(e, 7, "strict")
    acts = {}
    for t in range(12):
        rec = env.observe()
        a_fix = FinitePriorPlanner("prior_unknown_schedule", prior).act(render_vector(rec), "vector")
        a_post = FinitePriorPlanner("posterior_unknown_schedule", prior).act(render_vector(rec), "vector")
        acts[t] = (a_fix["normalized_dose"], a_post["normalized_dose"])
        env.step({"normalized_dose": 0.2 if t < 4 else a_post["normalized_dose"]})
    print("truth D=%.2f" % truth.D, "steps with fixed != posterior:", sum(a != b for a, b in acts.values()))
