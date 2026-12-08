"""Test product-specific weekday and month-end effects on allocation."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from channel_day_seven import channels
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def calendar_ratio(cash, dates, cutoff, end, joint):
    start = max(0, cutoff - 365)
    tags = dates.day_of_week.to_numpy()
    if joint:
        month_end = (dates.days_in_month - dates.day).to_numpy() < 5
        tags = tags + 7 * month_end
    samples = tags[start:cutoff]
    remainder = tags[cutoff:end]
    age_weight = np.exp2(-np.arange(cutoff - start - 1, -1, -1) / 90)
    history = cash[:, start:cutoff]
    weights = np.eye(14 if joint else 7)[samples] * age_weight[:, None]
    exposures = weights.sum(axis=0)
    daily = (history @ weights) / np.maximum(exposures, 1e-9)
    product_mean = (history @ age_weight) / age_weight.sum()
    pooled_profile = daily.sum(axis=0) / max(product_mean.sum(), 1)
    product_profile = daily / np.maximum(product_mean[:, None], 1e-9)
    support = ((history > 0) @ weights).sum(axis=1)
    strength = support / (support + 20)
    actual_calendar = pooled_profile[remainder].mean()
    if actual_calendar <= 0:
        return np.ones(len(cash))
    relative = product_profile[:, remainder].mean(axis=1) / actual_calendar
    return np.clip(1 + strength * (relative - 1), 0.7, 1.3)


def channel_ratio(channel_cash, dates, cutoff, end):
    trailing = channel_cash[:, :, max(0, cutoff - 84):cutoff].sum(axis=2)
    total = trailing.sum(axis=0)
    ratios = np.array([
        calendar_ratio(channel, dates, cutoff, end, joint=True)
        for channel in channel_cash
    ])
    return 1 + ((ratios - 1) * trailing).sum(axis=0) / np.maximum(total, 1e-9)


def run(source, selection, sales, output, by_channel=False):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    first = control.month.min()
    prior = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    prior = prior.loc[prior.month.lt(first)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([prior, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales, products, dates)["revenue"]
    modes = ["weekday", "weekday_end"]
    if by_channel:
        channel_cash = np.stack(channels(sales, products, dates))
        np.testing.assert_allclose(channel_cash.sum(axis=0), cash, atol=1e-5)
        modes.extend(["channel_end", "mixed_end"])
    options = [("base", 0, 0)] + [
        (mode, count, weight) for mode in modes
        for count in (100, 481, 2403) for weight in (0.25, 0.5, 1)
    ]
    losses = dict.fromkeys(options, 0.0)
    chosen = None
    for month, rows in panel.groupby("month", sort=True):
        if month == first:
            chosen = min(options, key=losses.get)
            print("Chosen on earlier months:", chosen)
            losses = dict.fromkeys(options, 0.0)
        np.testing.assert_array_equal(rows["product"], products)
        date = pd.Timestamp(month)
        start = dates.get_loc(date)
        cutoff, end = start + 7, start + date.days_in_month
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:end].sum(axis=1), rows.actual, atol=1e-4)
        factors = {
            "weekday": calendar_ratio(cash, dates, cutoff, end, False),
            "weekday_end": calendar_ratio(cash, dates, cutoff, end, True),
        }
        if by_channel:
            factors["channel_end"] = channel_ratio(channel_cash, dates, cutoff, end)
            factors["mixed_end"] = (factors["weekday_end"] + factors["channel_end"]) / 2
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for option in options:
            mode, count, weight = option
            revised = base * (1 + weight * np.where(rank.le(count), factors[mode] - 1, 0)) if weight else base
            forecast = rows.observed + revised * base.sum() / revised.sum()
            losses[option] += (forecast - rows.actual).abs().sum()
            if option == chosen:
                panel.loc[rows.index, "forecast"] = forecast
    result = panel.loc[panel.month.ge(first)]
    result.to_csv(output, index=False, mode="x")
    for mode in dict.fromkeys(option[0] for option in options):
        best = min((option for option in options if option[0] == mode), key=losses.get)
        print(best, 100 * losses[best] / result.actual.sum())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--by-channel", action="store_true")
    run(**vars(parser.parse_args()))
