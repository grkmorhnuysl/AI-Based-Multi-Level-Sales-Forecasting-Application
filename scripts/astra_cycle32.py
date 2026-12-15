"""CER-CYCLE-32. A prior-year schedule available as of each inner origin."""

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
    block,
    calendar,
    cohort,
    context,
    digest,
    features,
    monthly,
    panel,
    starts,
)

PREV = ROOT / "plan31" / "5e1b1754d5e5acfc"


def design(h, months):
    f, b, p = context(h)
    n = h.shape[-1]
    dates = calendar(n + 55)
    if dates[n] != months[0] or dates[n - 1] == months[0]:
        raise ValueError("Cutoff")
    recent = h[6, :, -26:]
    repeat = np.full(len(b), np.nan)
    if n >= 78:
        past = h[6, :, -78:-52]
        a = recent - recent.mean(1, keepdims=True)
        c = past - past.mean(1, keepdims=True)
        den = np.linalg.norm(a, axis=1) * np.linalg.norm(c, axis=1)
        np.divide((a * c).sum(1), den, out=repeat, where=den > 0)
    for j, t in enumerate(months):
        weeks = np.flatnonzero(dates == t)
        ids = weeks - 52
        prior = np.full((3, len(b), len(ids)), np.nan)
        ok = (ids >= 0) & (ids < n)
        prior[:, :, ok] = h[[0, 6, 7]][:, :, ids[ok]]
        plans = block(prior[1:], p)
        yield (
            np.column_stack(
                [
                    features(f, j, t, len(ids)),
                    plans,
                    plans[:, 0] - recent.mean(1),
                    prior[0].mean(1) / np.maximum(1, b),
                    repeat,
                ]
            ),
            b,
            len(ids),
        )


def forecast(h, mask, months, cache):
    dates = calendar(h.shape[-1])
    if dates[-1] != months[0] - 1 or calendar(h.shape[-1] + 1)[-1] != months[0]:
        raise ValueError("Cutoff")
    closed = dates.unique()[1:]
    rows = []
    for i, m in enumerate(closed):
        before = h[:, :, dates < m]
        valid = np.isfinite(before[0]).sum(1) >= 26
        if not valid.any():
            continue
        if m not in cache:
            cache[m] = list(
                design(before[:, valid], pd.period_range(m, periods=12, freq="M"))
            )
        for t, (x, b, width) in zip(closed[i : i + 12], cache[m], strict=False):
            actual = h[0, valid][:, dates == t]
            assert actual.shape[1] == width
            y = actual.mean(1)
            keep = (b > 0) & np.isfinite(y)
            rows.append((x[keep], y[keep] / b[keep], np.sqrt(b[keep])))
    x, y, w = [np.concatenate(v) for v in zip(*rows, strict=True)]
    model = xgb.train(
        PARAM, xgb.DMatrix(x, label=y, weight=w / w.mean(), nthread=2), 60
    )
    return np.column_stack(
        [
            model.inplace_predict(x) * b * width
            for x, b, width in design(h[:, mask], months)
        ]
    )


def run():
    files = [
        Path(__file__),
        Path("scripts/astra_plan31.py"),
        Path("docs/ASTRA_CYCLE32_PROTOCOL.md"),
        PREV / "manifest.json",
    ]
    config = {
        "id": "CER-CYCLE-32",
        "source": DIGEST,
        "params": PARAM,
        "rounds": 60,
        "test": None,
        "sha": {str(f): digest(f) for f in files},
        "xgb": xgb.__version__,
    }
    dest = (
        ROOT / "cycle32" / hashlib.sha256(json.dumps(config).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps({**config, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    data, ids = panel()
    mask = cohort(data)
    dates = calendar(data.shape[-1])
    rows = []
    cache = {}
    changes = {}
    totals = []
    for group, months in starts():
        if len(months) != 12:
            continue
        m = months[0]
        name = f"{m}.npz"
        path = dest / name
        if not path.exists():
            now = time.perf_counter()
            pred = forecast(data[:, :, dates < m], mask, months, cache)
            np.savez_compressed(
                dest / "tmp.npz",
                cycle=pred,
                seconds=time.perf_counter() - now,
                ids=ids[mask],
            )
            (dest / "tmp.npz").replace(path)
        with np.load(path) as z:
            np.testing.assert_array_equal(z["ids"], ids[mask])
            cycle = z["cycle"]
        y, _ = monthly(data[0, mask], months)
        with (
            np.load(REF / name) as ref,
            np.load(PREV / name) as prev,
            np.load(PREV / ("diagnostic-" + name)) as diag,
        ):
            np.testing.assert_allclose(y, ref["actual"], atol=1e-6)
            np.testing.assert_array_equal(prev["ids"], ids[mask])
            base = ref["middle"]
            models = {
                "middle": base,
                "plain": prev["plain"],
                "scenario": prev["scenario"],
                "cycle": cycle,
            }
            for k in (1, 3, 6, 9, 12):
                models[f"oracle{k:02d}"] = np.column_stack(
                    [diag["oracle_price_sale"][:, :k], base[:, k:]]
                )
        totals.append(np.nansum(y, axis=1))
        for key, p in models.items():
            if not np.isfinite(p).all() or (p < 0).any():
                raise ValueError(key)
            e = p - y
            changes.setdefault(key, []).append(
                np.nansum(abs(e) - abs(base - y), axis=1)
            )
            rows.append(
                {
                    "start": str(m),
                    "group": group,
                    "model": key,
                    "n": np.isfinite(y).sum(),
                    "ae": np.nansum(abs(e)),
                    "se": np.nansum(e**2),
                    "error": np.nansum(e),
                    "actual": np.nansum(y),
                    "wape": 100 * np.nansum(abs(e)) / np.nansum(y),
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(dest / "origins.csv", index=False)
    g = df.groupby("model")
    board = g.wape.agg(["mean", "std", "max"])
    board["passes"] = df.wape.le(30).groupby(df.model).sum()
    board["bias"] = 100 * g.error.sum() / g.actual.sum()
    board["mae"] = g.ae.sum() / g.n.sum()
    board["rmse"] = np.sqrt(g.se.sum() / g.n.sum())
    board["gain"] = 100 * (1 - board.mae / board.loc["middle", "mae"])
    draws = np.random.default_rng(42).multinomial(194, np.full(194, 1 / 194), size=2000)
    for key, d in changes.items():
        diff = (100 * (draws @ np.array(d).T) / (draws @ np.array(totals).T)).mean(1)
        board.loc[key, ["lo", "hi"]] = np.quantile(diff, [0.025, 0.975])
    board.to_csv(dest / "board.csv")
    print(board.round(3).to_string())


if __name__ == "__main__":
    run()
