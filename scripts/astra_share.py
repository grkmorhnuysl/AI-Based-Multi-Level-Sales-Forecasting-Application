"""Fixed-origin monthly company exposure and product share."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog import PARAM, YEARS, load_catalog, snapshot
from astra_catalog_data import ROOT
from astra_catalog_report import report
from astra_iowa import PARAMS
from astra_iowa_data import digest

SOURCE = ROOT / "timing" / "c3b21ba778e05ed3"
NAMES = ("amount", "share_last", "share", "share_mean")
SQUARE = {**PARAMS, "objective": "reg:squarederror"}


def budget(totals):
    n = len(totals)
    if n < 24 or not np.all(np.isfinite(totals) & (totals > 0)):
        raise ValueError("Two closed positive years required")
    dates = pd.date_range("2012-01-01", periods=n + 13, freq="MS").to_numpy(
        dtype="datetime64[D]"
    )
    weekdays = np.busday_count(dates[:-1], dates[1:])
    length = min(3, n // 12) * 12
    years = totals[-length:].reshape(-1, 12)
    days = weekdays[n - length : n].reshape(-1, 12)
    level = years.sum(1) / days.sum(1)
    profile = np.median(years / days / level[:, None], axis=0)
    growth = np.clip(years[-1].sum() / years[-2].sum() - 1, -0.2, 0.2)
    return level[-1] * profile * weekdays[n:] * (1 + growth / 2)


def design(history):
    mask = (history[0, :, -12:] > 0).sum(1) >= 9
    selected = history[:, mask]
    base, scale = snapshot(selected)
    cash = selected[0, :, -24:]
    company = np.nansum(history[0, :, -24:], axis=0)
    if (company <= 0).any():
        raise ValueError("Missing company totals")
    shares = cash / company
    level = np.nanmean(shares[:, -12:], 1)
    ratio = shares / level[:, None]
    features = [ratio[:, -12:], ratio[:, :12]]

    def add(v):
        features.append(np.broadcast_to(v[:, None], base.shape[:2]))

    for k in (1, 3, 6, 12, 24):
        add(np.nanmean(ratio[:, -k:], 1))
        add(np.nanstd(ratio[:, -k:], 1))
    for v in [
        cash,
        selected[1, :, -24:],
        selected[2, :, -24:],
        cash / np.maximum(1, selected[2, :, -24:]),
    ]:
        add(np.nansum(v[:, -12:], 1) / np.maximum(1, np.nansum(v[:, :12], 1)))
    x = np.concatenate([base, np.stack(features, axis=2)], axis=2).astype("float32")
    return mask, x, scale, level


def fit(panel, cut):
    history = panel[:, :, :cut]
    company = np.nansum(history[0], axis=0)
    rows = []
    for t in range(24, cut, 3):
        mask, x, scale, level = design(history[:, :, :t])
        y = history[0, mask, t : t + 12]
        ok = np.isfinite(y)
        rel = y / company[t : t + 12] / level[:, None]
        rows.append(
            (
                x[:, : y.shape[1]][ok],
                (y / scale[:, None])[ok],
                rel[ok],
                np.broadcast_to(scale[:, None], y.shape)[ok],
            )
        )
    a, cash, share, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    del rows
    keep, q, scale, level = design(history)
    times = {}

    def learn(name, y, params):
        start = time.perf_counter()
        dm = xgb.QuantileDMatrix(a, label=y, weight=w / w.mean(), nthread=2)
        model = xgb.train(params, dm, 80)
        mid = time.perf_counter()
        values = model.inplace_predict(q.reshape(-1, q.shape[-1])).reshape(-1, 12)
        times[name] = [mid - start, time.perf_counter() - mid]
        return np.maximum(0, values)

    amount = learn("amount", cash, PARAM) * scale[:, None]
    p = learn("share", share, PARAM) * level[:, None]
    mean = learn("share_mean", share, SQUARE) * level[:, None]
    total = budget(company)
    return (
        keep,
        {
            "amount": amount,
            "share_last": p * company[-12:],
            "share": p * total,
            "share_mean": mean * total,
        },
        times,
        total,
    )


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_SHARE_PROTOCOL.md"),
        Path("docs/ASTRA_PACE_PROTOCOL.md"),
        *[SOURCE / f"{year}.npz" for year in YEARS],
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "catalog",
                "catalog_data",
                "catalog_report",
                "iowa",
                "iowa_data",
                "compare",
                "report",
            )
        ],
    ]
    config = {
        "id": "IA-SHARE-13",
        "dataset": "Iowa USD",
        "source": hashes,
        "train": "2012 through previous December, origins from 2014",
        "validation": YEARS,
        "test": None,
        "features": "snapshot, 24-month relative shares, levels, price and reach",
        "models": NAMES,
        "rounds": 80,
        "params": [PARAM, SQUARE],
        "gate": 9,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
        "files": {p.as_posix(): digest(p) for p in files},
    }
    dest = (
        ROOT
        / "share"
        / hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps({**config, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    for year in YEARS:
        path = dest / f"{year}.npz"
        if path.exists():
            continue
        start = time.perf_counter()
        cut = 12 * (year - 2012)
        mask, pred, times, total = fit(panel, cut)
        with np.load(SOURCE / path.name) as f:
            d = {
                k: f[k]
                for k in (
                    "ids",
                    "past",
                    "actual",
                    "core",
                    "recent",
                    "risk_mix",
                    "life",
                    "seasonal",
                    "unknown",
                    "launches",
                )
            }
        known = panel[3, :, :cut].any(1)
        np.testing.assert_array_equal(ids[known], d["ids"])
        np.testing.assert_array_equal(panel[0, known, cut : cut + 12], d["actual"])
        take = mask[known]
        np.testing.assert_array_equal(ids[mask], d["ids"][take])
        for name, p in pred.items():
            d[name] = d["risk_mix"].copy()
            d[name][take] = p
            if not np.isfinite(p).all() or (p < 0).any():
                raise ValueError("Invalid prediction")
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(
            tmp,
            **d,
            seconds=time.perf_counter() - start,
            times=json.dumps(times),
            budget=total,
            take=take,
        )
        tmp.replace(path)
        print(year, times, flush=True)
    report(dest, ("risk_mix", "life", "seasonal", *NAMES))


if __name__ == "__main__":
    run()
