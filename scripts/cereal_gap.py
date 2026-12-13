"""Fixed-origin gap simulation on the frozen cereal cohort. USD per UPC-month."""

import numpy as np
import pandas as pd
from cereal_pace import OUT, calendar, cohort, monthly, propose, weekly
from hurdle_gbp import measure

STARTS = ("1992-01", "1992-07", "1993-01", "1993-07")
METHODS = ("recent", "pooled", "recency", "robust")


def mask_gap(history):
    if history.shape[1] < 32:
        raise ValueError("Insufficient history")
    copy = history.copy()
    copy[:, -32:-6] = np.nan
    return copy


def levels(history):
    """Form level estimates from the last six and twelve observed weeks."""
    usable = [row[np.isfinite(row)] for row in history]
    if any(len(row) < 12 for row in usable):
        raise ValueError("At least twelve prior observations are required")
    tail = np.stack([row[-12:] for row in usable])
    recent = np.median(tail[:, -6:], axis=1)
    pooled = np.median(tail, axis=1)
    robust = np.sort(tail[:, -6:], axis=1)[:, 1:-1].mean(1)
    return {
        "recent": recent,
        "pooled": pooled,
        "recency": (2 * recent + pooled) / 3,
        "robust": (2 * robust + pooled) / 3,
    }


def forecast(history, widths):
    # Calibrate from previously closed four-week windows under the same outage.
    ratios = {k: [] for k in METHODS}
    for stop in range(52, history.shape[1] - 3, 4):
        past = mask_gap(history[:, :stop])
        valid = (np.isfinite(past).sum(1) >= 12) & np.isfinite(
            history[:, stop : stop + 4]
        ).all(1)
        if not valid.any():
            continue
        actual = history[valid, stop : stop + 4].mean(1)
        for key, base in levels(past[valid]).items():
            if base.sum() > 0:
                ratios[key].append(actual.sum() / base.sum())
    output = {}
    for key, base in levels(history).items():
        # Half of the historical aggregate correction, bounded against outliers.
        scale = (
            np.clip((1 + np.median(ratios[key])) / 2, 0.9, 1.1) if ratios[key] else 1.0
        )
        output[key] = base[:, None] * widths * scale
    return output


def window(x, start, horizon, simulate):
    months = pd.period_range(start, periods=horizon, freq="M")
    dates = calendar(x.shape[2])
    history = x[0][:, dates < months[0]]
    if simulate:
        history = mask_gap(history)
    widths = np.array([(dates == m).sum() for m in months])
    pred = forecast(history, widths)
    actual, _ = monthly(x[0], months)
    return months, pred, actual


def score(actual, values):
    valid = np.isfinite(actual)
    return {"coverage": valid.mean(), **measure(actual[valid], values[valid])}


def choose(rows):
    tab = pd.DataFrame(rows)
    stats = tab.groupby("model").agg(
        wape=("wape", "mean"), bias=("bias", lambda a: a.abs().max())
    )
    return min(
        stats.index, key=lambda k: (stats.loc[k, "bias"] > 10, stats.loc[k, "wape"])
    )


def run():
    x = weekly(399)
    x = x[:, cohort(x)]
    if x.shape[1] != 194:
        raise ValueError("Cohort changed")
    rows = []
    for start in STARTS:
        _, pred, actual = window(x, start, 12, True)
        for name, values in pred.items():
            rows.append(
                {
                    "start": start,
                    "model": name,
                    "months": 12,
                    "simulation": True,
                    **score(actual, values),
                }
            )
    chosen = choose(rows)
    print(pd.DataFrame(rows).pivot(index="start", columns="model", values="wape"))
    print("Selected", chosen, flush=True)
    for start, horizon in [("1995-10", 12), ("1996-11", 6)]:
        months, pred, actual = window(x, start, horizon, False)
        dates = calendar(x.shape[2])
        widths = np.array([(dates == m).sum() for m in months])
        baseline = propose(x[:, :, dates < months[0]], widths)["promo"]
        candidates = {
            chosen: pred[chosen],
            "promo": baseline,
            "blend_exploratory": (baseline + pred[chosen]) / 2,
        }
        for name, values in candidates.items():
            row = {
                "start": start,
                "model": name,
                "months": horizon,
                "simulation": False,
                **score(actual, values),
            }
            rows.append(row)
            print(row)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "cereal-gap.csv", index=False)


if __name__ == "__main__":
    run()
