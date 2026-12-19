"""Test whether sales trajectories and sustained shifts improve month-start allocation."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END

AMOUNT_SCALE = 10_000


def weekly_totals(prefix, day, count):
    ends = day - 7 * np.arange(count)
    return prefix[:, ends] - prefix[:, ends - 7]


def trajectory(revenue, invoices, day):
    money = weekly_totals(revenue, day, 12)
    orders = weekly_totals(invoices, day, 12)
    level = np.maximum(2.5, money[:, 4:].mean(axis=1))
    order_level = np.maximum(1, orders[:, 4:].mean(axis=1))
    return (
        level,
        np.log1p(money[:, :4] / level[:, None]),
        np.log1p(orders[:, :4] / order_level[:, None]),
    )


def analog_increment(revenue, invoices, day, horizon):
    level, cash_path, order_path = trajectory(revenue, invoices, day)
    weights = np.zeros((2, len(level)))
    target = np.zeros_like(weights)
    for prior in range(day - 7 * ((horizon + 6) // 7), 83, -7):
        prior_level, prior_cash, prior_orders = trajectory(revenue, invoices, prior)
        distance = np.abs(prior_cash - cash_path).mean(axis=1)
        distance += np.abs(prior_orders - order_path).mean(axis=1)
        recency = np.exp2(-(day - prior) / 180)
        weight = np.vstack([np.full(len(level), recency), recency * np.exp(-2 * distance)])
        future = ((revenue[:, prior + horizon] - revenue[:, prior]) / prior_level).clip(0, 20)
        weights += weight
        target += weight * future
    means = target / weights.clip(min=1e-9)
    return level * (means[1] - means[0]) * weights[1] / (weights[1] + 3)


def sustained_factor(revenue, invoices, day):
    money = weekly_totals(revenue, day, 12)
    orders = weekly_totals(invoices, day, 12)
    # Portfolio shares remove changes that affect nearly all products together.
    money_share = money / money.sum(axis=0).clip(min=1)
    orders_share = orders / orders.sum(axis=0).clip(min=1)
    old_money = money_share[:, 4:].mean(axis=1)
    old_orders = orders_share[:, 4:].mean(axis=1)
    cash_ratio = money_share[:, :4] / np.maximum(old_money[:, None], 1e-9)
    order_ratio = orders_share[:, :4] / np.maximum(old_orders[:, None], 1e-9)
    both_up = ((cash_ratio >= 1.15) & (order_ratio >= 1.15)).sum(axis=1) >= 3
    both_down = ((cash_ratio <= 0.85) & (order_ratio <= 0.85)).sum(axis=1) >= 3
    reliable = (orders[:, 4:].sum(axis=1) >= 4) & (both_up | both_down)
    level = np.median(cash_ratio, axis=1).clip(0.65, 1.5)
    return np.where(reliable, level, 1)


def make_forecasts(rows, dates, arrays, options):
    revenue, _, invoices, _ = arrays
    forecasts = {option: rows.candidate_units.copy() for option in options}
    for month, group in rows.groupby("month", sort=True):
        issue = pd.Timestamp(month)
        day = dates.get_loc(issue)
        anchor = group.candidate_units
        top100 = anchor.rank(method="first", ascending=False).le(100)
        proposals = {
            "analog": (
                anchor
                + analog_increment(revenue, invoices, day, issue.days_in_month) * AMOUNT_SCALE
            ).clip(lower=0),
            "sustained": anchor * sustained_factor(revenue, invoices, day),
        }
        for option, forecast in forecasts.items():
            if option is None:
                continue
            signal, scope, weight = option
            subset = group.index if scope == "all" else group.index[top100]
            original = anchor.loc[subset]
            changed = proposals[signal].loc[subset]
            if changed.sum() > 0:
                reallocated = changed * (original.sum() / changed.sum())
                forecast.loc[subset] = original * (1 - weight) + reallocated * weight
    return forecasts


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected one row for every product and month")
    dates, arrays = load_series(sales, products, enriched=False)
    options = [None] + [
        (kind, scope, weight)
        for kind in ("analog", "sustained")
        for scope in ("top100", "all")
        for weight in (0.25, 0.5)
    ]
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    forecasts = make_forecasts(early, dates, arrays, options)
    scores = {
        option: score(early.actual_units, prediction) for option, prediction in forecasts.items()
    }
    chosen = min(scores, key=scores.get)
    for option, (wape, bias) in sorted(scores.items(), key=lambda pair: pair[1]):
        print(f"selection {option}: WAPE {wape:.4f}, bias {bias:+.4f}")
    print(f"Selected on earlier months: {chosen}")
    control = rows.loc[~selection]
    result = make_forecasts(control, dates, arrays, [chosen])[chosen]
    wape, bias = score(control.actual_units, result)
    before = (control.candidate_units - control.actual_units).abs()
    after = (result - control.actual_units).abs()
    saved = (before - after).groupby(control.month).sum() / AMOUNT_SCALE
    print(f"historical WAPE {wape:.4f} bias {bias:+.4f}; GBP saved {saved.sum():.2f}")
    print("Historical GBP saved by month:", saved.round(2).to_dict())
    rows["signal_units"] = pd.concat([forecasts[chosen], result])
    rows[[*KEYS, "actual_units", "candidate_units", "signal_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
