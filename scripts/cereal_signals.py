"""Fixed-origin USD cereal experiment. All features use pre-issue weeks."""

import numpy as np
import pandas as pd
import xgboost as xgb
from cereal_stores import (
    OUT,
    calendar,
    cohort,
    decompose,
    monthly,
    score,
    store_panel,
    trailing,
)


def signals(history):
    cash, promo, stores, units, active, regular = trailing(history, 26)
    level = decompose(history)["trim"]
    base = np.maximum(level, 1)
    price = cash / np.maximum(units, 1)
    typical = np.median(price, axis=1)
    discount = price / np.maximum(typical[:, None], 0.01)
    promo_ratio = promo / np.maximum(1, cash)
    features = [
        np.log(base),
        typical,
        promo.sum(1) / np.maximum(cash.sum(1), 1),
        (promo_ratio > 0.15).mean(1),
        (discount < 0.9).mean(1),
        (cash > base[:, None] * 2).mean(1),
    ]
    for field in (
        cash / base[:, None],
        (cash - promo) / base[:, None],
        promo_ratio,
        active / np.maximum(1, stores),
        regular / np.maximum(active, 1),
        discount,
    ):
        features.extend(
            [np.median(field, 1), field[:, -6:].mean(1), field.mean(1), field.std(1)]
        )
    return np.column_stack(features), level


def timing(features, lead, width):
    return np.column_stack(
        [features, np.full(len(features), lead), np.full(len(features), width)]
    )


def training(history):
    dates = calendar(history.shape[-1])
    # First and last calendar months may be partial.
    months = dates.unique()[1:-1]
    xx, yy, ww = [], [], []
    for i, origin in enumerate(months):
        before = history[:, :, dates < origin]
        valid = np.isfinite(before[0]).sum(axis=1) >= 26
        if not valid.any():
            continue
        f, base = signals(before[:, valid])
        for lead, target in enumerate(months[i : i + 12]):
            period = history[0, valid][:, dates == target]
            actual = period.mean(1)
            known = (base > 0) & np.isfinite(actual)
            if not known.any():
                continue
            xx.append(timing(f[known], lead, period.shape[1]))
            yy.append(actual[known] / base[known])
            ww.append(base[known] ** 0.5)
    if not xx:
        raise ValueError("No closed training targets")
    weights = np.concatenate(ww)
    return xgb.DMatrix(
        np.vstack(xx),
        label=np.concatenate(yy),
        weight=weights / weights.mean(),
        nthread=2,
    )


def calibrate(history, widths, median, upper):
    """Recover part of the historical gap between typical and mean weekly totals."""
    last = trailing(history, 26)[0]
    # Exclude stale products from estimating the category pace.
    live = np.isfinite(history[0, :, -6:]).all(axis=1)
    target = last[live].mean(axis=1).sum()
    typical = (median[live] / widths).mean(axis=1).sum()
    if typical <= 0 or target <= 0:
        return median.copy()
    factor = np.clip((target / typical - 1) * 0.75, 0, 0.2)
    # Allocate more to products where the model sees a larger upside.
    weights = np.maximum(0, upper - median) + 0.05 * median
    share = np.divide(
        weights,
        weights.sum(axis=0),
        out=np.zeros_like(weights),
        where=weights.sum(axis=0) > 0,
    )
    return median + share * factor * median.sum(axis=0)


def issue(panel, months):
    dates = calendar(panel.shape[-1])
    history = panel[:, :, dates < months[0]]
    widths = np.array([(dates == month).sum() for month in months])
    if not np.isin(widths, [4, 5]).all():
        raise ValueError("Incomplete month")
    f, base = signals(history)
    dm = training(history)
    result = {"trim": base[:, None] * widths}
    for q in (0.50, 0.60):
        booster = xgb.train(
            {
                "objective": "reg:quantileerror",
                "quantile_alpha": q,
                "max_depth": 3,
                "min_child_weight": 40,
                "reg_lambda": 10,
                "eta": 0.06,
                "seed": 42,
                "nthread": 2,
            },
            dm,
            60,
        )
        factor = np.column_stack(
            [booster.inplace_predict(timing(f, j, w)) for j, w in enumerate(widths)]
        )
        result[f"q{int(q * 100)}"] = result["trim"] * np.clip(factor, 0.5, 1.6)
    result["middle"] = (result["q50"] + result["q60"]) / 2
    result["calibrated"] = calibrate(history, widths, result["q50"], result["q60"])
    # Limit the total correction to half the distance between fitted quantiles.
    extra = result["calibrated"] - result["q50"]
    result["limited"] = result["q50"] + np.minimum(
        extra, 0.5 * np.maximum(0, result["q60"] - result["q50"])
    )
    return result


def evaluate(panel):
    rows = []
    starts = [(s, 12) for s in pd.period_range("1992-01", "1993-09", freq="M")]
    starts.extend([(pd.Period("1995-10"), 12), (pd.Period("1996-11"), 6)])
    for start, horizon in starts:
        months = pd.period_range(start, periods=horizon, freq="M")
        predictions = issue(panel, months)
        actual, _ = monthly(panel[0], months)
        for name, pred in predictions.items():
            metrics = score(actual, pred)
            rows.append(
                {
                    "start": str(start),
                    "months": horizon,
                    "name": name,
                    **metrics,
                    "passes": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 10,
                }
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    panel = store_panel()
    data = panel[:, cohort(panel)]
    if data.shape[1] != 194:
        raise ValueError("Unexpected cohort")
    results = evaluate(data)
    OUT.mkdir(parents=True, exist_ok=True)
    results.to_csv(OUT / "cereal-signals.csv", index=False)
    for a, b in [
        ("1992-01", "1992-09"),
        ("1992-10", "1993-09"),
        ("1995-10", "1995-10"),
        ("1996-11", "1996-11"),
    ]:
        print(
            a,
            results[results.start.between(a, b)]
            .groupby("name")[["wape", "bias", "passes"]]
            .mean(),
        )
