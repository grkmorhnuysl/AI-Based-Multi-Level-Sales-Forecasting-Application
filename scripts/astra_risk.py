"""Constrained opinion pools calibrated exclusively on closed pre-2017 paths."""

import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from astra_catalog import YEARS, life, load_catalog
from astra_catalog_report import report
from astra_iowa_data import digest
from astra_repeat import fit
from astra_store_history import OUT as STORES
from astra_timing import OUT, forecast, load_labels
from scipy.optimize import minimize

CAL = (2014, 2015, 2016)
METHODS = ("life", "global_mix", "risk_mix", "free_mix")


def bands(p):
    return np.searchsorted([0.5, 0.9], p, side="right")


def learn(y, forecasts, group, segments=3, constrain=True):
    y = y.ravel()
    x = forecasts.reshape(-1, 3)
    groups = group.ravel() if segments > 1 else np.zeros(len(y), int)
    base = x[:, 0] - y
    delta = x[:, 1:] - x[:, :1]
    l1 = max(1, abs(base).sum())
    l2 = max(1, base @ base)
    budget = abs(base.sum())

    def errors(w):
        return base + (delta * w.reshape(-1, 2)[groups]).sum(1)

    def objective(w):
        return np.abs(errors(w)).sum() / l1

    def constraints(w):
        simplex = 1 - w.reshape(-1, 2).sum(1)
        if not constrain:
            return simplex
        e = errors(w)
        return np.r_[
            simplex, 1 - (e @ e) / l2, (budget - e.sum()) / l1, (budget + e.sum()) / l1
        ]

    sol = minimize(
        objective,
        np.zeros(2 * segments),
        method="SLSQP",
        constraints={"type": "ineq", "fun": constraints},
        bounds=[(0, 1)] * (2 * segments),
        options={"maxiter": 200, "ftol": 1e-10},
    )
    valid = sol.success and np.min(constraints(sol.x)) >= -1e-7 and sol.fun <= 1 + 1e-7
    w = sol.x.reshape(-1, 2) if valid else np.zeros((segments, 2))
    weights = np.column_stack([np.maximum(0, 1 - w.sum(1)), w])
    weights /= weights.sum(1, keepdims=True)
    return weights, {
        "fallback": not bool(valid),
        "status": str(sol.message),
        "loss": float(sol.fun),
    }


def lookup(cut):
    path = STORES / f"cut-{cut}.csv"
    if (
        digest(path)
        != json.loads((STORES / "history.json").read_text())["features"][path.name]
    ):
        raise ValueError("Store data mismatch")
    return pd.read_csv(path, dtype={"item": str}).set_index("item")


def calibration(panel, ids, labels, cut):
    h = panel[:, :, :cut]
    core = np.isfinite(h[0, :, :24]).all(1) & ((h[0, :, :24] > 0).sum(1) >= 6)
    keep = h[3].any(1) & ~core
    recent = h[:, keep]
    keys = ids[keep]
    a = life(recent)
    pred, aux = forecast(recent, keys, cut, labels)
    repeat, _ = fit(recent, keys, lookup)
    return (
        keep,
        np.stack([a, pred["hurdle"], repeat["mean"]], axis=2),
        bands(aux["prob"]),
    )


def combine(x, groups, weights):
    g = groups if len(weights) > 1 else np.zeros_like(groups)
    return (x * weights[g]).sum(2)


def run(timing, repeat):
    panel, ids, hashes = load_catalog()
    labels = load_labels(hashes)
    files = [
        Path(__file__),
        Path("docs/ASTRA_RISK_PROTOCOL.md"),
        STORES / "history.json",
        *[
            Path(f"scripts/astra_{s}.py")
            for s in ("timing", "catalog", "repeat", "catalog_report")
        ],
        *[p / f"{y}.npz" for p in (timing, repeat) for y in YEARS],
    ]
    meta = {
        "id": "IA-RISK-07",
        "dataset": "Iowa USD",
        "hashes": hashes,
        "calibration": CAL,
        "years": YEARS,
        "fit": "2012 to previous December",
        "test": None,
        "models": METHODS,
        "weights_order": ["life", "hurdle", "mean"],
        "seed": 42,
        "bands": [0.5, 0.9],
        "files": {p.as_posix(): digest(p) for p in files},
        "scipy": scipy.__version__,
    }
    out = (
        OUT / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    out.mkdir(exist_ok=True)
    print(out, flush=True)
    record = out / "manifest.json"
    if not record.exists():
        record.write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    parts = []
    for year in CAL:
        path = out / f"cal-{year}.npz"
        if not path.exists():
            cut = 12 * (year - 2012)
            t = time.perf_counter()
            mask, x, g = calibration(panel, ids, labels, cut)
            y = panel[0, mask, cut : cut + 12]
            if not np.isfinite(y).all() or not np.isfinite(x).all():
                raise ValueError("Invalid historical rows")
            tmp = path.with_suffix(".tmp.npz")
            np.savez_compressed(
                tmp, y=y, x=x, g=g, ids=ids[mask], seconds=time.perf_counter() - t
            )
            tmp.replace(path)
        with np.load(path) as f:
            parts.append((f["y"], f["x"], f["g"]))
        print(year, flush=True)
    y, x, g = [np.concatenate(c) for c in zip(*parts, strict=True)]
    weights = {}
    for name in METHODS[1:]:
        w, status = learn(y, x, g, 1 if name == "global_mix" else 3, name != "free_mix")
        weights[name] = {"weights": w.tolist(), **status}
    (out / "weights.json").write_text(json.dumps(weights, indent=2))
    print(weights, flush=True)
    for year in YEARS:
        t = time.perf_counter()
        with np.load(timing / f"{year}.npz") as f, np.load(repeat / f"{year}.npz") as r:
            d = dict(f)
            np.testing.assert_array_equal(d["ids"], r["ids"])
            np.testing.assert_array_equal(d["life"], r["life"])
            m = ~d["core"]
            x = np.stack([d["life"][m], d["hurdle"][m], r["mean"][m]], axis=2)
        for name, rec in weights.items():
            d[name] = d["life"].copy()
            d[name][m] = combine(x, bands(d["prob"]), np.array(rec["weights"]))
        d["seconds"] = time.perf_counter() - t
        path = out / f"{year}.npz"
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **d)
        tmp.replace(path)
    report(out, METHODS)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
