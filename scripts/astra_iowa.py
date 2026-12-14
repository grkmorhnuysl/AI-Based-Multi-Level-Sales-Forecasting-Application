"""IA-REV-01. Isolated wholesale ledger, strictly limited to 2012-2016."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_iowa_data import OUT, YEARS, digest

PARAMS = {
    "seed": 42,
    "max_depth": 4,
    "eta": 0.07,
    "nthread": 2,
    "tree_method": "hist",
    "min_child_weight": 30,
}
DATES = pd.period_range("2012-01", periods=60, freq="M")


def cohort(cash):
    past = cash[:, :24]
    return np.isfinite(past).all(1) & ((past > 0).sum(1) >= 6)


def load():
    parts = []
    hashes = {}
    for year in YEARS:
        path = OUT / f"{year}.csv"
        meta = json.loads(path.with_suffix(".json").read_text())
        if digest(path) != meta["output_sha256"] or len(meta["days_by_month"]) != 12:
            raise ValueError("Invalid development file")
        hashes[year] = [meta["source_sha256"], meta["output_sha256"]]
        parts.append(pd.read_csv(path, dtype={"item": str}))
    table = pd.concat(parts).set_index(["item", "month"])
    if set(table.index.get_level_values(1)) != set(DATES.astype(str)):
        raise ValueError("Ledger month mismatch")
    data = table.unstack(fill_value=0)
    panel = np.stack([data[k].to_numpy(float) for k in ["cash", "stores", "units"]])
    keep = cohort(panel[0])
    return (
        panel[:, keep],
        data.index[keep].to_numpy(str),
        hashes,
        np.nansum(panel[0], axis=0),
    )


def features(h):
    end = h.shape[-1]
    cash, stores, units = h[:, :, -12:]
    observed = np.isfinite(cash)
    mean = np.nansum(cash, 1) / np.maximum(1, observed.sum(1))
    cash = np.where(observed, cash, mean[:, None])
    scale = np.maximum(1, mean)
    z = cash / scale[:, None]
    active = cash > 0
    local = [
        np.log(scale),
        active.mean(1),
        observed.mean(1),
        np.median(z, 1),
        z.std(1),
        z.max(1),
        z[:, -1],
        z[:, -3:].mean(1),
        z[:, -6:].mean(1),
        np.where(active.any(1), active[:, ::-1].argmax(1), 12),
    ]
    extra = []
    for field in [
        stores,
        units,
        cash / np.maximum(stores, 1),
        cash / np.maximum(units, 1),
    ]:
        avg = field.mean(1)
        norm = field / np.maximum(1, avg[:, None])
        extra.extend(
            [
                np.log1p(np.maximum(0, avg)),
                norm[:, -1],
                norm[:, -3:].mean(1),
                norm[:, -6:].mean(1),
                norm.std(1),
            ]
        )
    index = cash.sum(0) / max(1, cash.sum() / 12)
    recent = 0.5 * (mean + cash[:, -3:].mean(1))
    blocks = []
    for j in range(12):
        target = DATES[0] + end + j
        days = np.busday_count(target.start_time.date(), (target + 1).start_time.date())
        blocks.append(
            np.column_stack(
                [
                    *local,
                    z[:, j],
                    np.tile([j, target.month, days, index[j]], (len(cash), 1)),
                    *extra,
                ]
            )
        )
    return np.stack(blocks, axis=1), scale, cash, recent[:, None] * index


def forecast(panel, end):
    h = panel[:, :, :end]
    rows = []
    for i in range(12, end, 3):
        x, scale, _, _ = features(h[:, :, :i])
        y = h[0, :, i : i + 12]
        valid = np.isfinite(y)
        rows.append(
            (
                x[:, : y.shape[1]][valid],
                (y / scale[:, None])[valid],
                np.broadcast_to(scale[:, None], y.shape)[valid],
            )
        )
    train, y, w = [np.concatenate(col) for col in zip(*rows, strict=True)]
    x, scale, cash, trend = features(h)
    pred = {
        "seasonal": cash,
        "median": np.repeat(np.median(cash, 1)[:, None], 12, axis=1),
        "trend": np.maximum(0, trend),
    }
    timing = {}
    for name in ["cash50", "store50", "tweedie"]:
        start = time.perf_counter()
        width = 15 if name == "cash50" else x.shape[2]
        params = PARAMS.copy()
        if name == "tweedie":
            params.update(objective="reg:tweedie", tweedie_variance_power=1.5)
        else:
            params.update(objective="reg:quantileerror", quantile_alpha=0.5)
        dm = xgb.DMatrix(
            train[:, :width],
            label=np.maximum(0, y) if name == "tweedie" else y,
            weight=w / w.mean(),
            nthread=2,
        )
        model = xgb.train(params, dm, 80)
        fitted = time.perf_counter()
        factor = model.inplace_predict(x[:, :, :width].reshape(-1, width))
        pred[name] = scale[:, None] * np.maximum(0, factor.reshape(cash.shape))
        timing[name] = [fitted - start, time.perf_counter() - fitted]
    pred["blend"] = (pred["store50"] + pred["tweedie"]) / 2
    return pred, timing


def run():
    panel, ids, hashes, totals = load()
    config = {
        "id": "IA-REV-01",
        "dataset": "Iowa wholesale USD",
        "hashes": hashes,
        "params": PARAMS,
        "code": digest(Path(__file__)),
        "cohort": hashlib.sha256(ids.tobytes()).hexdigest(),
        "n": len(ids),
        "train": "2012-01 to previous month",
        "validation": list(DATES[24:49].astype(str)),
        "test": "sealed, not loaded",
        "reference": "seasonal",
        "versions": [pd.__version__, np.__version__, xgb.__version__],
        "features": "features() in astra_iowa.py",
        "rounds": 80,
        "tweedie_power": 1.5,
    }
    out = (
        OUT
        / hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16]
    )
    out.mkdir(exist_ok=True)
    print(out, len(ids), flush=True)
    manifest = out / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps({**config, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    for end in range(24, 49):
        path = out / f"{DATES[end]}.npz"
        if path.exists():
            with np.load(path) as d:
                for k in d.files:
                    d[k]
            continue
        pred, timing = forecast(panel, end)
        if any(
            p.shape != (len(ids), 12) or not np.isfinite(p).all() for p in pred.values()
        ):
            raise ValueError("Invalid predictions")
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(
            tmp,
            **pred,
            timing=json.dumps(timing),
            ids=ids,
            past=panel[0, :, :end],
            actual=panel[0, :, end : end + 12],
            total=totals[end : end + 12],
        )
        tmp.replace(path)
        print(DATES[end], flush=True)


if __name__ == "__main__":
    run()
