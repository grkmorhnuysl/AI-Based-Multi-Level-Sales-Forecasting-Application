"""IA-REPEAT-05. Recurrent-store features at closed historical cutoffs."""

import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog import PARAM, YEARS, load_catalog, snapshot
from astra_catalog_report import report
from astra_iowa import PARAMS
from astra_iowa_data import digest
from astra_store_history import OUT

MEAN = {**PARAMS, "objective": "reg:tweedie", "tweedie_variance_power": 1.5}
NAMES = ("life", "repeat", "mean", "blend")


def design(h, ids, lookup):
    x, s = snapshot(h)
    t = lookup(h.shape[-1]).reindex(ids, fill_value=0).to_numpy(float)
    return np.concatenate(
        [x, np.broadcast_to(t[:, None, :], (*x.shape[:2], t.shape[1]))], axis=2
    ), s


def fit(history, ids, lookup):
    rows = []
    for i in range(12, history.shape[-1], 3):
        seen = history[3, :, :i].any(1)
        if not seen.any():
            continue
        x, s = design(history[:, seen, :i], ids[seen], lookup)
        y = history[0, seen, i : i + 12]
        ok = np.isfinite(y)
        rows.append(
            (
                x[:, : y.shape[1]][ok].astype("float32"),
                (y / s[:, None])[ok],
                np.broadcast_to(s[:, None], y.shape)[ok],
            )
        )
    x, y, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    del rows
    dm = xgb.QuantileDMatrix(x, label=y, weight=w / w.mean(), nthread=2)
    del x
    query, s = design(history, ids, lookup)
    preds = {}
    costs = {}
    for name, param in [("repeat", PARAM), ("mean", MEAN)]:
        t = time.perf_counter()
        model = xgb.train(param, dm, 80)
        fitted = time.perf_counter()
        f = model.inplace_predict(query.reshape(-1, query.shape[2]))
        preds[name] = np.maximum(0, f.reshape(len(s), 12)) * s[:, None]
        costs[name] = [fitted - t, time.perf_counter() - fitted]
    preds["blend"] = (preds["repeat"] + preds["mean"]) / 2
    return preds, costs


def run(parent):
    panel, ids, hashes = load_catalog()
    hist = json.loads((OUT / "history.json").read_text())
    if hist["code"] != digest(Path("scripts/astra_store_history.py")):
        raise ValueError("Rebuild history")

    def lookup(cut):
        path = OUT / f"cut-{cut}.csv"
        if digest(path) != hist["features"][path.name]:
            raise ValueError("Feature digest mismatch")
        return pd.read_csv(path, dtype={"item": str}).set_index("item")

    files = [
        Path(__file__),
        Path("scripts/astra_catalog.py"),
        Path("docs/ASTRA_STORE_PROTOCOL.md"),
        OUT / "history.json",
        parent / "manifest.json",
        *[parent / f"{y}.npz" for y in YEARS],
    ]
    meta = {
        "id": "IA-REPEAT-05",
        "dataset": "Iowa USD",
        "sources": hashes,
        "years": YEARS,
        "train": "2012 to prior December",
        "test": None,
        "reference": "life",
        "rounds": 80,
        "params": [PARAM, MEAN],
        "files": {p.as_posix(): digest(p) for p in files},
        "versions": [np.__version__, pd.__version__, xgb.__version__],
    }
    out = (
        OUT / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    out.mkdir(parents=True, exist_ok=True)
    record = out / "manifest.json"
    if not record.exists():
        record.write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    print(out, flush=True)
    for year in YEARS:
        path = out / f"{year}.npz"
        if path.exists():
            continue
        cut = (year - 2012) * 12
        with np.load(parent / path.name) as f:
            d = dict(f)
        known = panel[3, :, :cut].any(1)
        np.testing.assert_array_equal(ids[known], d["ids"])
        extra = ~d["core"]
        t = time.perf_counter()
        pred, costs = fit(panel[:, known, :cut][:, extra], d["ids"][extra], lookup)
        for key, value in pred.items():
            if not np.isfinite(value).all() or (value < 0).any():
                raise ValueError("Bad prediction")
            d[key] = d["life"].copy()
            d[key][extra] = value
        d.update(seconds=time.perf_counter() - t, timing=json.dumps(costs))
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **d)
        tmp.replace(path)
        print(year, d["seconds"], flush=True)
    report(out, NAMES)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
