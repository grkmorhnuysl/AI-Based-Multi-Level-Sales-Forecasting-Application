"""CER-PLAN-31. Ex-post diagnostics are kept out of the forecasting API."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from cereal_benchmark import DIGEST, SOURCE
from cereal_signals import signals
from cereal_stability import starts
from cereal_stores import calendar, cohort, monthly, trailing

ROOT = Path("artifacts/evaluations/astra")
REF = ROOT / "d11003f6388fed78"
PARAM = {
    "seed": 42,
    "nthread": 2,
    "tree_method": "hist",
    "objective": "reg:quantileerror",
    "quantile_alpha": 0.55,
    "max_depth": 3,
    "eta": 0.06,
    "min_child_weight": 40,
}


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def panel():
    if digest(SOURCE) != DIGEST:
        raise ValueError("Source changed")
    parts = []
    for d in pd.read_csv(
        SOURCE,
        chunksize=250000,
        usecols=["WEEK", "UPC", "STORE", "PRICE", "MOVE", "QTY", "OK", "SALE"],
    ):
        d = d[d.OK == 1].copy()
        d["price"] = d.PRICE / d.QTY
        d["cash"] = d.price * d.MOVE
        d["sale"] = d.SALE.notna()
        d["promo"] = d.cash.where(d.sale, 0)
        d["active"] = d.cash > 0
        d["regular"] = d.active & ~d.sale
        if not np.isfinite(d.cash).all() or (d.cash < 0).any():
            raise ValueError("Invalid sales")
        parts.append(
            d[
                [
                    "UPC",
                    "WEEK",
                    "cash",
                    "promo",
                    "STORE",
                    "MOVE",
                    "active",
                    "regular",
                    "sale",
                    "price",
                ]
            ]
        )
    raw = pd.concat(parts, ignore_index=True)
    if raw.duplicated(["UPC", "STORE", "WEEK"]).any():
        raise ValueError("Duplicate record")
    tab = raw.groupby(["UPC", "WEEK"]).agg(
        {
            "cash": "sum",
            "promo": "sum",
            "STORE": "size",
            "MOVE": "sum",
            "active": "sum",
            "regular": "sum",
            "sale": "mean",
            "price": "median",
        }
    )
    return np.stack(
        [tab[c].unstack().reindex(columns=range(1, 400)).to_numpy(float) for c in tab]
    ), tab.index.levels[0].to_numpy()


def context(h):
    f, base = signals(h[:6])
    price = np.maximum(0.01, np.median(trailing(h, 26)[7], axis=1))
    return f, base, price


def block(plan, price):
    promo, cost = plan
    return np.column_stack(
        [promo.mean(1), promo.max(1), cost.mean(1) / price, cost.min(1) / price]
    )


def features(f, j, m, width):
    phase = m.month * np.pi / 6
    return np.column_stack(
        [f, np.tile([j, width, np.cos(phase), np.sin(phase)], (len(f), 1))]
    )


def training(h, cache):
    dates = calendar(h.shape[-1])
    months = dates.unique()[1:]
    rows = []
    for i, m in enumerate(months):
        before = h[:, :, dates < m]
        valid = np.isfinite(before[0]).sum(1) >= 26
        if not valid.any():
            continue
        if m not in cache:
            cache[m] = context(before[:, valid])
        f, b, p = cache[m]
        for j, t in enumerate(months[i : i + 12]):
            key = (m, t)
            if key not in cache:
                window = h[:, :, dates == t][:, valid]
                y = window[0].mean(1)
                ok = (b > 0) & np.isfinite(y)
                x = features(f, j, t, window.shape[2])
                cache[key] = (
                    np.column_stack([x, block(window[6:], p)])[ok],
                    y[ok] / b[ok],
                    np.sqrt(b[ok]),
                )
            rows.append(cache[key])
    return [np.concatenate(v) for v in zip(*rows, strict=True)]


def forecast(history, mask, months, cache):
    dates = calendar(history.shape[2])
    if dates[-1] != months[0] - 1 or calendar(history.shape[2] + 1)[-1] != months[0]:
        raise ValueError("Cutoff")
    x, y, w = training(history, cache)
    models = {}
    for size in (0, 2, 4):
        d = xgb.DMatrix(
            x[:, : x.shape[1] - 4 + size], label=y, weight=w / w.mean(), nthread=2
        )
        models[size] = xgb.train(PARAM, d, 60)
    h = history[:, mask]
    f, b, p = context(h)
    scenarios = np.stack(
        [block(h[6:, :, dates == m], p) for m in dates.unique()[1:][-24:]]
    )
    queries = []
    plain = []
    sim = []
    for j, m in enumerate(months):
        width = len(pd.date_range(m.start_time, m.end_time, freq="W-WED"))
        q = features(f, j, m, width)
        queries.append((q, b * width))
        plain.append(models[0].inplace_predict(q) * b * width)
        z = np.column_stack([np.tile(q, (len(scenarios), 1)), scenarios.reshape(-1, 4)])
        sim.append(
            models[4].inplace_predict(z).reshape(len(scenarios), -1).mean(0) * b * width
        )
    return {"plain": np.column_stack(plain), "scenario": np.column_stack(sim)}, (
        queries,
        models,
        p,
    )


def diagnostic(state, realized, months, dates):
    queries, models, p = state
    out = {}
    for size, key in [(2, "oracle_sale"), (4, "oracle_price_sale")]:
        values = []
        for m, (q, s) in zip(months, queries, strict=True):
            a = block(realized[:, :, dates == m], p)
            values.append(
                s * models[size].inplace_predict(np.column_stack([q, a[:, :size]]))
            )
        out[key] = np.column_stack(values)
    return out


def run():
    files = [
        Path(__file__),
        Path("docs/ASTRA_PLAN31_PROTOCOL.md"),
        *[
            Path("scripts") / f"cereal_{s}.py"
            for s in ("stores", "signals", "pace", "stability")
        ],
    ]
    files.extend(REF / f"{a[0]}.npz" for _, a in starts() if len(a) == 12)
    config = {
        "id": "CER-PLAN-31",
        "sha256": DIGEST,
        "files": {str(f): digest(f) for f in files},
        "params": PARAM,
        "rounds": 60,
        "xgb": xgb.__version__,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "test": None,
    }
    dest = (
        ROOT / "plan31" / hashlib.sha256(json.dumps(config).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True, parents=True)
    print(dest, flush=True)
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps({**config, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    data, ids = panel()
    dates = calendar(data.shape[-1])
    mask = cohort(data)
    assert mask.sum() == 194
    cache = {}
    rows = []
    for group, months in starts():
        if len(months) != 12:
            continue
        start = months[0]
        name = f"{start}.npz"
        path = dest / name
        oracle = dest / ("diagnostic-" + name)
        y, _ = monthly(data[0, mask], months)
        with np.load(REF / name) as ref:
            np.testing.assert_allclose(ref["actual"], y, atol=1e-6)
            models = {k: ref[k] for k in ("middle", "promo")}
        if not (path.exists() and oracle.exists()):
            t = time.perf_counter()
            pred, state = forecast(data[:, :, dates < start], mask, months, cache)
            np.savez_compressed(
                dest / "tmp.npz",
                **pred,
                actual=y,
                ids=ids[mask],
                seconds=time.perf_counter() - t,
            )
            (dest / "tmp.npz").replace(path)
            extra = diagnostic(state, data[6:, mask], months, dates)
            np.savez_compressed(dest / "tmp.npz", **extra)
            (dest / "tmp.npz").replace(oracle)
        with np.load(path) as z, np.load(oracle) as extra:
            np.testing.assert_array_equal(z["actual"], y)
            models.update({k: z[k] for k in ("plain", "scenario")})
            models.update(dict(extra))
        for key, p in models.items():
            if p.shape != y.shape or not np.isfinite(p).all() or (p < 0).any():
                raise ValueError(key)
            e = p - y
            total = np.nansum(y)
            rows.append(
                {
                    "start": str(start),
                    "group": group,
                    "model": key,
                    "n": np.isfinite(y).sum(),
                    "actual": total,
                    "error": np.nansum(e),
                    "ae": np.nansum(abs(e)),
                    "se": np.nansum(e**2),
                    "wape": 100 * np.nansum(abs(e)) / total,
                    "bias": 100 * np.nansum(e) / total,
                }
            )
        print(start, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(dest / "origins.csv", index=False)
    tab = df.groupby("model")
    board = tab.wape.agg(["mean", "std", "max"])
    board["passes"] = df.wape.le(30).groupby(df.model).sum()
    board["bias"] = 100 * tab.error.sum() / tab.actual.sum()
    board["mae"] = tab.ae.sum() / tab.n.sum()
    board["rmse"] = np.sqrt(tab.se.sum() / tab.n.sum())
    board["gain"] = 100 * (1 - board.mae / board.loc["middle", "mae"])
    board.to_csv(dest / "board.csv")
    print(board.round(3).to_string())


if __name__ == "__main__":
    run()
