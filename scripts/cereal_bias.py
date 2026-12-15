"""Closed-history bias correction for the weekly cereal ensemble."""

import numpy as np
import pandas as pd
from cereal_signals import issue
from cereal_stability import starts
from cereal_stores import OUT, calendar, cohort, monthly, score, store_panel, trailing


def adjust(history, widths, middle):
    sales = trailing(history, 26)[0]
    level = middle.sum(1) / widths.sum()
    # Only use products with recent observations to estimate aggregate drift.
    live = np.isfinite(history[0, :, -12:]).any(1)
    typical = level[live].sum()
    mean = sales.mean(1)
    ratio = mean[live].sum() / typical if typical else 1.0
    # Leave a reserve for nonrecurring large promotions.
    uplift = np.clip(0.94 * ratio - 1, 0, 0.20)
    flat = middle * (1 + uplift)
    # Partial pooling of entity-specific corrections.
    local = np.divide(mean, level, out=np.ones_like(mean), where=level > 0)
    weights = middle * np.clip(local[:, None], 0.5, 2)
    total = weights.sum(0)
    shares = np.divide(weights, total, out=np.zeros_like(weights), where=total > 0)
    # Keep a wider deadband and allocate only to recent series with a shortfall.
    gap = np.maximum(mean - level, 0) * live
    gap = np.minimum(gap, 0.5 * level)
    amount = min(np.clip(0.89 * ratio - 1, 0, 0.15) * typical, gap.sum())
    correction = gap[:, None] * widths * (amount / gap.sum() if gap.sum() else 0)
    return {
        "targeted": middle + correction,
        "middle": middle,
        "flat": flat,
        "pooled": middle + shares * middle.sum(0) * uplift,
        "half": (middle + flat) / 2,
    }


def run():
    raw = store_panel()
    data = raw[:, cohort(raw)]
    if data.shape[1] != 194:
        raise ValueError("Cohort changed")
    dates = calendar(data.shape[-1])
    rows = []
    for group, months in starts():
        history = data[:, :, dates < months[0]]
        widths = np.array([(dates == m).sum() for m in months])
        base = issue(data, months)["middle"]
        models = adjust(history, widths, base)
        actual, _ = monthly(data[0], months)
        for name, values in models.items():
            metrics = score(actual, values)
            rows.append(
                {
                    "group": group,
                    "start": str(months[0]),
                    "model": name,
                    **metrics,
                    "bias_ok": abs(metrics["bias"]) <= 10,
                    "passes": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 10,
                }
            )
    frame = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True, parents=True)
    frame.to_csv(OUT / "cereal-bias.csv", index=False)
    print(
        frame.groupby(["group", "model"])
        .agg(
            wape=("wape", "mean"),
            bias=("bias", "mean"),
            rmse=("rmse", "mean"),
            ok=("bias_ok", "sum"),
            passed=("passes", "sum"),
        )
        .round(3)
    )


if __name__ == "__main__":
    run()
