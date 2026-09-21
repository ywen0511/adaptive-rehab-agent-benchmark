"""B2: coverage, selection bias, and cross-interface rank agreement with uncertainty.

Two corrections to the superseded analysis.

First, the quantity previously called MAS is `valid_only_regret = E[L | valid]`, a conditional mean
over a subset that each model selects for itself. Models with low validity are scored on a smaller,
possibly easier panel, so the number is not comparable across models without stating coverage. We
report coverage, pairwise common-valid subsets, and a hand-checkable selection demonstration.

Second, the superseded "ranking recovery" compared each candidate score against the ranking
produced by the enum-constrained interface and reported a point change from about 0.107 to 0.179
with no uncertainty. Constrained decoding is a different interface, not ground truth for the
unconstrained policy, so the statistic is renamed **cross-interface rank agreement**, computed with
tie-aware Kendall tau-b, and the *difference* between the two agreements is bootstrapped with the
model alignment preserved.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np


def kendall_tau_b(x: dict, y: dict) -> float:
    """Tie-aware Kendall tau-b over the common keys. NaN if undefined."""
    keys = sorted(set(x) & set(y))
    n = len(keys)
    if n < 2:
        return math.nan
    con = dis = tx = ty = 0
    for a, b in itertools.combinations(keys, 2):
        dx, dy = x[a] - x[b], y[a] - y[b]
        if dx == 0 and dy == 0:
            tx += 1; ty += 1; continue
        if dx == 0:
            tx += 1; continue
        if dy == 0:
            ty += 1; continue
        if dx * dy > 0:
            con += 1
        else:
            dis += 1
    d = math.sqrt((con + dis + tx) * (con + dis + ty))
    return (con - dis) / d if d > 0 else math.nan


def load(records_csv: Path, protocol: str = "no_repair"):
    per = defaultdict(dict)     # (cond,agent,view,model) -> record -> (valid, model_loss)
    dloss = defaultdict(dict)   # (cond,agent,view,default) -> record -> default loss
    cluster = {}
    with open(records_csv) as fh:
        for r in csv.DictReader(fh):
            if r["protocol"] != protocol:
                continue
            rec = int(r["record"])
            cluster[rec] = r["patient_cluster"]
            ck = (r["condition"], r["agent"], r["view"])
            v = int(r["first_valid"])
            ml = r["model_conditional_regret"]
            ml = float(ml) if ml not in ("", "nan") else math.nan
            per[ck + (r["model_id"],)][rec] = (v, ml)
            dloss[ck + (r["default"],)][rec] = float(r["default_conditional_regret"])
    return per, dloss, cluster


def analyse(records_csv: Path, out_dir: Path, replicates: int = 2000, seed: int = 20260920):
    per, dloss, cluster = load(records_csv)
    recs_all = sorted(cluster)
    by_cluster = defaultdict(list)
    for r in recs_all:
        by_cluster[cluster[r]].append(r)
    clusters = sorted(by_cluster)
    pos = {r: i for i, r in enumerate(recs_all)}
    rng = np.random.default_rng(seed)
    draw_rows = []
    for _ in range(replicates):
        picked = rng.integers(0, len(clusters), len(clusters))
        draw_rows.append([pos[r] for i in picked for r in by_cluster[clusters[i]]])
    width = min(len(r) for r in draw_rows)
    draw_index = np.array([r[:width] for r in draw_rows], dtype=np.int64)

    cells = sorted({k[:3] for k in per})
    models = sorted({k[3] for k in per})
    defaults = sorted({k[3] for k in dloss})

    # ---------------- coverage and selection ----------------
    cov_rows = []
    for ck in cells:
        for m in models:
            d = per.get(ck + (m,))
            if not d:
                continue
            vs = np.array([d[r][0] for r in recs_all], dtype=float)
            ml = np.array([d[r][1] for r in recs_all], dtype=float)
            n_valid = int(vs.sum())
            valid_only = float(np.nanmean(ml[vs == 1])) if n_valid else math.nan
            cov_rows.append({
                "condition": ck[0], "agent": ck[1], "view": ck[2], "model_id": m,
                "records": len(recs_all), "patient_clusters": len(clusters),
                "valid_records": n_valid, "valid_rate": n_valid / len(recs_all),
                "valid_only_regret": valid_only if n_valid else "NA",
                "valid_only_regret_defined": int(bool(n_valid)),
                "note": ("valid_only_regret is a conditional mean over this model's own valid "
                         "subset; it is not comparable across models without coverage"),
            })

    # pairwise common-valid coverage, and the all-model common-valid subset
    pair_rows = []
    for ck in cells:
        present = [m for m in models if ck + (m,) in per]
        allvalid = set(recs_all)
        for m in present:
            allvalid &= {r for r in recs_all if per[ck + (m,)][r][0] == 1}
        for mi, mj in itertools.combinations(present, 2):
            di, dj = per[ck + (mi,)], per[ck + (mj,)]
            common = [r for r in recs_all if di[r][0] == 1 and dj[r][0] == 1]
            row = {"condition": ck[0], "agent": ck[1], "view": ck[2],
                   "model_a": mi, "model_b": mj,
                   "common_valid_records": len(common),
                   "coverage_of_panel": len(common) / len(recs_all),
                   "all_model_common_valid_records": len(allvalid)}
            if common:
                row["mean_loss_a_on_common"] = float(np.mean([di[r][1] for r in common]))
                row["mean_loss_b_on_common"] = float(np.mean([dj[r][1] for r in common]))
            else:
                row["mean_loss_a_on_common"] = "NA"
                row["mean_loss_b_on_common"] = "NA"
            pair_rows.append(row)

    # ---------------- cross-interface rank agreement ----------------
    # Reference: the enum-constrained interface, where the valid rate is one so no substitution
    # occurs. This is a DIFFERENT INTERFACE, not the unconstrained policy's ground truth.
    agree_rows = []
    for agent in sorted({c[1] for c in cells}):
        for view in sorted({c[2] for c in cells}):
            ref_key = ("list_enum", agent, view)
            src_key = ("nolist_free", agent, view)
            ref = {}
            for m in models:
                d = per.get(ref_key + (m,))
                if not d:
                    continue
                ml = np.array([d[r][1] for r in recs_all], dtype=float)
                vs = np.array([d[r][0] for r in recs_all], dtype=float)
                if vs.sum() == len(recs_all):
                    ref[m] = ml
            if len(ref) < 3:
                continue
            for dk in defaults:
                raw, attr, keep = {}, {}, []
                for m in models:
                    d = per.get(src_key + (m,))
                    if not d or m not in ref:
                        continue
                    vs = np.array([d[r][0] for r in recs_all], dtype=float)
                    ml = np.array([d[r][1] for r in recs_all], dtype=float)
                    dl = np.array([dloss[src_key + (dk,)][r] for r in recs_all], dtype=float)
                    raw[m] = np.where(vs == 1, np.nan_to_num(ml), dl)
                    if vs.sum() == 0:
                        continue  # valid_only is undefined; excluded and counted below
                    attr[m] = (vs, ml)
                    keep.append(m)
                if len(keep) < 3:
                    continue
                def point(sel):
                    return kendall_tau_b({m: float(np.mean(ref[m])) for m in sel},
                                         {m: v for m, v in sel.items()} if isinstance(sel, dict) else {})
                ref_pt = {m: float(np.mean(ref[m])) for m in keep}
                raw_pt = {m: float(np.mean(raw[m])) for m in keep}
                attr_pt = {m: float(np.nanmean(attr[m][1][attr[m][0] == 1])) for m in keep}
                t_raw = kendall_tau_b(ref_pt, raw_pt)
                t_attr = kendall_tau_b(ref_pt, attr_pt)
                b_raw = np.empty(replicates); b_attr = np.empty(replicates)
                undefined = 0
                for b in range(replicates):
                    idx = draw_index[b]
                    rp = {m: float(ref[m][idx].mean()) for m in keep}
                    rr = {m: float(raw[m][idx].mean()) for m in keep}
                    aa = {}
                    for m in keep:
                        vs, ml = attr[m]
                        sel = idx[vs[idx] == 1]
                        aa[m] = float(np.nanmean(ml[sel])) if sel.size else math.nan
                    if any(math.isnan(x) for x in aa.values()):
                        undefined += 1
                        b_raw[b] = b_attr[b] = math.nan
                        continue
                    b_raw[b] = kendall_tau_b(rp, rr)
                    b_attr[b] = kendall_tau_b(rp, aa)
                diff = b_attr - b_raw
                ok = ~np.isnan(diff)
                agree_rows.append({
                    "agent": agent, "view": view, "source_condition": "nolist_free",
                    "reference_condition": "list_enum", "default": dk,
                    "effective_models": len(keep),
                    "models_excluded_undefined_valid_only": len(ref) - len(keep),
                    "tau_b_raw_measured": t_raw, "tau_b_valid_only": t_attr,
                    "difference_point": t_attr - t_raw,
                    "difference_ci_lo": float(np.nanquantile(diff, 0.025)) if ok.any() else "NA",
                    "difference_ci_hi": float(np.nanquantile(diff, 0.975)) if ok.any() else "NA",
                    "difference_excludes_zero": (int(bool(ok.any() and
                                                          (np.nanquantile(diff, 0.025) > 0 or
                                                           np.nanquantile(diff, 0.975) < 0)))),
                    "undefined_replicates": undefined,
                    "note": ("reference is a different interface (enum-constrained), not the "
                             "unconstrained policy; this is agreement, not recovery of truth"),
                })

    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("coverage_by_model.csv", cov_rows),
                       ("selection_and_rank_agreement.csv", agree_rows),
                       ("pairwise_common_valid.csv", pair_rows)):
        if rows:
            with open(out_dir / name, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                w.writeheader(); w.writerows(rows)

    qualified = sum(r["difference_excludes_zero"] for r in agree_rows)
    summary = {"coverage_rows": len(cov_rows), "agreement_rows": len(agree_rows),
               "agreement_rows_with_interval_excluding_zero": qualified,
               "bootstrap": {"replicates": replicates, "seed": seed, "unit": "patient_cluster"},
               "panel": {"records": len(recs_all), "patient_clusters": len(clusters)}}
    (out_dir / "selection_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True))
    print(json.dumps(summary, indent=1, sort_keys=True))
    for r in agree_rows:
        print("  %-8s %-8s %-9s eff_models=%d  tau_raw=%+.3f tau_valid_only=%+.3f  diff=%+.3f "
              "CI[%s, %s] excl0=%d" % (r["agent"], r["view"], r["default"], r["effective_models"],
                                       r["tau_b_raw_measured"], r["tau_b_valid_only"],
                                       r["difference_point"],
                                       (("%+.3f" % r["difference_ci_lo"]) if r["difference_ci_lo"] != "NA" else "NA"),
                                       (("%+.3f" % r["difference_ci_hi"]) if r["difference_ci_hi"] != "NA" else "NA"),
                                       r["difference_excludes_zero"]))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--replicates", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20260920)
    a = ap.parse_args(argv)
    analyse(a.records, a.out, a.replicates, a.seed)


if __name__ == "__main__":
    main()
