"""CER-PHASE-36. Only the probability component changes relative to local."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_rival33 import (
    DIGEST,
    PARAM,
    ROOT,
    calendar,
    cohort,
    combine,
    design,
    digest,
    features,
    monthly,
    panel,
    starts,
)

PREV = ROOT / "rival33/2e903861a9c8b539"
PERIODS = (4, 6, 8, 13, 26, 52)


def siblings(a, ids):
    _, index = np.unique(ids // 100000, return_inverse=True)
    good = np.isfinite(a)
    total = np.zeros((index.max() + 1, a.shape[1]))
    count = np.zeros_like(total)
    clean = np.nan_to_num(a)
    np.add.at(total, index, clean)
    np.add.at(count, index, good)
    n = count[index] - good
    return np.divide(total[index] - clean, n, out=np.full(a.shape, np.nan), where=n > 0)


def phases(h, ids, med, widths):
    sale = h[6, :, -104:]
    cash = h[0, :, -104:]
    spikes = np.where(np.isfinite(cash), cash > 1.5 * med[:, None], np.nan)
    series = np.stack([sale, spikes, siblings(sale, ids)])
    ok = np.isfinite(series)
    clean = np.nan_to_num(series)
    offsets = np.arange(-sale.shape[1], 0)
    horizon = np.arange(sum(widths))
    chunks = []
    for p in PERIODS:
        groups = (offsets[:, None] % p == np.arange(p)).astype(float)
        count = ok.astype(float) @ groups
        mean = np.divide(
            clean @ groups, count, out=np.full_like(count, np.nan), where=count > 0
        )
        weeks = mean[:, :, horizon % p]
        cuts = np.cumsum(widths)[:-1]
        chunks.append(
            np.stack(
                [
                    np.stack([v.mean(2), v.max(2)], axis=2)
                    for v in np.split(weeks, cuts, axis=2)
                ]
            )
        )
    z = np.concatenate(chunks, axis=-1)
    return z[:, :2].transpose(0, 2, 1, 3).reshape(len(widths), len(ids), -1), z[:, 2]


def snapshot(h, ids, months):
    # Local component of experiment 33. No competitor weights are used.
    f, _, b, med = design(h, np.zeros((len(ids), 1, 1)))
    widths = [
        len(pd.date_range(t.start_time, t.end_time, freq="W-WED")) for t in months
    ]
    own, group = phases(h, ids, med, widths)
    x = np.stack([features(f, j, t, widths[j]) for j, t in enumerate(months)])
    return x, own, group, b, med, np.array(widths)


def forecast(data, ids, mask, months, cache):
    dates = calendar(data.shape[-1])
    cut = int((dates < months[0]).sum())
    h = data[:, :, :cut]
    if calendar(cut + 1)[-1] != months[0] or len(months) != 12:
        raise ValueError("Cutoff or horizon")
    dates = dates[:cut]
    closed = dates.unique()[1:]
    rows = []
    for i, m in enumerate(closed):
        n = int((dates < m).sum())
        valid = np.isfinite(h[0, :, :n]).sum(1) >= 26
        if not valid.any():
            continue
        if m not in cache:
            cache[m] = snapshot(
                h[:, valid, :n], ids[valid], pd.period_range(m, periods=12, freq="M")
            )
        x, a, g, b, med, widths = cache[m]
        for j, t in enumerate(closed[i : i + 12]):
            window = h[0, valid][:, dates == t]
            if window.shape[1] != widths[j]:
                raise ValueError("Incomplete target")
            y = window.mean(1)
            ok = (b > 0) & np.isfinite(y)
            rows.append(
                (
                    x[j, ok],
                    a[j, ok],
                    g[j, ok],
                    y[ok] / b[ok],
                    (y > 1.5 * med)[ok],
                    np.sqrt(b[ok]),
                )
            )
    x, a, g, y, event, w = [np.concatenate(col) for col in zip(*rows, strict=True)]
    valid = np.isfinite(h[0]).sum(1) >= 26
    if (mask & ~valid).any():
        raise ValueError("History")
    q, qa, qg, b, med, widths = snapshot(h[:, valid], ids[valid], months)
    keep = mask[valid]
    q, qa, qg = [z[:, keep].reshape(-1, z.shape[-1]) for z in (q, qa, qg)]
    scale = b[keep, None] * widths
    limit = 1.5 * med[keep, None] * widths
    ratio = np.divide(limit, scale, out=np.zeros_like(scale), where=scale > 0).T.ravel()

    def model(z, values, weight, params, query):
        dm = xgb.DMatrix(z, label=values, weight=weight / weight.mean(), nthread=2)
        return xgb.train(params, dm, 60).inplace_predict(query)

    normal = model(
        x[~event], y[~event], w[~event], {**PARAM, "quantile_alpha": [0.5, 0.7, 0.9]}, q
    )
    spike = model(
        x[event], y[event], w[event], {**PARAM, "quantile_alpha": [0.1, 0.5, 0.9]}, q
    )
    params = {k: v for k, v in PARAM.items() if k != "quantile_alpha"}
    params["objective"] = "binary:logistic"
    out = {"threshold": limit}
    for name, extra, test in [("local", None, None), ("own", a, qa), ("family", g, qg)]:
        if extra is not None:
            x = np.column_stack([x, extra])
            q = np.column_stack([q, test])
        p = model(x, event.astype(float), w, params, q)
        out[name + "_p"] = p.reshape(12, -1).T
        out[name] = combine(p, normal, spike, ratio)[0].reshape(12, -1).T * scale
    return out


def run():
    files = [
        Path(__file__),
        Path("docs/ASTRA_PHASE36_PROTOCOL.md"),
        PREV / "manifest.json",
        Path("scripts/astra_rival33.py"),
        Path("scripts/astra_plan31.py"),
    ]
    cfg = {
        "id": "CER-PHASE-36",
        "source": DIGEST,
        "sha": {str(f): digest(f) for f in files},
        "params": PARAM,
        "rounds": 60,
        "periods": PERIODS,
        "test": None,
        "versions": [xgb.__version__, pd.__version__, np.__version__],
    }
    dest = ROOT / "phase36" / hashlib.sha256(json.dumps(cfg).encode()).hexdigest()[:16]
    dest.mkdir(exist_ok=True, parents=True)
    print(dest, flush=True)
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps({**cfg, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    data, ids = panel()
    mask = cohort(data)
    cache = {}
    for _, months in starts():
        if len(months) != 12:
            continue
        path = dest / f"{months[0]}.npz"
        if not path.exists():
            start = time.perf_counter()
            out = forecast(data, ids, mask, months, cache)
            if any(
                z.shape != (194, 12) or not np.isfinite(z).all() or (z < 0).any()
                for z in out.values()
            ):
                raise ValueError("Invalid forecast")
            np.savez_compressed(
                dest / "tmp.npz",
                **out,
                ids=ids[mask],
                seconds=time.perf_counter() - start,
            )
            (dest / "tmp.npz").replace(path)
        with np.load(path) as z, np.load(PREV / path.name) as prev:
            for key in ("local", "local_p", "threshold", "ids"):
                np.testing.assert_array_equal(z[key], prev[key])
            np.testing.assert_array_equal(
                monthly(data[0, mask], months)[0], prev["actual"]
            )
            print(months[0], round(float(z["seconds"]), 2), flush=True)


if __name__ == "__main__":
    run()
