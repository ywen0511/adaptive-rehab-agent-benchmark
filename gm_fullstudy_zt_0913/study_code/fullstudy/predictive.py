"""Phase 4 predictive track on the frozen Stage-34 cohort (separate from decision tables).

Faithful re-implementation (not an import or execution) of the copied Stage-34 definitions in
`reference/adaptive_visit_ssm/src/stage34_neural_core.py` and `run_stage34_neural_benchmark.py`:
token features [log(dt+1e-3), dose, y_{i-1}] standardized on training tokens; teacher-forced vs
strict block inputs (outcome channel after the training boundary = final training outcome);
GRU/LSTM (48x2) and causal Transformer (48, 3 layers, 4 heads, fixed PE); Adam 3e-3, <=30 epochs,
patience 5 after epoch 12; checkpoints selected by validation RMSE per mode; Gaussian metrics with
validation-calibrated SD. Added comparators: last observed outcome (reference definition),
penalized mixed-effects AR and histogram gradient boosting. Test rows never select anything.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .common import REPO, file_inventory, new_run_dir, provenance, utc_now, write_json

OBS = REPO / "reference/supplemental_stage33_34/stage34_observations.parquet"
REFERENCE = REPO / "reference/adaptive_visit_ssm/results/stage34_neural_benchmark"
Z95 = 1.95996398


def gaussian_metrics(y, prediction, sd):
    y, prediction = np.asarray(y, float), np.asarray(prediction, float)
    r = y - prediction
    s = max(float(sd), 1e-8)
    return {"n": int(len(y)), "rmse": float(np.sqrt(np.mean(r**2))), "mae": float(np.mean(np.abs(r))),
            "proper_score": float(np.mean(0.5 * (math.log(2 * math.pi * s**2) + r**2 / s**2))),
            "coverage95": float(np.mean(np.abs(r) <= Z95 * s)), "width95": float(2 * Z95 * s)}


def load_sequences():
    cols = ["episode_id", "uid", "task", "observation_number", "gap_days", "normalized_dose",
            "observed_rate_reps_sec", "frozen_split", "forward_train_n", "forward_validation_n", "forward_test_n"]
    d = pd.read_parquet(OBS, columns=cols).sort_values(["episode_id", "observation_number"], kind="mergesort").reset_index(drop=True)
    d["row_id"] = np.arange(len(d), dtype=np.int64)
    seqs, fsum, fsq, fn = [], np.zeros(3), np.zeros(3), 0
    tasks = sorted(d.task.unique())
    for eid, g in d.groupby("episode_id", sort=False):
        n = len(g)
        tn, vn = int(g.forward_train_n.iat[0]), int(g.forward_validation_n.iat[0])
        if min(tn, vn, n - tn - vn) < 1:
            raise ValueError("invalid chronological split")
        y = g.observed_rate_reps_sec.to_numpy(np.float32)
        raw = np.zeros((n, 3), np.float32)
        raw[:, 0] = np.log(g.gap_days.to_numpy(np.float32) + 1e-3)
        raw[:, 1] = g.normalized_dose.to_numpy(np.float32)
        raw[1:, 2] = y[:-1]
        fsum += raw[:tn].sum(0, dtype=np.float64)
        fsq += (raw[:tn].astype(np.float64) ** 2).sum(0)
        fn += tn
        seqs.append({"episode_id": eid, "uid": g.uid.iat[0], "task_code": tasks.index(g.task.iat[0]),
                     "row_id": g.row_id.to_numpy(), "raw": raw, "y": y, "n": n, "train_n": tn, "validation_n": vn})
    mean = fsum / fn
    sd = np.sqrt(np.maximum(fsq / fn - mean**2, 0)) + 1e-6
    for r in seqs:
        teacher = ((r["raw"] - mean) / sd).astype(np.float32)
        block = teacher.copy()
        block[r["train_n"]:, 2] = (r["y"][r["train_n"] - 1] - mean[2]) / sd[2]
        r["x_teacher"], r["x_block"] = teacher, block
    return seqs, mean, sd, d


def split_masks(r):
    n, tn, vn = r["n"], r["train_n"], r["validation_n"]
    idx = np.arange(n)
    return idx < tn, (idx >= tn) & (idx < tn + vn), idx >= tn + vn


def evaluate_predictions(name, seed, mode, seqs, preds, extra=None):
    """preds: list of arrays aligned to seqs. Validation-calibrated SD, reference metric definitions."""
    parts = {"validation": ([], []), "test": ([], [])}
    for r, p in zip(seqs, preds):
        _, val, test = split_masks(r)
        parts["validation"][0].append(r["y"][val]); parts["validation"][1].append(p[val])
        parts["test"][0].append(r["y"][test]); parts["test"][1].append(p[test])
    yv, pv = np.concatenate(parts["validation"][0]), np.concatenate(parts["validation"][1])
    calib = float(np.sqrt(np.mean((yv - pv) ** 2)))
    rows = []
    for split, (ys, ps) in parts.items():
        rows.append({"model": name, "seed": seed, "mode": mode, "split": split,
                     "validation_calibrated_sd": calib, "selection_uses_test": False,
                     **gaussian_metrics(np.concatenate(ys), np.concatenate(ps), calib), **(extra or {})})
    return rows


# ----------------------------------------------------------------------------- simple comparators
def last_outcome(seqs):
    rows = []
    for mode in ("teacher", "block"):
        preds = []
        for r in seqs:
            y = r["y"].astype(float)
            preds.append(np.r_[y[0], y[:-1]] if mode == "teacher" else np.repeat(y[r["train_n"] - 1], r["n"]))
        rows += evaluate_predictions("Last observed outcome", 0, mode, seqs, preds)
    return rows


def design(r, mode):
    """[standardized log-gap, standardized dose, raw dose^0.3, standardized previous/anchored outcome, index]."""
    x = r[f"x_{mode}"]
    n = r["n"]
    return np.column_stack([x[:, 0], x[:, 1], np.power(np.maximum(r["raw"][:, 1], 0), 0.3), x[:, 2], np.arange(n) / 100.0])


def mixed_ar(seqs):
    """Ridge-penalized AR with task fixed effects and patient random intercepts (training tokens only)."""
    tasks = sorted({r["task_code"] for r in seqs})
    patients = sorted({r["uid"] for r in seqs})
    pidx = {u: i for i, u in enumerate(patients)}
    rows, best, blocks = [], {}, []
    for r in seqs:
        tr, _, _ = split_masks(r)
        T = np.zeros((r["n"], len(tasks)))
        T[:, tasks.index(r["task_code"])] = 1
        blocks.append((np.hstack([design(r, "teacher"), T])[tr], pidx[r["uid"]], r["y"][tr].astype(float)))
    F = np.vstack([b[0] for b in blocks])  # task one-hot acts as the intercept
    ya = np.concatenate([b[2] for b in blocks])
    pa = np.concatenate([np.full(len(b[2]), b[1]) for b in blocks])
    from scipy.sparse import csr_matrix, hstack, identity, vstack
    from scipy.sparse.linalg import lsqr

    P = csr_matrix((np.ones(len(pa)), (np.arange(len(pa)), pa)), shape=(len(pa), len(patients)))
    A = hstack([csr_matrix(F), P]).tocsr()
    for lam in (0.1, 1.0, 10.0, 100.0):
        reg = hstack([csr_matrix((len(patients), F.shape[1])), math.sqrt(lam) * identity(len(patients))])
        sol = lsqr(vstack([A, reg]), np.concatenate([ya, np.zeros(len(patients))]), atol=1e-10, btol=1e-10)[0]
        beta, u = sol[: F.shape[1]], sol[F.shape[1]:]
        for mode in ("teacher", "block"):
            preds = []
            for r in seqs:
                T = np.zeros((r["n"], len(tasks)))
                T[:, tasks.index(r["task_code"])] = 1
                preds.append(np.hstack([design(r, mode), T]) @ beta + u[pidx[r["uid"]]])
            v = float(np.sqrt(np.mean(np.concatenate([(r["y"] - p)[split_masks(r)[1]] for r, p in zip(seqs, preds)]) ** 2)))
            if mode not in best or v < best[mode][0]:
                best[mode] = (v, lam, preds)
    for mode, (v, lam, p) in best.items():
        rows += evaluate_predictions("Penalized mixed-effects AR", 0, mode, seqs, p, {"selected_lambda": lam, "selection_validation_rmse": v})
    return rows


def hgb(seqs):
    from sklearn.ensemble import HistGradientBoostingRegressor

    def features(r, mode):
        x = r[f"x_{mode}"]
        tr, _, _ = split_masks(r)
        pmean = float(r["y"][tr].mean())
        return np.column_stack([x[:, 0], x[:, 1], x[:, 2], np.full(r["n"], r["task_code"]), np.arange(r["n"]),
                                np.full(r["n"], pmean), np.full(r["n"], r["train_n"])])

    Xtr = np.vstack([features(r, "teacher")[split_masks(r)[0]] for r in seqs])
    ytr = np.concatenate([r["y"][split_masks(r)[0]] for r in seqs])
    rows, best = [], {}
    for lr, leaves in ((0.05, 31), (0.1, 63)):
        model = HistGradientBoostingRegressor(learning_rate=lr, max_leaf_nodes=leaves, max_iter=300,
                                              categorical_features=[3], random_state=101)
        model.fit(Xtr, ytr)
        for mode in ("teacher", "block"):
            preds = [model.predict(features(r, mode)) for r in seqs]
            v = float(np.sqrt(np.mean(np.concatenate([(r["y"] - p)[split_masks(r)[1]] for r, p in zip(seqs, preds)]) ** 2)))
            if mode not in best or v < best[mode][0]:
                best[mode] = (v, {"learning_rate": lr, "max_leaf_nodes": leaves}, preds)
    for mode, (v, hp, p) in best.items():
        rows += evaluate_predictions("Histogram gradient boosting", 101, mode, seqs, p, {"selected": json.dumps(hp), "selection_validation_rmse": v})
    return rows


# ----------------------------------------------------------------------------- neural comparators
def neural(name, seed, seqs, device, epochs=30):
    import torch
    from torch import nn

    torch.manual_seed(seed)
    max_len = max(r["n"] for r in seqs)

    class RNN(nn.Module):
        def __init__(self, cell):
            super().__init__()
            self.rnn = cell(3, 48, 2, batch_first=True)
            self.out = nn.Linear(48, 1)

        def forward(self, x, pad=None):
            return self.out(self.rnn(x)[0]).squeeze(-1)

    class Transformer(nn.Module):
        def __init__(self):
            super().__init__()
            dim = 48
            self.emb = nn.Linear(3, dim)
            index = torch.arange(max_len, dtype=torch.float32).unsqueeze(1)
            div = torch.exp(torch.arange(0, dim, 2, dtype=torch.float32) * (-math.log(10000.0) / dim))
            pe = torch.zeros(max_len, dim)
            pe[:, 0::2], pe[:, 1::2] = torch.sin(index * div), torch.cos(index * div)
            self.register_buffer("pe", pe.unsqueeze(0))
            self.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(dim, 4, dim * 2, batch_first=True, dropout=0.0), 3)
            self.out = nn.Linear(dim, 1)

        def forward(self, x, pad=None):
            h = self.emb(x) + self.pe[:, : x.shape[1]]
            causal = torch.triu(torch.full((x.shape[1], x.shape[1]), float("-inf"), device=x.device), diagonal=1)
            return self.out(self.enc(h, mask=causal, src_key_padding_mask=pad)).squeeze(-1)

    model = (RNN(nn.GRU) if name == "GRU" else RNN(nn.LSTM) if name == "LSTM" else Transformer()).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)

    def batches(shuffle, bseed):
        rng = np.random.default_rng(bseed)
        order = np.arange(len(seqs))
        if shuffle:
            rng.shuffle(order)
        order = sorted(order, key=lambda i: seqs[i]["n"])
        s = 0
        while s < len(order):
            w0 = seqs[order[s]]["n"]
            bs = max(1, min(64, int(2_000_000 / max(w0 * w0, 1)))) if name == "Transformer" else max(1, min(256, int(60_000 / max(w0, 1))))
            inds = order[s : s + bs]
            w = max(seqs[i]["n"] for i in inds)
            xt = np.zeros((len(inds), w, 3), np.float32); xb = np.zeros_like(xt)
            y = np.zeros((len(inds), w), np.float32)
            act = np.zeros((len(inds), w), bool); tr = np.zeros_like(act); va = np.zeros_like(act)
            for j, i in enumerate(inds):
                r = seqs[i]; n = r["n"]
                xt[j, :n], xb[j, :n], y[j, :n], act[j, :n] = r["x_teacher"], r["x_block"], r["y"], True
                tr[j, : r["train_n"]] = True
                va[j, r["train_n"] : r["train_n"] + r["validation_n"]] = True
            yield inds, {k: torch.from_numpy(v).to(device) for k, v in (("xt", xt), ("xb", xb), ("y", y), ("act", act), ("tr", tr), ("va", va))}
            s += len(inds)

    best = {"teacher": (math.inf, None, 0), "block": (math.inf, None, 0)}
    patience = {"teacher": 0, "block": 0}
    history = []
    for epoch in range(1, epochs + 1):
        model.train()
        for _, b in batches(True, seed + epoch):
            opt.zero_grad()
            pred = model(b["xt"], ~b["act"])
            loss = ((pred[b["tr"]] - b["y"][b["tr"]]) ** 2).mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            opt.step()
        model.eval()
        tot = {"teacher": [0.0, 0], "block": [0.0, 0]}
        with torch.no_grad():
            for _, b in batches(False, 0):
                for mode, key in (("teacher", "xt"), ("block", "xb")):
                    err = model(b[key], ~b["act"])[b["va"]] - b["y"][b["va"]]
                    tot[mode][0] += float((err**2).sum()); tot[mode][1] += int(err.numel())
        val = {m: math.sqrt(s / n) for m, (s, n) in tot.items()}
        history.append({"epoch": epoch, **{f"validation_{m}_rmse": v for m, v in val.items()}})
        for m in val:
            if val[m] < best[m][0] - 1e-5:
                best[m] = (val[m], copy.deepcopy(model.state_dict()), epoch); patience[m] = 0
            else:
                patience[m] += 1
        print(f"{name} seed {seed} epoch {epoch} {val}", flush=True)
        if epoch >= 12 and min(patience.values()) >= 5:
            break
    rows = []
    for mode, key in (("teacher", "xt"), ("block", "xb")):
        model.load_state_dict(best[mode][1]); model.eval()
        preds = [None] * len(seqs)
        with torch.no_grad():
            for inds, b in batches(False, 0):
                p = model(b[key], ~b["act"]).cpu().numpy()
                for j, i in enumerate(inds):
                    preds[i] = p[j, : seqs[i]["n"]]
        rows += evaluate_predictions(name, seed, mode, seqs, preds, {"selection_epoch": best[mode][2], "selection_validation_rmse": best[mode][0]})
    return rows, history


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", choices=["classical", "neural"], required=True)
    parser.add_argument("--seeds", default="101,202,303")
    args = parser.parse_args(argv)
    run_dir = new_run_dir(f"predictive_{args.part}")
    started = time.monotonic()
    seqs, mean, sd, _ = load_sequences()
    rows, histories = [], {}
    if args.part == "classical":
        rows += last_outcome(seqs)
        rows += mixed_ar(seqs)
        rows += hgb(seqs)
    else:
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
        for name in ("GRU", "LSTM", "Transformer"):
            for seed in [int(s) for s in args.seeds.split(",")]:
                r, h = neural(name, seed, seqs, device)
                rows += r
                histories[f"{name}_{seed}"] = h
                pd.DataFrame(rows).to_csv(run_dir / "metrics.csv", index=False)
    metrics = pd.DataFrame(rows)
    metrics.to_csv(run_dir / "metrics.csv", index=False)
    reference = pd.read_csv(REFERENCE / "reference_metrics.csv")
    ref_summary = pd.read_csv(REFERENCE / "main_model_comparison_summary.csv")
    write_json(run_dir / "histories.json", histories)
    write_json(run_dir / "summary.json", {
        "created_utc": utc_now(), "elapsed_seconds": time.monotonic() - started,
        "feature_mean": mean.tolist(), "feature_sd": sd.tolist(), "episodes": len(seqs),
        "reference_files": ["reference_metrics.csv", "main_model_comparison_summary.csv"],
        "note": "Prediction track only; M1 predictions are not re-fit here (owner golden NumPy agreement tests passed on hydrated inputs).",
    })
    ref_summary.to_csv(run_dir / "reference_main_model_comparison_summary.copy.csv", index=False)
    reference.to_csv(run_dir / "reference_metrics.copy.csv", index=False)
    write_json(run_dir / "provenance.json", provenance())
    write_json(run_dir / "manifest.json", {"artifact_type": f"gm_predictive_{args.part}_v1", "status": "complete", "files": file_inventory(run_dir)})
    print(metrics.to_string()[:6000])
    print("PREDICTIVE_DONE", run_dir)
    return 0


if __name__ == "__main__":
    import os
    import sys

    code = main()
    sys.stdout.flush()
    os._exit(code)
