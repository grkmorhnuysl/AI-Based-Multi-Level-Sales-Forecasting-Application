"""Weekly active stores and ticket size, fixed cereal UPC cohort."""

import hashlib

import numpy as np
import pandas as pd
from cereal_benchmark import DIGEST, OUT, SOURCE
from cereal_gap import score
from cereal_pace import calendar, cohort, monthly, propose


def store_panel():
    with SOURCE.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("Unexpected source")
    chunks = []
    for frame in pd.read_csv(
        SOURCE,
        usecols=["WEEK", "UPC", "MOVE", "PRICE", "SALE", "OK", "QTY", "STORE"],
        chunksize=250000,
    ):
        d = frame.loc[frame.OK.eq(1)].copy()
        d["cash"] = d.PRICE * d.MOVE / d.QTY.where(d.QTY > 0)
        if not np.isfinite(d.cash).all() or d.cash.lt(0).any():
            raise ValueError("Invalid store revenue")
        d["promo"] = d.cash.where(d.SALE.notna(), 0)
        d["stores"] = 1
        d["active"] = d.cash.gt(0).astype(int)
        d["regular"] = ((d.active == 1) & d.SALE.isna()).astype(int)
        chunks.append(
            d.groupby(["UPC", "WEEK"])[
                ["cash", "promo", "stores", "MOVE", "active", "regular"]
            ].sum()
        )
    table = pd.concat(chunks).groupby(level=[0, 1]).sum()
    return np.stack(
        [
            table[key].unstack().reindex(columns=range(1, 400)).to_numpy()
            for key in table
        ]
    )


def trailing(history, width):
    # Missing records are unknown. A reported week with zero sales remains zero.
    index = np.where(np.isfinite(history[0]), np.arange(history.shape[-1]), -1)
    selected = np.sort(index, axis=1)[:, -width:]
    if selected.shape[1] != width or (selected < 0).any():
        raise ValueError("Incomplete lookback")
    return np.take_along_axis(history, selected[None, :, :], axis=2)


def decompose(history):
    window = trailing(history, 26)
    cash, promo, _shops, _units, active, regular = window
    recent = active[:, -6:].mean(1)
    reach = 0.75 * recent + 0.25 * np.median(active, axis=1)
    ticket = cash / np.maximum(1, active)
    typical = np.median(ticket, axis=1)
    base = reach * typical
    regular_ticket = (cash - promo) / np.maximum(1, regular)
    ordered = np.sort(ticket, axis=1)
    trimmed = ordered[:, 2:-4].mean(1)
    promo_share = promo.sum(1) / np.maximum(1, cash.sum(1))
    return {
        "reach": base,
        "trim": reach * trimmed,
        "regular": reach * np.median(regular_ticket, 1) * (1 + 0.5 * promo_share),
    }


def corrected(history):
    # Historical one-month-ahead, out-of-sample residuals on the same scale.
    dates = calendar(history.shape[2])
    last = dates[-1]
    total = np.zeros(history.shape[1])
    expected = np.zeros_like(total)
    for month in pd.period_range(last - 11, last, freq="M"):
        before = dates < month
        this = dates == month
        if this.sum() not in (4, 5):
            continue
        base = decompose(history[:, :, before])["trim"]
        actual = history[0][:, this].mean(1)
        valid = np.isfinite(actual) & (base > 0)
        total[valid] += actual[valid]
        expected[valid] += base[valid]
    global_ratio = total.sum() / expected.sum() if expected.sum() else 1
    current = decompose(history)["trim"]
    # Shrink noisy per-item ratios toward a common correction.
    prior = 12 * np.maximum(current, 1)
    ratio = (total + prior * global_ratio) / (expected + prior)
    return current * np.clip(1 + 0.5 * (ratio - 1), 0.9, 1.2)


def issue(panel, months):
    dates = calendar(panel.shape[2])
    history = panel[:, :, dates < months[0]]
    widths = np.array([(dates == month).sum() for month in months])

    levels = decompose(history)
    levels["corrected"] = corrected(history)
    return {key: level[:, None] * widths for key, level in levels.items()}


def evaluate(x):
    rows = []
    starts = [(month, 12) for month in pd.period_range("1992-01", "1993-09", freq="M")]
    starts.extend([(pd.Period("1995-10"), 12), (pd.Period("1996-11"), 6)])
    dates = calendar(x.shape[2])
    for start, horizon in starts:
        months = pd.period_range(start, periods=horizon, freq="M")
        history = x[:, :, dates < start]
        widths = np.array([(dates == month).sum() for month in months])
        candidates = issue(x, months)
        candidates["promo"] = propose(history[:4], widths)["promo"]
        actual, _ = monthly(x[0], months)
        for name, pred in candidates.items():
            metrics = score(actual, pred)
            rows.append(
                {
                    "start": str(start),
                    "months": horizon,
                    "model": name,
                    **metrics,
                    "passes": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 10,
                }
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    panel = store_panel()
    frozen = panel[:, cohort(panel)]
    if frozen.shape[1] != 194:
        raise ValueError("Expected original cohort")
    results = evaluate(frozen)
    OUT.mkdir(exist_ok=True, parents=True)
    results.to_csv(OUT / "cereal-stores.csv", index=False)
    print(
        results[results.start < "1994"]
        .groupby("model")
        .agg(
            mean_wape=("wape", "mean"),
            mean_bias=("bias", "mean"),
            passed=("passes", "sum"),
        )
    )
    print(results[results.passes].to_string(index=False))
