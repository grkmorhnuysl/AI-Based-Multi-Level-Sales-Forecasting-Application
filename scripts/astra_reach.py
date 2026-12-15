"""Decompose new-item revenue into store reach and revenue per ordering store."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from functools import lru_cache

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_adoption import (
    ROOT,
    OUT,
    YEARS,
    MEAN,
    PARAM,
    load_catalog,
    cohort,
    design,
    digest,
    report,
)

PARENT = ROOT / "adoption" / "6e336c188c8517f4"
NAMES = ("risk_mix", "adoption", "mean", "constant", "reach")


def components(h, features):
    m, x, z, _ = features
    np.testing.assert_array_equal(m, cohort(h))
    age = h.shape[-1] - (h[3, m] > 0).argmax(1)
    count = h[1, m, -12:].sum(1)
    if (count <= 0).any():
        raise ValueError("No historical stores")
    base = count / age
    unit = np.maximum(1, h[0, m, -12:].sum(1) / count)
    q = np.concatenate(
        [x, np.broadcast_to(z[:, None, :], (*x.shape[:2], z.shape[1]))], axis=2
    )
    return m, q.reshape(-1, q.shape[-1]), np.repeat(base, 12), np.repeat(unit, 12)


def learn(panel, cut, lookup, dest):
    h = panel[:, :, :cut]
    if cut < 36 or cut > panel.shape[-1]:
        raise ValueError("No complete targets")
    rows = []
    for t in range(24, cut - 11, 3):
        m, x, b, u = components(h[:, :, :t], lookup(t))
        y, n = h[:2, m, t : t + 12].reshape(2, -1)
        if not np.isfinite(y + n).all() or ((n == 0) & (y != 0)).any():
            raise ValueError("Invalid sales ledger")
        rows.append((x, b, u, y, n))
    x, b, u, y, n = [np.concatenate(a) for a in zip(*rows, strict=True)]
    mask, q, base, unit = components(h, lookup(cut))
    timings = {}

    def fit(key, params, a, target, weights):
        start = time.perf_counter()
        dm = xgb.QuantileDMatrix(
            a, label=target, weight=weights / weights.mean(), nthread=2
        )
        model = xgb.train(params, dm, 80)
        model.save_model(dest / f"{key}.ubj")
        mid = time.perf_counter()
        p = model.inplace_predict(q).clip(min=0)
        timings[key] = [mid - start, time.perf_counter() - mid]
        return p

    counts = base * fit("stores", MEAN, x, n / b, b * u)
    ok = n > 0
    amount = unit * fit("dollars", PARAM, x[ok], y[ok] / (n[ok] * u[ok]), n[ok] * u[ok])
    return (
        mask,
        (counts * unit).reshape(-1, 12),
        counts.reshape(-1, 12),
        amount.reshape(-1, 12),
        timings,
    )


def run():
    panel, ids, hashes = load_catalog()
    manifest = PARENT / "manifest.json"
    meta = json.loads(manifest.read_text())
    for f, sha in meta["files"].items():
        if digest(Path(f)) != sha:
            raise ValueError(f)
    if meta["source"] != {str(y): v for y, v in hashes.items()}:
        raise ValueError("Source changed")
    files = [manifest, Path(__file__), Path("docs/ASTRA_REACH_PROTOCOL.md")]
    for y in YEARS:
        f = PARENT / f"{y}.npz"
        if digest(f) != json.loads((PARENT / str(y) / "done.json").read_text())[str(f)]:
            raise ValueError(f)
        files.append(f)
    meta.update(
        id="IA-REACH-22",
        features="adoption, store reach and dollars per store",
        models=NAMES,
        files={str(f): digest(f) for f in files},
    )
    dest = (
        ROOT
        / "reach"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True, parents=True)
    print(dest, flush=True)
    if not (dest / "manifest.json").exists():
        meta["date"] = datetime.now(UTC).isoformat()
        (dest / "manifest.json").write_text(json.dumps(meta, indent=2))

    @lru_cache(maxsize=2)
    def stores(y):
        with np.load(OUT / f"{y}.npz") as z:
            return pd.DataFrame({k: z[k] for k in ("item", "store", "month", "units")})

    @lru_cache(maxsize=None)
    def lookup(t):
        h = panel[:, :, :t]
        labels = ids[cohort(h)]
        parts = []
        for year in range(2012 + (t - 12) // 12, 2013 + (t - 1) // 12):
            a = stores(year)
            parts.append(a.loc[a.month.between(t - 12, t - 1) & a["item"].isin(labels)])
        return design(h, ids, pd.concat(parts))

    for year in YEARS:
        path = dest / str(year)
        path.mkdir(exist_ok=True)
        done = path / "done.json"
        if done.exists():
            for f, sha in json.loads(done.read_text()).items():
                if digest(Path(f)) != sha:
                    raise ValueError(f)
            continue
        start = time.perf_counter()
        cut = (year - 2012) * 12
        mask, constant, count, amount, times = learn(panel, cut, lookup, path)
        target = dest / f"{year}.npz"
        with np.load(PARENT / target.name) as f:
            d = dict(f)
        np.testing.assert_array_equal(ids[mask], d["ids"][d["recent"]])
        for key, p in [("constant", constant), ("reach", count * amount)]:
            d[key] = d["risk_mix"].copy()
            d[key][d["recent"]] = p
        d.update(
            seconds=time.perf_counter() - start,
            times=json.dumps(times),
            count_pred=count,
            unit_pred=amount,
        )
        np.savez_compressed(target, **d)
        done.write_text(
            json.dumps({str(f): digest(f) for f in [target, *path.glob("*.ubj")]})
        )
        print(year, times, flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
