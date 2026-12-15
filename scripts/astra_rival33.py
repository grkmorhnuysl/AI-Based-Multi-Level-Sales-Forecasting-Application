"""CER-RIVAL-33. Weekly store overlap and promotion exposure, fixed monthly origins."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_plan31 import (
    DIGEST,
    PARAM,
    REF,
    ROOT,
    SOURCE,
    calendar,
    cohort,
    context,
    digest,
    features,
    monthly,
    panel,
    starts,
    trailing,
)

PLAIN = ROOT / "plan31/5e1b1754d5e5acfc"


def stores(ids):
    out = np.zeros((len(ids), 399, 147), dtype=bool)
    for d in pd.read_csv(
        SOURCE, usecols=["STORE", "UPC", "WEEK", "OK"], chunksize=250000
    ):
        d = d[d.OK == 1]
        i = np.searchsorted(ids, d.UPC)
        np.testing.assert_array_equal(ids[i], d.UPC)
        out[i, d.WEEK - 1, d.STORE] = True
    return out


def unit(x):
    return x / np.maximum(1e-10, np.linalg.norm(x, axis=1, keepdims=True))


def weights(h, reach, price):
    # Pairwise standardized cross-products on weeks without own promotion.
    cash = h[0, :, -52:]
    promo = h[6, :, -52:]
    a = ((promo == 0) & np.isfinite(cash)).astype(float)
    b = np.isfinite(promo).astype(float)
    x = np.nan_to_num(np.log1p(cash)) * a
    y = np.nan_to_num(promo)
    n = a @ b.T
    sx = x @ b.T
    sy = a @ y.T
    cov = n * (x @ y.T) - sx * sy
    den = np.sqrt(
        np.maximum(0, n * ((x * x) @ b.T) - sx * sx)
        * np.maximum(0, n * (a @ (y * y).T) - sy * sy)
    )
    loss = np.divide(-cov, den, out=np.zeros_like(cov), where=(den > 1e-7) & (n >= 13))
    mix = unit(reach[:, -52:].sum(1, dtype=float))
    ratio = price[:, None] / price[None, :]
    w = (mix @ mix.T) * np.minimum(ratio, 1 / ratio) * np.maximum(0, loss) ** 2
    np.fill_diagonal(w, 0)
    return w / np.maximum(1e-10, w.sum(1, keepdims=True))


def design(h, reach):
    f, base, price = context(h)
    recent = trailing(h, 26)
    cash = recent[0]
    median = np.median(cash, axis=1)
    event = cash > 1.5 * median[:, None]
    summary = np.column_stack(
        [
            recent[6].mean(1),
            recent[6, :, -4:].mean(1),
            event.mean(1),
            np.where(event.any(1), event[:, ::-1].argmax(1), 26),
            (cash * event).sum(1) / np.maximum(event.sum(1), 1) / np.maximum(base, 1),
            cash[:, -4:].mean(1) / np.maximum(base, 1),
        ]
    )
    w = weights(h, reach, price)
    local = np.column_stack([f, summary])
    peer = np.column_stack([w.max(1), w @ summary])
    return local, peer, base, median


def inputs(h, reach, cache):
    dates = calendar(h.shape[-1])
    months = dates.unique()[1:]
    rows = []
    for i, m in enumerate(months):
        cut = int((dates < m).sum())
        valid = np.isfinite(h[0, :, :cut]).sum(1) >= 26
        if not valid.any():
            continue
        if m not in cache:
            cache[m] = design(h[:, valid, :cut], reach[valid, :cut])
        local, peer, b, med = cache[m]
        for j, t in enumerate(months[i : i + 12]):
            period = h[0, valid][:, dates == t]
            y = period.mean(1)
            ok = (b > 0) & np.isfinite(y)
            x = features(local, j, t, period.shape[1])
            rows.append(
                (x[ok], peer[ok], y[ok] / b[ok], (y > 1.5 * med)[ok], np.sqrt(b[ok]))
            )
    return [np.concatenate(v) for v in zip(*rows, strict=True)]


def combine(p, normal, spike, limit):
    normal = np.minimum(np.sort(normal, axis=1), limit[:, None])
    spike = np.maximum(np.sort(spike, axis=1), limit[:, None])

    def interpolate(grid, q, levels):
        a, b, c = levels
        return (
            grid[:, 0]
            + np.clip((q - a) / (b - a), 0, 1) * (grid[:, 1] - grid[:, 0])
            + np.clip((q - b) / (c - b), 0, 1) * (grid[:, 2] - grid[:, 1])
        )

    low = interpolate(normal, 0.55 / np.maximum(1 - p, 1e-8), (0.5, 0.7, 0.9))
    high = interpolate(spike, 1 - 0.45 / np.maximum(p, 1e-8), (0.1, 0.5, 0.9))
    return np.where(p <= 0.45, low, high), spike[:, 1]


def fit(x, y, event, w, q, limit):
    def train(keep, target, params):
        wt = w[keep]
        train = xgb.DMatrix(
            x[keep], label=target[keep], weight=wt / wt.mean(), nthread=2
        )
        return xgb.train(params, train, 60).inplace_predict(q)

    all_rows = np.ones(len(y), bool)
    logistic = {k: v for k, v in PARAM.items() if k != "quantile_alpha"}
    logistic["objective"] = "binary:logistic"
    p = train(all_rows, event.astype(float), logistic)
    normal = train(~event, y, {**PARAM, "quantile_alpha": [0.5, 0.7, 0.9]})
    spike = train(event, y, {**PARAM, "quantile_alpha": [0.1, 0.5, 0.9]})
    decision, size = combine(p, normal, spike, limit)
    return decision, p, size


def forecast(data, reach, mask, months, cache):
    cut = int((calendar(data.shape[-1]) < months[0]).sum())
    h = data[:, :, :cut]
    r = reach[:, :cut]
    if calendar(cut + 1)[-1] != months[0] or len(months) != 12:
        raise ValueError("Incomplete history or horizon")
    x, a, y, e, w = inputs(h, r, cache)
    valid = np.isfinite(h[0]).sum(1) >= 26
    if (mask & ~valid).any():
        raise ValueError("Invalid cohort")
    f, peer, b, med = design(h[:, valid], r[valid])
    keep = mask[valid]
    widths = np.array(
        [len(pd.date_range(t.start_time, t.end_time, freq="W-WED")) for t in months]
    )
    query = np.vstack(
        [features(f[keep], j, t, widths[j]) for j, t in enumerate(months)]
    )
    scale = b[keep, None] * widths
    threshold = 1.5 * med[keep, None] * widths
    limit = np.divide(
        threshold, scale, out=np.zeros_like(scale), where=scale > 0
    ).T.ravel()
    out = {"threshold": threshold}

    def shape(z):
        return z.reshape(12, -1).T

    for name in ("local", "rival"):
        if name == "rival":
            x = np.column_stack([x, a])
            query = np.column_stack([query, np.tile(peer[keep], (12, 1))])
            dm = xgb.DMatrix(x, label=y, weight=w / w.mean(), nthread=2)
            out["direct"] = (
                shape(xgb.train(PARAM, dm, 60).inplace_predict(query)) * scale
            )
        v, p, size = fit(x, y, e, w, query, limit)
        out[name] = shape(v) * scale
        out[name + "_p"] = shape(p)
        out[name + "_size"] = shape(size) * scale
    return out


def run():
    files = [
        Path(__file__),
        Path("docs/ASTRA_RIVAL_PROTOCOL.md"),
        PLAIN / "manifest.json",
        *[
            Path("scripts") / s
            for s in (
                "astra_plan31.py",
                "cereal_signals.py",
                "cereal_stores.py",
                "cereal_pace.py",
                "cereal_stability.py",
            )
        ],
    ]
    cfg = {
        "id": "CER-RIVAL-33",
        "source": DIGEST,
        "sha": {str(f): digest(f) for f in files},
        "params": PARAM,
        "rounds": 60,
        "test": None,
        "versions": [xgb.__version__, pd.__version__, np.__version__],
    }
    dest = ROOT / "rival33" / hashlib.sha256(json.dumps(cfg).encode()).hexdigest()[:16]
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps({**cfg, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    data, ids = panel()
    reach = stores(ids)
    mask = cohort(data)
    cache = {}
    for group, months in starts():
        if len(months) != 12:
            continue
        path = dest / f"{months[0]}.npz"
        y, _ = monthly(data[0, mask], months)
        if not path.exists():
            now = time.perf_counter()
            out = forecast(data, reach, mask, months, cache)
            if any(
                z.shape != y.shape or not np.isfinite(z).all() or (z < 0).any()
                for z in out.values()
            ):
                raise ValueError("Invalid forecast")
            np.savez_compressed(
                dest / "tmp.npz",
                **out,
                seconds=time.perf_counter() - now,
                ids=ids[mask],
                actual=y,
            )
            (dest / "tmp.npz").replace(path)
        with (
            np.load(path) as z,
            np.load(REF / path.name) as ref,
            np.load(PLAIN / path.name) as plain,
        ):
            np.testing.assert_array_equal(z["ids"], plain["ids"])
            np.testing.assert_array_equal(z["actual"], y)
            np.testing.assert_allclose(y, ref["actual"], atol=1e-6)
            print(months[0], round(float(z["seconds"]), 2), flush=True)


if __name__ == "__main__":
    run()
