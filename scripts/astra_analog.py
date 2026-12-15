"""Empirical nearest-neighbour conditional distributions, Online Retail II."""

import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from astra_compare import segments
from astra_gbp import digest, metrics, read_sales, state
from astra_gbp_bound import BASE
from repeat_gbp import issue
from scipy.spatial import cKDTree


def analog(x, y, q, scale, budget):
    mean = x.mean(0)
    sd = x.std(0)
    sd[sd == 0] = 1
    k = max(2, round(len(y) ** 0.5))
    tree = cKDTree((x - mean) / sd)
    _, idx = tree.query((q - mean) / sd, k=k, workers=2)
    grid = np.sort(y[idx], axis=1) * scale[:, None]
    totals = grid.sum(0)
    if totals[-1] <= 0:
        raise ValueError("No positive analogs")
    j = min(int(np.searchsorted(totals, budget)), k - 1)
    if j == 0 or totals[j] <= budget:
        out = grid[:, j]
    else:
        mix = (budget - totals[j - 1]) / (totals[j] - totals[j - 1])
        out = grid[:, j - 1] * (1 - mix) + grid[:, j] * mix
    return out * (budget / out.sum())


def scale_gbp(scale, company, h):
    """Undo training normalization using the previous year's seasonal company prior."""
    return scale / 10000 * company[h - 1] / company[-4:].mean()


def forecast(data):
    events = data[data.month.between(0, 11)].rename(
        columns={"product_id": "id", "customer_id": "partner"}
    )
    company = events.groupby("month").units.sum().reindex(range(12)).to_numpy(float)
    if not np.isfinite(company).all() or (company <= 0).any():
        raise ValueError("Incomplete history")
    values = (
        events.groupby(["id", "month"])
        .units.sum()
        .unstack(fill_value=0)
        .reindex(columns=range(12), fill_value=0)
    )
    keys, p = issue(events, values, company, 12, 12, "product")
    ref = p["calendar"] / 10000

    def features(t, table):
        a, s = state(events, table, t)
        # Four lags, log scale, gap, active days, largest invoice share, returning buyer fraction.
        z = a[:, [0, 1, 2, 3, 4, 5, 9, 12, 15]].copy()
        z[:, [5, 6]] = np.log1p(z[:, [5, 6]])
        return np.nan_to_num(z), s

    cache = {t: features(t, values) for t in range(4, 12)}
    query, scale = features(12, values.loc[keys])
    use = scale > 0
    outputs = {"lags": ref.copy(), "analog": ref.copy()}
    for h in range(1, 13):
        rows = []
        lead = min(8, h)
        for t in range(4, 13 - lead):
            x, s = cache[t]
            active = s > 0
            base = s[active] * company[t + lead - 1] / company[t - 4 : t].mean()
            rows.append(
                (x[active], values.iloc[active, t + lead - 1].to_numpy() / base)
            )
        train, target = [np.concatenate(a) for a in zip(*rows, strict=True)]
        for name, width in [("lags", 5), ("analog", 9)]:
            outputs[name][use, h - 1] = analog(
                train[:, :width],
                target,
                query[use, :width],
                scale_gbp(scale[use], company, h),
                ref[use, h - 1].sum(),
            )
    for v in outputs.values():
        np.testing.assert_allclose(v.sum(0), ref.sum(0))
    return keys, values.loc[keys].to_numpy() / 10000, outputs


def run():
    data = read_sales()
    start = time.perf_counter()
    keys, past, out = forecast(data)
    elapsed = time.perf_counter() - start
    y = (
        data.groupby(["product_id", "month"])
        .units.sum()
        .unstack(fill_value=0)
        .loc[keys, 12:23]
        .to_numpy()
        / 10000
    )
    with np.load(BASE / "product.npz") as z:
        np.testing.assert_array_equal(y, z["actual"])
        out["common"] = z["common"]
    out["seasonal"] = past
    folder = BASE.parent / "analog30_gbp"
    folder.mkdir(exist_ok=True)
    draws = np.random.default_rng(42).multinomial(
        len(y), np.full(len(y), 1 / len(y)), size=2000
    )
    rows = []
    for k, p in out.items():
        e = abs(p - y)
        b = abs(out["common"] - y)
        delta = 100 * (draws @ (e - b).sum(1)) / (draws @ y.sum(1))
        row = dict(
            model=k,
            **metrics(y, p),
            gain=100 * (1 - e.sum() / b.sum()),
            lo=np.quantile(delta, 0.025),
            hi=np.quantile(delta, 0.975),
        )
        for seg, m in segments(past, False).items():
            row[seg] = 100 * (e[m].sum() / b[m].sum() - 1)
        rows.append(row)
    np.savez_compressed(folder / "paths.npz", ids=keys.to_numpy(str), actual=y, **out)
    files = [
        Path(__file__),
        Path("docs/ASTRA_ANALOG_PROTOCOL.md"),
        BASE / "product.npz",
        BASE / "manifest.json",
        Path("data/canonical/online_retail_II.csv"),
        folder / "paths.npz",
    ]
    meta = {
        "id": "GBP-ANALOG-30",
        "dataset": "Online Retail II GBP",
        "train": "2009-12/2010-11",
        "validation": "2010-12/2011-11 seen",
        "test": None,
        "seed": 42,
        "params": "sqrt(n) euclidean standardized",
        "versions": [np.__version__, pd.__version__, scipy.__version__],
        "seconds": elapsed,
        "date": datetime.now(UTC).isoformat(),
        "files": {str(f): digest(f) for f in files},
    }
    (folder / "manifest.json").write_text(json.dumps(meta, indent=2))
    df = pd.DataFrame(rows)
    df.to_csv(folder / "board.csv", index=False)
    print(df.round(3).to_string(index=False))


if __name__ == "__main__":
    run()
