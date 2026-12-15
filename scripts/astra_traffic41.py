"""CER-TRAFFIC-41: use historical customer counts matched to store weeks."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_size38 import (
    DIGEST,
    PARAM,
    PHASE,
    ROOT,
    calendar,
    cohort,
    combine,
    digest,
    panel,
    snapshot,
    starts,
)
from astra_store40 import read_shop

SOURCE = Path("data/raw/dominicks/ccount.dta")
HASH = "b55d28f83a27447f551a9d60776b4f6b4fe5ed817bc2a58f446ff838963a7086"


def daily(frame):
    day = pd.to_datetime(frame.date, format="%y%m%d", errors="coerce")
    start = pd.Timestamp("1989-09-14")
    keep = day.between(start, "1996-04-30") & frame.store.between(1, 146)
    d = frame.loc[keep].copy()
    d["day"] = day[keep]
    d["expected"] = (d.day - start).dt.days // 7
    d["usable"] = (
        (d.week == d.expected + 1) & d.custcoun.ge(0) & np.isfinite(d.custcoun)
    )
    summary = d.groupby(["expected", "store"]).agg(
        days=("day", "nunique"),
        rows=("day", "size"),
        complete=("usable", "all"),
        customers=("custcoun", "sum"),
    )
    good = summary[
        (summary.days == 7) & (summary.rows == 7) & summary.complete
    ].reset_index()
    result = np.full((399, 147), np.nan)
    result[good.expected.to_numpy(int), good.store.to_numpy(int)] = good.customers
    stats = {
        "dated_rows": len(d),
        "calendar_conflicts": int((d.week != d.expected + 1).sum()),
        "bad_rows": int((~d.usable).sum()),
        "complete": len(good),
        "excluded": len(summary) - len(good),
        "stores": int(good.store.nunique()),
    }
    return result, stats


def divide(a, b):
    return np.divide(a, b, out=np.full_like(a, np.nan, dtype=float), where=b > 0)


def indicators(code, cash, counts):
    if code.shape[1] != len(counts):
        raise ValueError("Calendar")
    seen = code[:, -26:] >= 0
    now = counts[None, -26:]
    matched = seen & np.isfinite(now)
    old = np.full_like(now, np.nan)
    if len(counts) > 52:
        lag = counts[:-52][-26:]
        old[:, -len(lag) :] = lag
    paired = matched & np.isfinite(old)
    visits = np.where(matched, now, 0)
    revenue = np.where(matched, cash[:, -26:], 0)
    control = []
    values = []
    for idx in [slice(-4, None), slice(None, -4)]:
        n = matched[:, idx].sum((1, 2))
        present = seen[:, idx].sum((1, 2))
        pairs = paired[:, idx].sum((1, 2))
        customers = visits[:, idx].sum((1, 2))
        turnover = revenue[:, idx].sum((1, 2), dtype=float)
        control.extend(
            [
                divide(n, present),
                divide(pairs, n),
                divide(n, np.full(len(n), seen[:, idx].shape[1])),
            ]
        )
        growth = divide(
            np.where(paired, now, 0)[:, idx].sum((1, 2)),
            np.where(paired, old, 0)[:, idx].sum((1, 2)),
        )
        values.append(
            np.column_stack([divide(customers, n), divide(turnover, customers), growth])
        )
    return np.column_stack(control), np.column_stack(
        [*values, divide(values[0], values[1])]
    )


def forecast(data, ids, shop, traffic, mask, months, cache, prob):
    cut = int((calendar(data.shape[-1]) < months[0]).sum())
    if calendar(cut + 1)[-1] != months[0] or len(months) != 12:
        raise ValueError("Cutoff")
    h = data[:, :, :cut]
    dates = calendar(cut)
    closed = dates.unique()[1:]

    def extract(n, valid, m):
        x, _, _, b, med, widths = snapshot(
            h[:, valid, :n], ids[valid], pd.period_range(m, periods=12, freq="M")
        )
        c, t = indicators(
            *(z[valid, max(0, n - 78) : n] for z in shop), traffic[max(0, n - 78) : n]
        )
        return x, c, t, b, med, widths

    rows = []
    for i, m in enumerate(closed):
        n = int((dates < m).sum())
        valid = np.isfinite(h[0, :, :n]).sum(1) >= 26
        if not valid.any():
            continue
        if m not in cache:
            cache[m] = extract(n, valid, m)
        x, c, t, b, med, widths = cache[m]
        for j, target in enumerate(closed[i : i + 12]):
            window = h[0, valid][:, dates == target]
            if window.shape[1] != widths[j]:
                raise ValueError("Incomplete month")
            y = window.mean(1)
            ok = (b > 0) & np.isfinite(y)
            rows.append(
                (
                    x[j, ok],
                    c[ok],
                    t[ok],
                    y[ok] / b[ok],
                    (y > 1.5 * med)[ok],
                    np.sqrt(b[ok]),
                )
            )
    x, c, t, y, event, w = [np.concatenate(v) for v in zip(*rows, strict=True)]
    q, qc, qt, b, med, widths = extract(cut, mask, months[0])
    q = q.reshape(-1, q.shape[-1])
    scale = b[:, None] * widths
    threshold = 1.5 * med[:, None] * widths
    limit = divide(threshold, scale).T.ravel()
    limit = np.nan_to_num(limit)
    out = {"threshold": threshold}
    for name, extra, test in [
        ("own", None, None),
        ("coverage", c, qc),
        ("traffic", t, qt),
    ]:
        if extra is not None:
            x = np.column_stack([x, extra])
            q = np.column_stack([q, np.tile(test, (12, 1))])

        def train(index, levels, x=x, q=q):
            wt = w[index]
            dm = xgb.DMatrix(x[index], label=y[index], weight=wt / wt.mean(), nthread=2)
            return xgb.train(
                {**PARAM, "quantile_alpha": levels}, dm, 60
            ).inplace_predict(q)

        normal = train(~event, [0.5, 0.7, 0.9])
        spike = train(event, [0.1, 0.5, 0.9])
        out[name] = (
            combine(prob.T.ravel(), normal, spike, limit)[0].reshape(12, -1).T * scale
        )
        out[name + "_p"] = prob
    return out


def run():
    if digest(SOURCE) != HASH:
        raise ValueError("Changed traffic source")
    files = [
        Path(__file__),
        Path("docs/ASTRA_TRAFFIC_PROTOCOL.md"),
        PHASE / "audit.json",
        Path("scripts/astra_store40.py"),
        Path("scripts/astra_phase36.py"),
        Path("scripts/astra_rival33.py"),
        Path("scripts/astra_plan31.py"),
    ]
    cfg = {
        "id": "CER-TRAFFIC-41",
        "source": DIGEST,
        "ccount": HASH,
        "sha": {str(f): digest(f) for f in files},
        "params": PARAM,
        "rounds": 60,
        "test": None,
        "versions": [xgb.__version__, pd.__version__, np.__version__],
    }
    dest = (
        ROOT / "traffic41" / hashlib.sha256(json.dumps(cfg).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    traffic, stats = daily(
        pd.read_stata(SOURCE, columns=["date", "week", "store", "custcoun"])
    )
    print(dest, stats, flush=True)
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps(
                {**cfg, "date": datetime.now(UTC).isoformat(), "quality": stats},
                indent=2,
            )
        )
    audit = json.loads((PHASE / "audit.json").read_text())["files"]
    data, ids = panel()
    shop = read_shop(ids)
    mask = cohort(data)
    cache = {}
    for _, months in starts():
        if len(months) != 12:
            continue
        path = dest / f"{months[0]}.npz"
        f = PHASE / path.name
        if digest(f) != audit[str(f)]:
            raise ValueError(f)
        with np.load(f) as ph:
            if not path.exists():
                now = time.perf_counter()
                out = forecast(
                    data, ids, shop, traffic, mask, months, cache, ph["own_p"]
                )
                np.testing.assert_array_equal(out["own"], ph["own"])
                if any(
                    v.shape != (194, 12) or not np.isfinite(v).all() or (v < 0).any()
                    for v in out.values()
                ):
                    raise ValueError("Invalid output")
                np.savez_compressed(
                    dest / "tmp.npz",
                    **out,
                    ids=ids[mask],
                    seconds=time.perf_counter() - now,
                )
                (dest / "tmp.npz").replace(path)
            with np.load(path) as z:
                for key in ("own", "own_p", "threshold", "ids"):
                    np.testing.assert_array_equal(z[key], ph[key])
                print(months[0], round(float(z["seconds"]), 2), flush=True)


if __name__ == "__main__":
    run()
