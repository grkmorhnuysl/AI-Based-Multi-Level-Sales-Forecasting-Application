"""Backtest historical seasonality for the frozen 194 cereal UPCs."""

import numpy as np
import pandas as pd
from cereal_signals import issue
from cereal_stores import OUT, calendar, cohort, monthly, score, store_panel, trailing


def shape(history, months):
    # Measure within-year departures from each product's usual weekly sales.
    past = pd.period_range(end=months[0] - 1, periods=24, freq="M")
    totals, weeks = monthly(history[0], past)
    rates = (totals / weeks).reshape(len(totals), 2, 12)
    valid = np.isfinite(rates)
    # Center a year only when at least nine months are present.
    good = valid.sum(2) >= 9
    typical = np.ones(good.shape)
    typical[good] = np.nanmedian(rates[good], axis=1)
    seen = valid & good[:, :, None] & (typical[:, :, None] > 0)
    ratios = np.divide(rates, typical[:, :, None], out=np.ones_like(rates), where=seen)
    capped = np.clip(np.log(np.maximum(ratios, 0.5)), -0.45, 0.45)
    centered = capped - capped.sum(2, keepdims=True) / np.maximum(
        valid.sum(2, keepdims=True), 1
    )
    centered = np.where(seen, centered, 0)
    # One neutral year as a prior for each SKU.
    item = centered.sum(1) / (1 + seen.sum(1))
    common = centered.sum((0, 1)) / (1 + seen.sum((0, 1)))
    return np.exp(common[: len(months)]), np.exp(item[:, : len(months)])


def redistribute(base, weights):
    adjusted = base * weights
    return adjusted * (
        base.sum(1, keepdims=True) / np.maximum(adjusted.sum(1, keepdims=True), 1e-12)
    )


def spike_adjustment(history):
    # Positive weekly skew above usual variability, bounded for isolated outliers.
    cash = trailing(history, 52)[0]
    low, median, high = np.quantile(cash, [0.1, 0.5, 0.9], axis=1)
    skew = (high + low - 2 * median) / np.maximum(1, median)
    return 1 + 0.10 * np.clip(skew, 0, 2)[:, None]


def predict(panel, months):
    history = panel[:, :, calendar(panel.shape[-1]) < months[0]]
    common, individual = shape(history, months)
    models = issue(panel, months)
    base = models["q50"]
    uplift = spike_adjustment(history)
    profile = common**0.75 * individual**0.25
    return {
        "q50": base,
        "skew": redistribute(base * uplift, profile),
        "skew_half": redistribute(base * (1 + uplift) * 0.5, profile),
        "category": redistribute(base, common),
        "individual": redistribute(base, individual),
        "partial": redistribute(base, profile),
        "partial_middle": redistribute(models["middle"], profile),
    }


def oracle_wape(actual, base, axis):
    """Lower bound for fixed rescaling only. Never used to issue forecasts."""
    mask = np.isfinite(actual)
    a = np.where(mask, actual, 0.0)
    w = np.where(mask, base, 0.0)
    ratios = np.divide(a, w, out=np.zeros_like(a), where=w > 0)
    order = np.argsort(ratios, axis=axis)
    ordered = np.take_along_axis(w, order, axis=axis)
    position = (ordered.cumsum(axis) >= 0.5 * ordered.sum(axis, keepdims=True)).argmax(
        axis=axis, keepdims=True
    )
    factor = np.take_along_axis(
        np.take_along_axis(ratios, order, axis=axis), position, axis=axis
    )
    return 100 * np.abs(a - w * factor).sum() / a.sum()


def evaluate(panel):
    results = []
    starts = [(s, 12) for s in pd.period_range("1992-01", "1993-09", freq="M")]
    starts.extend([(pd.Period("1995-10"), 12), (pd.Period("1996-11"), 6)])
    for start, length in starts:
        months = pd.period_range(start, periods=length, freq="M")
        predictions = predict(panel, months)
        actual, _ = monthly(panel[0], months)
        for name, values in predictions.items():
            metrics = score(actual, values)
            results.append(
                {
                    "start": str(start),
                    "months": length,
                    "model": name,
                    **metrics,
                    "month_oracle_wape": oracle_wape(actual, values, 0),
                    "product_oracle_wape": oracle_wape(actual, values, 1),
                    "passes": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 10,
                }
            )
    return pd.DataFrame(results)


if __name__ == "__main__":
    raw = store_panel()
    panel = raw[:, cohort(raw)]
    if panel.shape[1] != 194:
        raise ValueError("Cohort mismatch")
    rows = evaluate(panel)
    OUT.mkdir(parents=True, exist_ok=True)
    rows.to_csv(OUT / "cereal-seasonal.csv", index=False)
    print(
        rows[rows.start < "1994"]
        .groupby("model")
        .agg(
            wape=("wape", "mean"),
            bias=("bias", "mean"),
            rmse=("rmse", "mean"),
            passes=("passes", "sum"),
        )
    )
    print(rows[rows.start > "1994"][["start", "model", "wape", "bias"]])
