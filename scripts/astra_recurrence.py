"""Relative seasonal persistence for regular products, without item IDs."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog_data import ROOT, load_catalog
from astra_catalog_report import report
from astra_iowa_data import digest
from astra_repeat import MEAN
from astra_share import SQUARE, YEARS, budget, design

SOURCE = ROOT / "share" / "aff5fae82964330c"
NAMES = ("risk_mix", "share_mean", "tweedie", "repeat_sq", "repeat_tw", "seasonal")


def features(h):
    select, x, scale, level = design(h)
    width = min(60, h.shape[2] // 12 * 12)
    sales = h[0, :, -width:]
    relative = (sales[select] / np.nansum(sales, axis=0)).reshape(len(x), -1, 12)
    valid = (relative > 0).sum(2, keepdims=True) >= 9
    profile = np.where(
        valid,
        relative / np.maximum(1e-12, np.nanmean(relative, 2, keepdims=True)),
        np.nan,
    )
    mean = np.nanmean(profile, 1)
    median = np.nanmedian(profile, 1)
    mad = np.nanmedian(abs(profile - median[:, None, :]), 1)
    count = np.isfinite(profile).sum(1)
    freq = (profile > 1.5).sum(1) / np.maximum(1, count)
    neighbors = (np.roll(median, 1, axis=1) + np.roll(median, -1, axis=1)) / 2
    extra = np.stack(
        [median, mad, mean, freq, count, profile[:, -1] - median, neighbors], axis=2
    )
    return select, np.concatenate([x, extra.astype("float32")], axis=2), scale, level


def fit(panel, cut):
    h = panel[:, :, :cut]
    company = np.nansum(h[0], axis=0)
    rows = []
    for t in range(24, cut, 3):
        use, x, s, l = features(h[:, :, :t])
        y = h[0, use, t : t + 12]
        ok = np.isfinite(y)
        rows.append(
            (
                x[:, : y.shape[1]][ok],
                (y / company[t : t + 12] / l[:, None])[ok],
                np.broadcast_to(s[:, None], y.shape)[ok],
            )
        )
    a, b, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    del rows
    use, q, _, level = features(h)
    pred = {}
    times = {}
    for name, params in [("repeat_sq", SQUARE), ("repeat_tw", MEAN)]:
        start = time.perf_counter()
        dm = xgb.QuantileDMatrix(a, label=b, weight=w / w.mean(), nthread=2)
        model = xgb.train(params, dm, 80)
        mid = time.perf_counter()
        raw = model.inplace_predict(q.reshape(-1, q.shape[2])).reshape(-1, 12)
        pred[name] = np.maximum(0, raw) * level[:, None] * budget(company)
        times[name] = [mid - start, time.perf_counter() - mid]
    return use, pred, times


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_RECURRENCE_PROTOCOL.md"),
        Path("docs/ASTRA_SHARE_PROTOCOL.md"),
        SOURCE / "manifest.json",
        *[SOURCE / f"{year}.npz" for year in YEARS],
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "share",
                "catalog",
                "catalog_data",
                "catalog_report",
                "iowa",
                "iowa_data",
                "repeat",
                "compare",
                "report",
            )
        ],
    ]
    meta = {
        "id": "IA-RECURRENCE-15",
        "source": hashes,
        "dataset": "Iowa USD",
        "train": "2012 to previous December, quarterly from 2014",
        "validation": YEARS,
        "test": None,
        "models": NAMES,
        "features": "relative seasonal persistence, up to 5 years",
        "params": [SQUARE, MEAN],
        "rounds": 80,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
        "files": {p.as_posix(): digest(p) for p in files},
    }
    dest = (
        ROOT
        / "share"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    print(dest, flush=True)
    dest.mkdir(exist_ok=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    for year in YEARS:
        target = dest / f"{year}.npz"
        if target.exists():
            continue
        start = time.perf_counter()
        cut = 12 * (year - 2012)
        use, pred, times = fit(panel, cut)
        with np.load(SOURCE / target.name) as f:
            d = dict(f)
        np.testing.assert_array_equal(ids[use], d["ids"][d["take"]])
        np.testing.assert_array_equal(ids[panel[3, :, :cut].any(1)], d["ids"])
        for name, p in pred.items():
            if not np.isfinite(p).all():
                raise ValueError("Bad values")
            d[name] = d["risk_mix"].copy()
            d[name][d["take"]] = p
        d.update(times=json.dumps(times), seconds=time.perf_counter() - start)
        tmp = target.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **d)
        tmp.replace(target)
        print(year, flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
