"""Freeze the study winner before fetching any 2017 ledger data."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_iowa import PARAMS, features, forecast, load
from astra_iowa_data import RAW, digest


def freeze(out):
    lock = out / "lock.json"
    if lock.exists() or (RAW / "2017.zip").exists():
        raise ValueError("Cannot issue a new blind lock after testing")
    meta = json.loads((out / "manifest.json").read_text())
    panel, ids, hashes, _ = load()
    assert json.loads(json.dumps(hashes)) == meta["hashes"]
    assert digest(Path("scripts/astra_iowa.py")) == meta["code"]
    board = pd.read_csv(out / "board.csv")
    winner = board[board.ok].sort_values(["avg", "rmse"]).iloc[0].model
    if winner != "store50":
        raise ValueError("Unexpected selection")
    pred, _ = forecast(panel, 60)
    # Independent reconstruction on the complete development ledger.
    xs, ys, ws = [], [], []
    for cut in range(12, 60, 3):
        x, s, _, _ = features(panel[:, :, :cut])
        y = panel[0, :, cut : cut + 12]
        assert np.isfinite(y).all()
        xs.append(x[:, : y.shape[1]].reshape(-1, x.shape[2]))
        ys.append((y / s[:, None]).ravel())
        ws.append(np.repeat(s, y.shape[1]))
    weights = np.concatenate(ws)
    dm = xgb.DMatrix(
        np.vstack(xs),
        label=np.concatenate(ys),
        weight=weights / weights.mean(),
        nthread=2,
    )
    model = xgb.train(
        {**PARAMS, "objective": "reg:quantileerror", "quantile_alpha": 0.5}, dm, 80
    )
    model.save_model(out / "store50.ubj")
    restored = xgb.Booster()
    restored.load_model(out / "store50.ubj")
    x, s, _, _ = features(panel)
    reproduced = s[:, None] * np.maximum(
        0, restored.inplace_predict(x.reshape(-1, x.shape[-1])).reshape(len(ids), 12)
    )
    np.testing.assert_array_equal(pred[winner], reproduced)
    np.savez_compressed(
        out / "locked.npz",
        ids=ids,
        past=panel[0],
        store50=reproduced,
        seasonal=pred["seasonal"],
    )
    files = [
        out / k for k in ["locked.npz", "store50.ubj", "manifest.json", "board.csv"]
    ]
    files.extend(
        Path("scripts") / k
        for k in [
            "astra_lock.py",
            "astra_iowa.py",
            "astra_iowa_data.py",
            "astra_compare.py",
            "astra_report.py",
            "astra_holdout.py",
        ]
    )
    files.extend(Path("docs") / k for k in ["ASTRA_SELECTION.md", "ASTRA_FOLLOWUP.md"])
    record = {
        "id": "IA-TEST-01",
        "date": datetime.now(UTC).isoformat(),
        "winner": winner,
        "start": "2017-01",
        "months": 12,
        "n": len(ids),
        "reference": "seasonal",
        "files": {p.as_posix(): digest(p) for p in files},
    }
    with lock.open("x") as f:
        json.dump(record, f, indent=2)
    print(digest(lock))


if __name__ == "__main__":
    freeze(Path(sys.argv[1]))
