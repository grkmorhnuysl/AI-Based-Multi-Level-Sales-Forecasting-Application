"""One historical fixed origin. Fit separate local distributions for GBP."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_iowa_data import digest
from astra_report import metrics
from hurdle_gbp import allocate
from repeat_gbp import issue, read_sales, state

PARAM = {"seed": 42, "nthread": 2, "eta": 0.06, "reg_lambda": 5, "max_depth": 3}
GRID = (0.1, 0.3, 0.5, 0.7, 0.9)


def quantile(p, values, q):
    level = np.clip(1 - (1 - q) / np.maximum(1e-15, p), 0, 0.9)
    result = np.zeros_like(p, dtype=float)
    prev = 0.0
    for j, alpha in enumerate(GRID):
        left = 0.0 if j == 0 else values[:, :, j - 1]
        result += np.clip((level - prev) / (alpha - prev), 0, 1) * (
            values[:, :, j] - left
        )
        prev = alpha
    return result


def reconcile(p, values, reference):
    total = reference.sum(0)
    lo = np.zeros_like(total, dtype=float)
    hi = np.ones_like(lo)
    for _ in range(36):
        q = (hi + lo) * 0.5
        below = quantile(p, values, q).sum(0) < total
        lo = np.where(below, q, lo)
        hi = np.where(below, hi, q)
    return allocate(quantile(p, values, hi), reference), hi


def predict(data, scope):
    past = data[data.month.between(0, 11)]
    company = past.groupby("month").units.sum().reindex(range(12)).to_numpy(float)
    if not np.isfinite(company).all() or (company <= 0).any():
        raise ValueError("Incomplete year")
    partner = "customer" if scope == "product" else "product"
    events = past.rename(
        columns={scope + "_id": "id", partner + "_id": "partner"}
    ).dropna(subset=["id"])
    values = (
        events.groupby(["id", "month"])
        .units.sum()
        .unstack(fill_value=0)
        .reindex(columns=range(12), fill_value=0)
    )
    keys, prior = issue(events, values, company, 12, 12, scope)
    rows = []
    for origin in range(4, 12):
        features, scale = state(events, values, origin)
        valid = scale > 0
        for target in range(origin, 12):
            base = scale[valid] * company[target] / company[origin - 4 : origin].mean()
            x = np.column_stack(
                [features[valid], np.full(len(base), target - origin + 1)]
            )
            rows.append(
                (x, values.iloc[valid, target].to_numpy() / base, np.sqrt(base))
            )
    x, y, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    features, scale = state(events, values.loc[keys], 12)
    design = np.column_stack(
        [np.repeat(features, 12, axis=0), np.tile(np.arange(1, 13), len(keys))]
    )

    def train(ok, **params):
        dm = xgb.DMatrix(
            x[ok],
            label=(y[ok] > 0).astype(float)
            if params["objective"] == "binary:logistic"
            else y[ok],
            weight=w[ok] / w[ok].mean(),
            nthread=2,
        )
        return (
            xgb.train({**PARAM, **params}, dm, 75)
            .inplace_predict(design)
            .reshape(len(keys), 12)
        )

    p = train(np.ones(len(y), bool), objective="binary:logistic").astype(float)
    conditional = np.stack(
        [train(y > 0, objective="reg:quantileerror", quantile_alpha=q) for q in GRID],
        axis=2,
    )
    hist = values.loc[keys].to_numpy(float)
    correction = np.clip(
        0.8 + 0.2 * hist / np.maximum(1, hist.mean(1, keepdims=True)), 0.8, 1.5
    )
    levels = np.where(scale > 0, scale, 0.05 * hist.mean(1))
    grid = (
        np.sort(np.maximum(0, conditional), axis=2)
        * (levels[:, None] * correction)[:, :, None]
    )
    ref = prior["calendar"]
    common, q = reconcile(p, grid, ref)
    preds = {
        "calendar": ref,
        "median": allocate(quantile(p, grid, 0.5), ref),
        "common": common,
        "blend": (common + ref) / 2,
    }
    for key, v in preds.items():
        np.testing.assert_allclose(v.sum(0), ref.sum(0))
        preds[key] = v / 10000
    return keys, preds, q


def run():
    data = read_sales()
    files = [
        Path(__file__),
        Path("data/canonical/online_retail_II.csv"),
        Path("docs/ASTRA_GBP_PROTOCOL.md"),
        *[
            Path(f"scripts/{k}.py")
            for k in ("forward_gbp", "repeat_gbp", "hurdle_gbp", "astra_report")
        ],
    ]
    meta = {
        "id": "GBP-MIX-08",
        "dataset": "Online Retail II GBP",
        "files": {p.as_posix(): digest(p) for p in files},
        "train": "2009-12/2010-11",
        "validation": "2010-12/2011-11 seen",
        "test": None,
        "params": PARAM,
        "reference": "calendar",
        "grid": GRID,
        "rounds": 75,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
    }
    root = (
        Path("artifacts/evaluations/astra/gbp")
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    root.mkdir(parents=True, exist_ok=True)
    print(root, flush=True)
    if not (root / "manifest.json").exists():
        (root / "manifest.json").write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    rows = []
    for scope, n in [("product", 2403), ("customer", 395)]:
        path = root / f"{scope}.npz"
        if not path.exists():
            t = time.perf_counter()
            keys, preds, q = predict(data, scope)
            elapsed = time.perf_counter() - t
            if len(keys) != n:
                raise ValueError("Changed cohort")
            actual = (
                data.groupby([scope + "_id", "month"])
                .units.sum()
                .unstack(fill_value=0)
                .loc[keys, 12:23]
                .to_numpy()
                / 10000
            )
            tmp = path.with_suffix(".tmp.npz")
            np.savez_compressed(tmp, actual=actual, q=q, seconds=elapsed, **preds)
            tmp.replace(path)
        with np.load(path) as f:
            y = f["actual"]
            ref = f["calendar"]
            weights = (
                np.random.default_rng(42).multinomial(n, np.full(n, 1 / n), size=2000).T
            )
            for key in ["calendar", "median", "common", "blend"]:
                p = f[key]
                boot = (
                    100
                    * ((abs(p - y) - abs(ref - y)).sum(1) @ weights)
                    / (y.sum(1) @ weights)
                )
                row = {
                    "scope": scope,
                    "model": key,
                    **metrics(y, p),
                    "gain": 100 * (1 - abs(p - y).sum() / abs(ref - y).sum()),
                    "zero_points": 100 * p[y == 0].sum() / y.sum(),
                    "low": np.quantile(boot, 0.025),
                    "high": np.quantile(boot, 0.975),
                }
                for name, sl in [
                    ("h13", slice(0, 3)),
                    ("h46", slice(3, 6)),
                    ("h712", slice(6, 12)),
                ]:
                    row[name] = metrics(y[:, sl], p[:, sl])["wape"]
                rows.append(row)
    result = pd.DataFrame(rows)
    result.to_csv(root / "board.csv", index=False)
    print(result.round(3).to_string(index=False))


if __name__ == "__main__":
    run()
