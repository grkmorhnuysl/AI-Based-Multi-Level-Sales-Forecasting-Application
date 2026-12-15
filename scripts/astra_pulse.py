"""Store purchase shocks as additional features for fixed-origin product shares."""

import hashlib
import json
import time
from datetime import datetime, UTC
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_pulse_data import BASE, digest, load_catalog
from astra_recurrence_check import SOURCE, MEAN, YEARS, features, budget
from astra_catalog_report import report

NAMES = ("repeat_tw", "risk_mix", "state", "pulse")


def design(history, signals):
    use, x, w, level = features(history)
    end = history.shape[-1] - 12
    if end < 12 or signals.shape[1] < end:
        raise ValueError("Missing monthly history")
    recent = signals[use, :end]
    last = recent[:, -12:]
    lag = np.full_like(last, np.nan)
    lag[:, 1:] = last[:, :-1]
    if end > 12:
        lag[:, 0] = recent[:, -13]
    v = np.concatenate([last[:, -1], last[:, -3:].mean(1)], axis=1)
    state = np.broadcast_to(v[:, None, :], (*last.shape[:2], v.shape[1]))
    return use, np.concatenate([x, state, last, lag], axis=2), w, level, x.shape[-1]


def learn(panel, signals, cut, folder):
    h = panel[:, :, :cut]
    if cut < 27 or cut > panel.shape[-1]:
        raise ValueError("Invalid cutoff")
    rows = []
    for t in range(24, cut, 3):
        present = h[3, :, :t].any(1)
        m, x, w, prior_level, _ = design(h[:, present, :t], signals[present, : t - 12])
        future = h[0, :, t : t + 12]
        y = future[present][m]
        i, j = np.where(np.isfinite(y))
        rows.append(
            (x[i, j], y[i, j] / np.nansum(future, axis=0)[j] / prior_level[i], w[i])
        )
    a, b, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    del rows
    use, q, _, level, width = design(h, signals[:, : cut - 12])
    totals = budget(np.nansum(h[0], axis=0))
    result = {}
    times = {}
    for name, k in (("repeat_tw", width), ("state", width + 8), ("pulse", q.shape[-1])):
        start = time.perf_counter()
        dm = xgb.QuantileDMatrix(
            np.ascontiguousarray(a[:, :k]), label=b, weight=w / w.mean(), nthread=2
        )
        model = xgb.train(MEAN, dm, 80)
        model.save_model(folder / f"{name}.ubj")
        mid = time.perf_counter()
        raw = model.inplace_predict(
            np.ascontiguousarray(q[:, :, :k]).reshape(-1, k)
        ).reshape(-1, 12)
        result[name] = raw * level[:, None] * totals
        times[name] = [mid - start, time.perf_counter() - mid]
        del dm, model
    return use, result, times


def run():
    panel, ids, hashes = load_catalog()
    cache = BASE / "signals.json"
    for file, sha in json.loads(cache.read_text()).items():
        if digest(Path(file)) != sha:
            raise ValueError(file)
    with np.load(BASE / "signals.npz") as z:
        np.testing.assert_array_equal(z["ids"], ids)
        signals = z["data"]
    files = [
        Path(__file__),
        cache,
        SOURCE / "manifest.json",
        *[SOURCE / f"{y}.npz" for y in YEARS],
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "recurrence_check",
                "recurrence",
                "share",
                "catalog",
                "catalog_data",
                "catalog_report",
                "iowa",
                "iowa_data",
                "store_history",
                "report",
                "compare",
                "repeat",
            )
        ],
    ]
    meta = dict(
        id="IA-PULSE-23",
        dataset="Iowa USD",
        source=hashes,
        params=MEAN,
        rounds=80,
        models=NAMES,
        features="recurrence plus monthly store pulse",
        train="2012 to prior December, closed monthly labels",
        validation=YEARS,
        test=None,
        versions=[np.__version__, pd.__version__, xgb.__version__],
        files={str(f): digest(f) for f in files},
    )
    dest = (
        BASE
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    for year in YEARS:
        folder = dest / str(year)
        folder.mkdir(exist_ok=True)
        target = dest / f"{year}.npz"
        done = folder / "done.json"
        if done.exists():
            for file, sha in json.loads(done.read_text()).items():
                if digest(Path(file)) != sha:
                    raise ValueError(file)
            continue
        t = time.perf_counter()
        cut = (year - 2012) * 12
        known = panel[3, :, :cut].any(1)
        take, pred, times = learn(
            panel[:, known, :cut], signals[known, : cut - 12], cut, folder
        )
        with np.load(SOURCE / target.name) as z:
            d = {
                k: z[k]
                for k in (
                    "ids",
                    "actual",
                    "past",
                    "recent",
                    "core",
                    "unknown",
                    "launches",
                    "risk_mix",
                )
            }
            np.testing.assert_array_equal(ids[known], d["ids"])
            np.testing.assert_array_equal(take, z["take"])
            np.testing.assert_allclose(
                d["actual"], panel[0, known, cut : cut + 12], atol=1e-6
            )
            for key, v in pred.items():
                if not np.isfinite(v).all():
                    raise ValueError("Nonfinite prediction")
                d[key] = d["risk_mix"].copy()
                d[key][take] = v
            np.testing.assert_allclose(d["repeat_tw"], z["repeat_tw"], rtol=1e-6)
        np.savez_compressed(
            target, **d, seconds=time.perf_counter() - t, times=json.dumps(times)
        )
        done.write_text(
            json.dumps({str(f): digest(f) for f in [target, *folder.glob("*.ubj")]})
        )
        print(year, times, flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
