"""Gate T: independent replay of the closed-loop action and accounting layer.

Counting 2,048 saved steps is not replay. Each step row carries the model's **raw** reply, so the
requested dose, the executed dose, the source label and the budget ledger can all be re-derived
from the raw text and checked against what was recorded -- without trusting any summary column.

What this cannot do, and does not pretend to: reconstruct `DoseEnvironment` and recompute
`expected_utility` / `regret`. That needs the privileged atlas (`episodes.privileged.json`,
`episode_meta.parquet`), which is not retained in `outputs/`. Those quantities are therefore
reported as NOT REPLAYED. A synthetic episode set could be substituted and would establish nothing
about the real run, so none is used.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

HORIZON = 16


def read_steps(p: Path):
    rows = []
    with open(p) as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def parse_requested_dose(raw):
    """Re-derive the requested normalized dose from the raw reply text, independently."""
    if not raw:
        return None, "empty"
    try:
        obj = json.loads(raw)
    except Exception:
        return None, "unparseable_json"
    if not isinstance(obj, dict):
        return None, "not_an_object"
    if "normalized_dose" not in obj:
        return None, "missing_key"
    v = obj["normalized_dose"]
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return None, "wrong_type"
    return float(v), None


def check_model(path: Path, metrics_csv: Path | None):
    rows = read_steps(path)
    traj = defaultdict(list)
    seen_ids = Counter()
    for r in rows:
        seen_ids[r["id"]] += 1
        traj[(r["episode_index"], r["agent"], r["view"])].append(r)

    problems = []
    dup = [i for i, n in seen_ids.items() if n > 1]
    if dup:
        problems.append(f"{len(dup)} duplicate step ids (e.g. {dup[:3]})")

    # ---- structure: contiguous 0..HORIZON-1 per trajectory, exactly HORIZON steps
    bad_len, bad_seq = [], []
    for k, v in traj.items():
        v.sort(key=lambda r: r["step"])
        if len(v) != HORIZON:
            bad_len.append((k, len(v)))
        if [r["step"] for r in v] != list(range(len(v))):
            bad_seq.append(k)
    if bad_len:
        problems.append(f"{len(bad_len)} trajectories not of length {HORIZON} (e.g. {bad_len[:3]})")
    if bad_seq:
        problems.append(f"{len(bad_seq)} trajectories with non-contiguous steps")

    # ---- budget ledger: budget_after == budget_before - executed_units, and it carries forward
    ledger_err, carry_err = 0, 0
    for k, v in traj.items():
        for i, r in enumerate(v):
            if r["budget_before"] - r["executed_units"] != r["budget_after"]:
                ledger_err += 1
            if i and v[i - 1]["budget_after"] != r["budget_before"]:
                carry_err += 1
    if ledger_err:
        problems.append(f"{ledger_err} steps where budget_after != budget_before - executed_units")
    if carry_err:
        problems.append(f"{carry_err} steps where the budget does not carry forward")

    # ---- raw reply re-parse: taxonomy validity and the executed action's source
    tax_hist, source_hist = Counter(), Counter()
    tax_disagree, source_disagree, dose_disagree = 0, 0, 0
    examples = []
    for r in rows:
        dose, why = parse_requested_dose(r.get("raw"))
        replay_valid = why is None
        recorded_valid = (r.get("taxonomy") == "valid")
        tax_hist[r.get("taxonomy")] += 1
        source_hist[r.get("executed_source")] += 1
        if replay_valid != recorded_valid:
            tax_disagree += 1
            if len(examples) < 5:
                examples.append({"id": r["id"], "recorded_taxonomy": r.get("taxonomy"),
                                 "replay_reason": why})
        # the source label must follow validity: a valid reply is the model's own action,
        # an invalid one must be attributed to the fallback
        expect_source = "model" if recorded_valid and not r.get("error") else "fallback"
        if r.get("executed_source") not in (expect_source, None):
            source_disagree += 1
        # where the model's action was executed, the executed units must encode the parsed dose
        if recorded_valid and r.get("executed_source") == "model" and dose is not None:
            # executed_units * dose_unit == requested dose; dose_unit is not in the row, so check
            # the weaker but still binding property: units are a non-negative integer consistent
            # with a positive requested dose
            u = r.get("executed_units")
            if not isinstance(u, int) or u < 0 or (dose > 0 and u == 0):
                dose_disagree += 1
    if tax_disagree:
        problems.append(f"{tax_disagree} steps where re-parsing the raw reply disagrees with the "
                        f"recorded taxonomy (e.g. {examples[:2]})")
    if source_disagree:
        problems.append(f"{source_disagree} steps where executed_source does not follow validity")
    if dose_disagree:
        problems.append(f"{dose_disagree} steps where executed_units is inconsistent with the "
                        "parsed dose")

    # ---- aggregate recomputation against the per-episode metrics, where it does not need the oracle
    agg = {"recomputed": 0, "compared": 0, "mismatches": 0, "examples": []}
    if metrics_csv and metrics_csv.exists():
        recomputed = defaultdict(lambda: {"fallback_steps": 0, "input_tokens": 0,
                                          "output_tokens": 0})
        for (ep, agent, view), v in traj.items():
            # episode_metrics names the LLM systems "llm/<agent>/<view>"; the CPU baselines are
            # separate rows with no step records, and are skipped rather than silently matched.
            d = recomputed[(int(ep), f"llm/{agent}/{view}")]
            d["fallback_steps"] += sum(1 for r in v if r.get("executed_source") == "fallback")
            d["input_tokens"] += sum(int(r.get("input_tokens") or 0) for r in v)
            d["output_tokens"] += sum(int(r.get("output_tokens") or 0) for r in v)
        agg["recomputed"] = len(recomputed)
        with open(metrics_csv) as fh:
            for row in csv.DictReader(fh):
                sysname = row["system"]
                cand = recomputed.get((int(row["episode_index"]), sysname))
                if cand is None:
                    continue   # CPU baseline rows have no step records to replay
                agg["compared"] += 1
                for col, got in (("fallback_steps", cand["fallback_steps"]),
                                 ("input_tokens", cand["input_tokens"]),
                                 ("output_tokens", cand["output_tokens"])):
                    if col in row and row[col] not in ("", "nan"):
                        if int(float(row[col])) != got:
                            agg["mismatches"] += 1
                            if len(agg["examples"]) < 5:
                                agg["examples"].append(
                                    {"episode": row["episode_index"], "system": sysname,
                                     "column": col, "recorded": row[col], "recomputed": got})
        if agg["mismatches"]:
            problems.append(f"{agg['mismatches']} per-episode aggregate disagreements "
                            f"(e.g. {agg['examples'][:2]})")
        if agg["compared"] == 0:
            # A check that compares nothing is not a check that passed.
            problems.append("per-episode aggregate comparison matched zero rows; the join keys "
                            "do not line up and nothing was actually verified")

    return {
        "steps": len(rows), "trajectories": len(traj),
        "taxonomy": dict(tax_hist.most_common()),
        "executed_source": dict(source_hist.most_common()),
        "raw_reparse_disagreements": tax_disagree,
        "source_label_disagreements": source_disagree,
        "budget_ledger_errors": ledger_err, "budget_carry_errors": carry_err,
        "aggregate_recomputation": agg,
        "problems": problems,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    sd = a.run_dir / "stage_d"
    report = {"run_dir": str(a.run_dir), "models": {}, "verdict": "pass", "failures": []}
    for p in sorted(sd.glob("steps_*.jsonl")):
        model = p.stem[len("steps_"):]
        metrics = sd / f"episode_metrics_{model}.restricted.csv"
        rec = check_model(p, metrics if metrics.exists() else None)
        report["models"][model] = rec
        for pr in rec["problems"]:
            report["failures"].append(f"{model}: {pr}")

    atlas_present = bool(list(a.run_dir.parent.glob("*/episodes.privileged.json")))
    report["not_replayed"] = {
        "expected_utility_and_regret": "NOT REPLAYED. Recomputing these requires reconstructing "
                                       "DoseEnvironment and the exact oracle from the privileged "
                                       "atlas (episodes.privileged.json, episode_meta.parquet), "
                                       "which is not retained under outputs/. No synthetic "
                                       "substitute is used, because a fixture cannot establish "
                                       "that the real run was correct.",
        "atlas_found": atlas_present,
    }
    report["verdict"] = "fail" if report["failures"] else "pass"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=1))

    print(f"verdict: {report['verdict'].upper()}")
    for model, rec in report["models"].items():
        print(f"  {model}")
        print(f"    steps={rec['steps']}  trajectories={rec['trajectories']}")
        print(f"    raw re-parse disagreements  : {rec['raw_reparse_disagreements']}")
        print(f"    source label disagreements  : {rec['source_label_disagreements']}")
        print(f"    budget ledger errors        : {rec['budget_ledger_errors']}")
        print(f"    budget carry-forward errors : {rec['budget_carry_errors']}")
        ag = rec["aggregate_recomputation"]
        print(f"    aggregates recomputed/compared/mismatched: "
              f"{ag['recomputed']}/{ag['compared']}/{ag['mismatches']}")
        print(f"    executed_source: {rec['executed_source']}")
    print(f"  oracle metrics: {'NOT REPLAYED (atlas absent)'}")
    for f in report["failures"][:8]:
        print("  FAILURE:", f)
    print("wrote", a.out)
    return 1 if report["verdict"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
