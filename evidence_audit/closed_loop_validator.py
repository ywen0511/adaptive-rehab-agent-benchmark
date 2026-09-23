"""Strict closed-loop validation: reconstruct the environment, re-derive every action, recompute
every reported metric, and fail closed.

This supersedes `gate_t_closed_loop.py`, which reported PASS on an empty directory, accepted a
missing source label, and never reconciled the requested dose with the executed one
(`DEFECTS_CONFIRMED.md`). Those are the defects this module is written not to have.

What "independent" means here. The oracle dynamic program is re-implemented from the episode
parameters rather than imported, so the value table is not the same object being checked; it is
verified against exhaustive brute force on small horizons. Executed actions are re-derived from the
raw journal reply through the versioned interface, not read from the step record. Metrics are
recomputed from those re-derived actions. Where a number can only come from the code under audit, it
is reported as such rather than counted as agreement.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import itertools
import json
import math
import os
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

REPO = Path(os.environ.get("ARB_REPO", str(Path(__file__).resolve().parents[1])))
for _p in (str(REPO), str(REPO / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


class ValidationFailed(RuntimeError):
    """Raised at the command-line boundary so asset generation cannot proceed."""


# ----------------------------------------------------------------- independent oracle

def oracle_tables(e):
    """Re-implement the remaining-horizon DP from the episode's own parameters.

    Deliberately not `followup24.audit_evidence.Oracle`: calling the audited scorer twice proves
    only that it is deterministic. Returns (a, V) with a[t, j] the step contribution of action
    index j at t, and V[t, b] the optimal remaining value with budget b.
    """
    from rehab_benchmark.model import dose_power
    from rehab_benchmark.policies import learning_weights

    n, B = len(e.gaps), e.budget_units
    w = learning_weights(e)
    p = e.parameters
    doses = [u * e.dose_unit for u in e.action_units]
    a = np.array([[p.D * dose_power(d, p.observation_gamma)
                   + w[t] * dose_power(d, p.learning_gamma) for d in doses] for t in range(n)])
    V = np.full((n + 1, B + 1), -np.inf)
    V[n, :] = 0.0
    for t in range(n - 1, -1, -1):
        for j, u in enumerate(e.action_units):
            if u > B:
                break
            V[t, u:] = np.maximum(V[t, u:], a[t, j] + V[t + 1, : B + 1 - u])
    return a, V


def brute_force_value(a, action_units, budget, horizon):
    """Exhaustive best total over all feasible action sequences. Only for tiny cases."""
    best = -math.inf
    for combo in itertools.product(range(len(action_units)), repeat=horizon):
        used = sum(action_units[j] for j in combo)
        if used > budget:
            continue
        best = max(best, sum(a[t, j] for t, j in enumerate(combo)))
    return best


# ----------------------------------------------------------------- inputs

def read_steps(p: Path):
    rows = []
    with open(p) as fh:
        for i, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception as exc:
                raise ValidationFailed(f"{p.name}:{i} is not valid JSON: {exc}")
    return rows


def read_journal(p: Path):
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        cols = [d[1] for d in con.execute("PRAGMA table_info(calls)")]
        rows = {}
        for r in con.execute("select * from calls"):
            d = dict(zip(cols, r))
            rows[d["id"]] = d
        return rows
    finally:
        con.close()


# ----------------------------------------------------------------- validation

def validate_model(run_dir: Path, atlas_run: Path, model_id: str, plan, episodes, by_key,
                   tolerance=1e-9):
    from followup24 import interface as ix
    from harness_attr.study import committed, safe
    from rehab_benchmark.environment import DoseEnvironment
    from rehab_benchmark.representations import canonical_hash

    rep = {"model_id": model_id, "checks": {}, "coverage": {}, "failures": []}

    steps_p = run_dir / "stage_d" / f"steps_{safe(model_id)}.jsonl"
    journal_p = run_dir / "stage_d" / f"journal_{safe(model_id)}.sqlite"
    for p in (steps_p, journal_p):
        if not p.exists() or p.stat().st_size == 0:
            raise ValidationFailed(f"required input absent or empty: {p}")

    steps = read_steps(steps_p)
    journal = read_journal(journal_p)
    replies = {i: r["reply"] for i, r in journal.items() if r["state"] == "response_saved"}
    uncertain = sorted(i for i, r in journal.items() if r["state"] != "response_saved")

    # ---- 1. identity set derived from the manifest, never from filenames
    expected_ids, horizons = set(), {}
    for it in plan["episodes"]:
        e = episodes[it["key"]]
        T = len(e.gaps)                     # horizon from the episode, not a literal
        horizons[it["index"]] = T
        for agent in ix.AGENTS:
            for view in ix.VIEWS:
                for t in range(T):
                    expected_ids.add(f"d/{it['index']:02d}/{agent}/{view}/{t:02d}")
    seen = Counter(r["id"] for r in steps)
    dups = sorted(i for i, n in seen.items() if n > 1)
    missing = sorted(expected_ids - set(seen))
    extra = sorted(set(seen) - expected_ids)
    rep["checks"]["identity_completeness"] = {
        "pass": not dups and not missing and not extra,
        "expected": len(expected_ids), "observed": len(seen),
        "duplicates": dups[:5], "missing": missing[:5], "unexpected": extra[:5],
        "duplicate_count": len(dups), "missing_count": len(missing),
        "unexpected_count": len(extra),
        "uncertain_dispatches": uncertain[:5], "uncertain_count": len(uncertain)}

    required = ("id", "episode_index", "agent", "view", "step", "record_sha256", "raw",
                "taxonomy", "executed_source", "executed_units", "outcome",
                "budget_before", "budget_after", "input_tokens", "output_tokens")
    bad_fields = [r["id"] for r in steps if any(f not in r for f in required)]
    none_source = [r["id"] for r in steps if r.get("executed_source") in (None, "")]
    rep["checks"]["required_fields"] = {
        "pass": not bad_fields and not none_source,
        "missing_field_rows": bad_fields[:5], "missing_field_count": len(bad_fields),
        "missing_source_label_rows": none_source[:5],
        "missing_source_label_count": len(none_source)}

    # ---- 2+3. replay each trajectory from the journal reply and recompute everything
    by_traj = defaultdict(list)
    for r in steps:
        by_traj[(r["episode_index"], r["agent"], r["view"])].append(r)
    for v in by_traj.values():
        v.sort(key=lambda r: r["step"])

    items = {it["index"]: it for it in plan["episodes"]}
    per_episode, mismatches = [], []
    n_state, n_action, n_source, n_dose = 0, 0, 0, 0
    parse_hist = Counter()

    for (idx, agent, view), rows in sorted(by_traj.items()):
        it = items.get(idx)
        if it is None:
            mismatches.append({"trajectory": f"{idx}/{agent}/{view}",
                               "error": "episode index not in the manifest"})
            continue
        e = episodes[it["key"]]
        T = horizons[idx]
        if len(rows) != T or [r["step"] for r in rows] != list(range(T)):
            mismatches.append({"trajectory": f"{idx}/{agent}/{view}",
                               "error": f"expected {T} contiguous steps, got {len(rows)}"})
            continue

        env = DoseEnvironment(e, it["env_seed"], "strict")
        units_seq, outcomes_seq = [], []
        for r in rows:
            record = env.observe()
            # state identity: the saved record hash must match the reconstructed state
            if canonical_hash(record) != r["record_sha256"]:
                mismatches.append({"step": r["id"], "error": "record_sha256 mismatch: the "
                                                             "reconstructed state is not the one "
                                                             "the model was shown"})
                break
            n_state += 1

            reply = replies.get(r["id"])
            if reply is None:
                mismatches.append({"step": r["id"], "error": "no saved reply for a recorded step"})
                break
            payload = json.loads(reply) if isinstance(reply, str) else reply

            # Independent derivation of the executed action. This re-implements the interface
            # contract -- taxonomy decides validity, a valid reply's own dose is executed, an
            # invalid one falls back to the uniform-budget dose -- rather than calling
            # stage_d.apply_reply, which is the code under audit. The environment is then stepped
            # with the action we derived, not the one the record claims.
            tax = ix.taxonomy(record, payload)
            parse_hist[tax or "valid"] += 1
            if tax is None:
                derived_units = ix.executed_units(record, payload["raw"])
                derived_source = "model"
            else:
                derived_units = int(round(ix.uniform_dose(record) / record.dose_unit))
                derived_source = "fallback_uniform_budget"

            if derived_source != r["executed_source"]:
                mismatches.append({"step": r["id"], "error": "executed_source disagrees",
                                   "recorded": r["executed_source"], "derived": derived_source})
            else:
                n_source += 1

            # The mapping the superseded validator never checked: the executed dose must be the
            # one the reply and the fallback policy imply, not merely a plausible integer.
            if derived_units != r["executed_units"]:
                mismatches.append({"step": r["id"], "error": "executed_units disagrees",
                                   "recorded": r["executed_units"], "derived": derived_units})
            else:
                n_dose += 1

            _, _, _, info = env.step({"normalized_dose": derived_units * record.dose_unit})
            if not info.get("valid_action"):
                mismatches.append({"step": r["id"],
                                   "error": "environment rejected the derived action"})
            if abs(info["outcome"] - r["outcome"]) > tolerance:
                mismatches.append({"step": r["id"], "error": "outcome disagrees",
                                   "recorded": r["outcome"], "derived": info["outcome"]})
            if (r["budget_before"] - r["executed_units"] != r["budget_after"]
                    or info["budget_after"] != r["budget_after"]):
                mismatches.append({"step": r["id"], "error": "budget ledger disagrees",
                                   "recorded_after": r["budget_after"],
                                   "derived_after": info["budget_after"]})
            n_action += 1
            units_seq.append(info["executed_units"])
            outcomes_seq.append(info["outcome"])

        if len(units_seq) != T:
            continue
        a, V = oracle_tables(e)
        value = sum(a[t, e.action_units.index(u)] for t, u in enumerate(units_seq))
        per_episode.append({
            "episode_index": idx, "system": f"llm/{agent}/{view}",
            "patient_cluster": it["patient_cluster"], "split": it["split"],
            "expected_utility": e.parameters.b + value / T,
            "regret": (float(V[0, e.budget_units]) - value) / T,
            "realized_utility": float(np.mean(outcomes_seq)),
            "fallback_steps": sum(1 for r in rows if r["executed_source"] != "model"),
            "input_tokens": sum(int(r["input_tokens"]) for r in rows),
            "output_tokens": sum(int(r["output_tokens"]) for r in rows)})

    rep["checks"]["trajectory_replay"] = {
        "pass": not mismatches,
        "states_verified": n_state, "actions_rederived": n_action,
        "source_labels_rederived": n_source, "dose_mappings_verified": n_dose,
        "mismatches": len(mismatches), "examples": mismatches[:5],
        "parse_taxonomy": dict(parse_hist.most_common())}

    # ---- 5. exact complete join against the exported per-episode metrics
    metrics_p = run_dir / "stage_d" / f"episode_metrics_{safe(model_id)}.restricted.csv"
    join = {"pass": False, "reason": "metrics file absent"}
    if metrics_p.exists():
        exported = {}
        with open(metrics_p) as fh:
            for row in csv.DictReader(fh):
                exported[(int(row["episode_index"]), row["system"])] = row
        ours = {(p["episode_index"], p["system"]): p for p in per_episode}
        only_ours = sorted(set(ours) - set(exported))
        only_theirs = sorted(k for k in set(exported) - set(ours) if k[1].startswith("llm/"))
        diffs = []
        for k, p in ours.items():
            row = exported.get(k)
            if row is None:
                continue
            for field, tol in (("expected_utility", 1e-9), ("regret", 1e-9),
                               ("realized_utility", 1e-9), ("fallback_steps", 0),
                               ("input_tokens", 0), ("output_tokens", 0)):
                if field not in row or row[field] in ("", "nan"):
                    continue
                got, want = p[field], float(row[field])
                if abs(got - want) > tol:
                    diffs.append({"episode": k[0], "system": k[1], "field": field,
                                  "recomputed": got, "exported": want})
        join = {"pass": not only_ours and not only_theirs and not diffs and bool(ours),
                "recomputed": len(ours), "exported_llm_rows": len(exported) - len(only_theirs),
                "only_recomputed": only_ours[:5], "only_exported": only_theirs[:5],
                "field_mismatches": len(diffs), "examples": diffs[:5]}
    rep["checks"]["metric_join"] = join

    rep["coverage"] = {
        "model": model_id, "trajectories": len(by_traj),
        "steps": len(steps), "episodes": len({k[0] for k in by_traj}),
        "systems": sorted({f"llm/{k[1]}/{k[2]}" for k in by_traj}),
        "note": "coverage is for this study and model only; it says nothing about the nine-model "
                "harness_attr closed loops or the public-environment panels"}
    for name, c in rep["checks"].items():
        if not c.get("pass"):
            rep["failures"].append(f"{model_id}: {name}")
    return rep, per_episode


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--atlas-run", type=Path, required=True)
    ap.add_argument("--models", nargs="*", default=None)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    from followup24.audit_evidence import load_atlas
    from followup24.stage_d import load_plan

    plan = load_plan(a.run_dir)
    episodes, meta = load_atlas(a.atlas_run)
    by_key = {m["key"]: m for m in meta.to_dict("records")}

    # Coverage must follow the artifacts, not only the release list. This run's release names one
    # model and omits the other for a licence-verification reason, yet the omitted model's steps,
    # journal and metrics all exist -- so defaulting to the release silently validated half the
    # data while reporting success.
    from harness_attr.study import safe as _safe

    rel = json.loads((a.run_dir / "release.json").read_text())
    released = sorted(rel.get("models", []))
    omitted = sorted(rel.get("models_omitted", {}))
    artifact_models = sorted(
        m for m in set(released) | set(omitted)
        if (a.run_dir / "stage_d" / f"steps_{_safe(m)}.jsonl").exists())
    models = a.models or artifact_models
    report_coverage = {
        "released": released, "omitted_from_release": omitted,
        "models_with_stage_d_artifacts": artifact_models,
        "validated": list(models),
        "artifacts_present_but_not_released": sorted(set(artifact_models) - set(released)),
        "note": "a model omitted from the release whose artifacts exist is still evidence that "
                "must be validated or explicitly excluded; it is not silently out of scope"}

    report = {"run_dir": str(a.run_dir), "atlas_run": str(a.atlas_run),
              "model_coverage": report_coverage,
              "models": [], "verdict": "pass", "failures": []}
    any_model = False
    for m in models:
        try:
            rec, _ = validate_model(a.run_dir, a.atlas_run, m, plan, episodes, by_key)
        except ValidationFailed as exc:
            report["models"].append({"model_id": m, "error": str(exc)})
            report["failures"].append(f"{m}: {exc}")
            continue
        any_model = True
        report["models"].append(rec)
        report["failures"].extend(rec["failures"])

    # ---- independent oracle check: the DP must equal exhaustive enumeration on tiny cases,
    # and the same scoring function called twice would not establish that.
    oracle_rows, oracle_ok = [], True
    for idx, it in enumerate(plan["episodes"][:3]):
        e = episodes[it["key"]]
        A_, V_ = oracle_tables(e)
        # brute force over a truncated horizon with the real action grid and a reduced budget
        H = 3
        B = min(e.budget_units, max(e.action_units) * H)
        sub = np.full((H + 1, B + 1), -np.inf)
        sub[H, :] = 0.0
        for t in range(H - 1, -1, -1):
            for j, u in enumerate(e.action_units):
                if u > B:
                    break
                sub[t, u:] = np.maximum(sub[t, u:], A_[t, j] + sub[t + 1, : B + 1 - u])
        bf = brute_force_value(A_, e.action_units, B, H)
        ok = math.isclose(float(sub[0, B]), bf, rel_tol=0, abs_tol=1e-12)
        oracle_ok &= ok
        oracle_rows.append({"episode": it["key"], "horizon": H, "budget_units": B,
                            "dp_value": float(sub[0, B]), "brute_force_value": bf, "match": ok})
    report["oracle_verification"] = {
        "pass": oracle_ok, "cases": oracle_rows,
        "method": "the dynamic program is re-implemented from the episode parameters and checked "
                  "against exhaustive enumeration of every feasible action sequence on a "
                  "truncated horizon with the real action grid"}
    if not oracle_ok:
        report["failures"].append("oracle DP disagrees with exhaustive enumeration")

    # A validator that validated nothing has not passed.
    if not any_model:
        report["failures"].append(
            "no model was validated: every requested model was absent, empty or unreadable")
    report["verdict"] = "fail" if report["failures"] else "pass"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=1, default=str))

    print(f"verdict: {report['verdict'].upper()}")
    cov = report["model_coverage"]
    print(f"  coverage: released={cov['released']} artifacts={cov['models_with_stage_d_artifacts']}")
    if cov["artifacts_present_but_not_released"]:
        print(f"    note: artifacts exist for {cov['artifacts_present_but_not_released']} "
              "which the release omits; validated anyway")
    ov = report.get("oracle_verification", {})
    print(f"  oracle DP vs brute force: {'PASS' if ov.get('pass') else 'FAIL'} "
          f"({len(ov.get('cases', []))} cases)")
    for m in report["models"]:
        if "error" in m:
            print(f"  {m['model_id']}: {m['error']}"); continue
        c = m["checks"]
        print(f"  {m['model_id']}")
        idc = c["identity_completeness"]
        print(f"    identities expected/observed : {idc['expected']}/{idc['observed']} "
              f"(dup {idc['duplicate_count']}, missing {idc['missing_count']}, "
              f"unexpected {idc['unexpected_count']}, uncertain {idc['uncertain_count']})")
        rf = c["required_fields"]
        print(f"    rows missing fields/source   : {rf['missing_field_count']}/"
              f"{rf['missing_source_label_count']}")
        tr = c["trajectory_replay"]
        print(f"    states verified              : {tr['states_verified']}")
        print(f"    actions re-derived           : {tr['actions_rederived']}")
        print(f"    source labels re-derived     : {tr['source_labels_rederived']}")
        print(f"    dose mappings verified       : {tr['dose_mappings_verified']}")
        print(f"    replay mismatches            : {tr['mismatches']}")
        j = c["metric_join"]
        print(f"    metric join recomputed/mismatched: {j.get('recomputed')}/"
              f"{j.get('field_mismatches')}")
    for f in report["failures"][:8]:
        print("  FAILURE:", f)
    print("wrote", a.out)
    if report["verdict"] == "fail":
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
