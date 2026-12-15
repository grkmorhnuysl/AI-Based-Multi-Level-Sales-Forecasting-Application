"""Separate normal and SALE-heavy conditional distributions. No realized flags at issue."""

import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_cereal import (
    COMMON,
    ROOT,
    calendar,
    cohort,
    design,
    distribution,
    quantile,
    store_panel,
)
from astra_report import metrics

PARAMS = {**COMMON, "objective": "binary:logistic", "eta": 0.06, "max_depth": 3}


def predict(panel, start, cache=None):
    history = panel[:, :, calendar(panel.shape[-1]) < start]
    data, x, s, _, _ = design(history, start, {} if cache is None else cache)
    train, y, scale, flag, *_ = data
    test = x.reshape(-1, x.shape[-1])
    classifier = xgb.train(
        PARAMS, xgb.DMatrix(train, label=flag.astype(float), nthread=2), 60
    )
    p = classifier.inplace_predict(test)
    amount = s[:, None] * x[:, :, 1]
    cdfs = []
    for mask in (~flag, flag):
        w = np.sqrt(scale[mask])
        cdfs.append(distribution(train[mask], test, y[mask], w / w.mean()))

    def value(prob):
        cdf = cdfs[0] + prob * (cdfs[1] - cdfs[0])
        return amount * quantile(cdf, 0.55).reshape(amount.shape)

    return {
        "dynamic": value(p[:, None]),
        "fixed": value(flag.mean()),
        "normal": value(0),
        "heavy": value(1),
        "prior": flag.mean(),
        "prob": p.reshape(amount.shape),
    }


def run(base):
    meta = json.loads((base / "manifest.json").read_text())
    if (
        meta["files"]["astra_cereal.py"]
        != hashlib.sha256(Path("scripts/astra_cereal.py").read_bytes()).hexdigest()
    ):
        raise ValueError("Different parent code")
    signature = hashlib.sha256(
        Path(__file__).read_bytes() + base.name.encode()
    ).hexdigest()[:16]
    out = ROOT / signature
    out.mkdir(exist_ok=True)
    manifest = out / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(
                {
                    **meta,
                    "parent": base.name,
                    "id": "CER-MIX-02",
                    "date": datetime.now(UTC).isoformat(),
                    "classifier": PARAMS,
                    "mix_sha": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                },
                indent=2,
            )
        )
    raw = store_panel()
    panel = raw[:, cohort(raw)]
    rows = []
    cache = {}
    print(out, flush=True)
    for start in meta["validation"]:
        path = out / f"{start}.npz"
        if not path.exists():
            t = time.perf_counter()
            pred = predict(panel, pd.Period(start, freq="M"), cache)
            temp = path.with_suffix(".tmp.npz")
            np.savez_compressed(temp, **pred, seconds=time.perf_counter() - t)
            temp.replace(path)
        with np.load(path) as stream:
            d = dict(stream)
        with np.load(base / path.name) as stream:
            y = stream["actual"]
            mark = (stream["marked"] >= 0.25 * y) & (y > 0)
            d["middle"] = stream["middle"]
            d["peer55"] = stream["peer55"]
        valid = np.isfinite(y)
        d["oracle_only"] = np.where(mark, d["heavy"], d["normal"])
        for model in ["middle", "peer55", "fixed", "dynamic", "oracle_only"]:
            if not np.isfinite(d[model]).all():
                raise ValueError("Nonfinite prediction")
            rows.append(
                {
                    "start": start,
                    "model": model,
                    **metrics(y, d[model]),
                    "seconds": float(d["seconds"]),
                    "brier": np.mean((d["prob"][valid] - mark[valid]) ** 2),
                    "constant": np.mean((d["prior"] - mark[valid]) ** 2),
                }
            )
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "origins.csv", index=False)
    print(tab.groupby("model").mean(numeric_only=True).round(4).to_string())


if __name__ == "__main__":
    run(Path(sys.argv[1]))
