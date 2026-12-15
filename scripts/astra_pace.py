"""IA-PACE-12. Fixed-origin daily exposure and calendar-month targets."""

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
from astra_iowa import cohort
from astra_iowa_data import digest
from astra_pace_data import BASE, OUT, prepare
from astra_repeat import MEAN

SOURCE = ROOT / "timing" / "c3b21ba778e05ed3"
NAMES = ("global50", "daily50", "dailyMean", "pace", "new_only")


def daily_features(frame, cut):
    end = (BASE + pd.DateOffset(months=cut) - BASE).days
    d = frame.loc[frame.day < end]
    first = d.groupby("item").day.min()
    recent = d.loc[d.day >= end - 84].copy()
    recent["lag"] = end - recent.day
    recent["young"] = recent.lag <= 28
    recent["prior"] = recent.lag.between(29, 56)
    recent["week"] = recent.lag <= 7
    f = pd.DataFrame(index=first.index)
    f["age"] = end - first
    f["gap"] = end - d.groupby("item").day.max()
    for window, mask in [(7, recent.week), (28, recent.young), (84, recent.lag <= 84)]:
        grouped = recent.loc[mask].groupby("item")
        total = grouped.units.sum()
        f[f"volume{window}"] = total
        f[f"lines{window}"] = grouped.rows.sum()
        f[f"days{window}"] = grouped.size()
        f[f"peak{window}"] = grouped.units.max() / total.clip(lower=1)
        f[f"rate{window}"] = total / f.age.clip(upper=window)
    f = f.fillna(0)
    prev = (
        recent.loc[recent.prior]
        .groupby("item")
        .units.sum()
        .reindex(f.index, fill_value=0)
    )
    f["acceleration"] = (f.volume28 - prev) / (1 + f.volume28 + prev)
    f["last_week_share"] = f.volume7 / f.volume28.clip(lower=1)
    return f


def history(paths, panel, ids):
    frames = []
    for year, path in enumerate(paths, 2012):
        with np.load(path) as data:
            d = pd.DataFrame({k: data[k] for k in ("day", "item", "units", "rows")})
        idx = (year - 2012) * 12
        dates = (BASE + pd.to_timedelta(d.day, unit="D")).dt.month - 1
        for k, name in [(2, "units"), (3, "rows")]:
            values = (
                d.groupby(["item", dates])[name]
                .sum()
                .unstack(fill_value=0)
                .reindex(index=ids, columns=range(12), fill_value=0)
            )
            np.testing.assert_allclose(values.to_numpy(), panel[k, :, idx : idx + 12])
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def design(panel, ids, daily, t):
    known = panel[3, :, :t].any(1)
    x, s = snapshot(panel[:, known, :t])
    f = daily.loc[ids[known]].to_numpy(dtype="float32")
    full = np.concatenate(
        [x, np.broadcast_to(f[:, None, :], (*x.shape[:2], f.shape[1]))], axis=2
    )
    return known, full.astype("float32"), s, x.shape[2]


def fit(panel, ids, lookup, cut):
    h = panel[:, :, :cut]
    rows = []
    for t in range(12, cut, 3):
        mask, x, s, _ = design(h, ids, lookup(t), t)
        y = h[0, mask, t : t + 12]
        ok = np.isfinite(y)
        rows.append(
            (
                x[:, : y.shape[1]][ok],
                (y / s[:, None])[ok],
                np.broadcast_to(s[:, None], y.shape)[ok],
            )
        )
    del x
    a, b, w = [np.concatenate(z) for z in zip(*rows, strict=True)]
    del rows
    known, q, scale, width = design(h, ids, lookup(cut), cut)
    pred = {}
    times = {}
    for name, n, params in [
        ("global50", width, PARAM),
        ("daily50", q.shape[2], PARAM),
        ("dailyMean", q.shape[2], MEAN),
    ]:
        start = time.perf_counter()
        dm = xgb.QuantileDMatrix(a[:, :n], label=b, weight=w / w.mean(), nthread=2)
        model = xgb.train(params, dm, 80)
        mid = time.perf_counter()
        val = model.inplace_predict(q[:, :, :n].reshape(-1, n)).reshape(-1, 12)
        pred[name] = np.maximum(0, val) * scale[:, None]
        times[name] = [mid - start, time.perf_counter() - mid]
        del dm, model
    steady = (h[0, known, -12:] > 0).sum(1) >= 9
    pred["pace"] = np.where(
        steady[:, None], (pred["daily50"] + pred["dailyMean"]) / 2, pred["daily50"]
    )
    return known, pred, times


def run():
    panel, ids, hashes = load_catalog()
    paths = prepare(hashes)
    files = [
        Path(__file__),
        Path("docs/ASTRA_PACE_PROTOCOL.md"),
        *paths,
        *[SOURCE / f"{year}.npz" for year in YEARS],
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "pace_data",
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
    config = {
        "id": "IA-PACE-12",
        "dataset": "Iowa USD",
        "source": hashes,
        "train": "2012 through previous December",
        "validation": YEARS,
        "test": None,
        "features": "snapshot, 7/28/84 day exposure and velocity",
        "models": NAMES,
        "rounds": 80,
        "params": [PARAM, MEAN],
        "gate": 9,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
        "files": {p.as_posix(): digest(p) for p in files},
    }
    dest = (
        OUT
        / hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps({**config, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    if not all((dest / f"{year}.npz").exists() for year in YEARS):
        frame = history(paths, panel, ids)
        tables = {t: daily_features(frame, t) for t in range(12, 97, 3)}
        del frame
    for year in YEARS:
        path = dest / f"{year}.npz"
        if path.exists():
            continue
        start = time.perf_counter()
        cut = 12 * (year - 2012)
        known, pred, times = fit(panel, ids, tables.__getitem__, cut)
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
        np.testing.assert_array_equal(ids[known], d["ids"])
        np.testing.assert_array_equal(panel[0, known, :cut], d["past"])
        np.testing.assert_array_equal(panel[0, known, cut : cut + 12], d["actual"])
        np.testing.assert_array_equal(cohort(panel[0, known, :cut]), d["core"])
        np.testing.assert_array_equal(~panel[3, known, : cut - 12].any(1), d["recent"])
        pred["new_only"] = np.where(d["recent"][:, None], pred["pace"], d["risk_mix"])
        if not all(np.isfinite(v).all() and (v >= 0).all() for v in pred.values()):
            raise ValueError("Invalid prediction")
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(
            tmp,
            **d,
            **pred,
            times=json.dumps(times),
            seconds=time.perf_counter() - start,
        )
        tmp.replace(path)
        print(year, times, flush=True)
    report(dest, ("risk_mix", "life", "seasonal", *NAMES))


if __name__ == "__main__":
    run()
