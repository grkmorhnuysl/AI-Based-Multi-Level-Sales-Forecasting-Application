"""Test same-week annual seasonality relative to an adjacent-week baseline."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def seasonal_effect(values, prior, horizon):
    if prior < 0:
        return np.zeros(len(values))
    target = values[:, prior:prior + horizon].mean(axis=1)
    history = np.column_stack([
        values[:, max(0, prior - 56):prior] if prior else np.empty((len(values), 0)),
        values[:, prior + horizon:prior + horizon + 56],
    ])
    level = history.mean(axis=1)
    market_ratio = target.sum() / max(level.sum(), 1)
    regularizer = np.maximum(1, np.median(level[level > 0]) if np.any(level > 0) else 1)
    relative = (target + regularizer * market_ratio) / (level + regularizer)
    return (relative / max(market_ratio, 0.1) - 1).clip(-0.6, 1)


def run(source, selection, sales, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    split = control.month.min()
    earlier = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    earlier = earlier.loc[earlier.month.lt(split)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([earlier, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    data = load_sales(sales, products, dates)
    cash, units = data["revenue"], data["quantity"]
    options = [("base", 0, 0)] + [
        (kind, count, gain) for kind in ("cash", "units", "joint")
        for count in (100, 481, 2403) for gain in (0.25, 0.5, 1)
    ]
    errors = dict.fromkeys(options, 0.0)
    locked = None
    for month, rows in panel.groupby("month", sort=True):
        if month == split:
            locked = min(options, key=errors.get)
            print("Chosen on earlier months:", locked)
            errors = dict.fromkeys(options, 0.0)
        np.testing.assert_array_equal(rows["product"], products)
        date = pd.Timestamp(month)
        start = dates.get_loc(date)
        cutoff = start + 7
        horizon = date.days_in_month - 7
        prior = cutoff - 364
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:cutoff + horizon].sum(axis=1), rows.actual, atol=1e-4)
        own_cash, own_units = (seasonal_effect(values, prior, horizon) for values in (cash, units))
        effects = {"cash": own_cash, "units": own_units, "joint": (own_cash + own_units) / 2}
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for option in options:
            kind, count, gain = option
            changed = base * (1 + gain * np.where(rank.le(count), effects[kind], 0)) if gain else base
            forecast = rows.observed + changed * base.sum() / changed.sum()
            errors[option] += (forecast - rows.actual).abs().sum()
            if option == locked:
                panel.loc[rows.index, "forecast"] = forecast
    result = panel.loc[panel.month.ge(split)]
    print(sorted((round(100 * cost / result.actual.sum(), 6), option)
                 for option, cost in errors.items())[:6])
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
