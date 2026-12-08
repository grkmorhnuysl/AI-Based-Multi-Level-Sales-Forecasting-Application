"""Estimate cross-product demand movements with regularized temporal regression."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def state(cash, cutoff):
    weekly = 7 + cash[:, cutoff - 63:cutoff - 7].sum(axis=1) / 8
    signal = np.log((cash[:, cutoff - 7:cutoff].sum(axis=1) + 7) / weekly)
    return weekly, signal.clip(-3, 3)


def cross_product_effect(cash, cutoff, start, horizon):
    weekly, current = state(cash, cutoff)
    cuts = np.arange(cutoff - 7, 62, -7)
    cuts = cuts[cuts + horizon <= start][:64]
    previous, outcomes = [], []
    for historic_cut in cuts:
        scale, observation = state(cash, historic_cut)
        later = cash[:, historic_cut:historic_cut + horizon].sum(axis=1)
        normalized = np.log1p(7 * later / (horizon * scale))
        previous.append(observation)
        outcomes.append(normalized)
    x = np.asarray(previous)
    y = np.asarray(outcomes)
    # Factor out each product's own first-week signal in the matched model.
    x_mean, y_mean = x.mean(axis=0), y.mean(axis=0)
    x, y = x - x_mean, y - y_mean
    local = (x * y).sum(axis=0) / ((x * x).sum(axis=0) + 5)
    residual = y - x * local
    importance = np.sqrt(weekly / weekly.sum())
    features = x * importance
    current = current - x_mean
    gram = features @ features.T
    cross = features @ (current * importance)
    ridge_scale = max(0.05, float(np.trace(gram) / len(cuts)))
    return {
        penalty: np.expm1(np.clip(cross @ np.linalg.solve(
            gram + penalty * ridge_scale * np.eye(len(cuts)), residual
        ), -0.3, 0.3))
        for penalty in (3, 12)
    }


def run(source, selection, sales, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    first = control.month.min()
    earlier = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    earlier = earlier.loc[earlier.month.lt(first)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([earlier, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales, products, dates)["revenue"]
    options = [(0, 0, 0)] + [(penalty, count, weight) for penalty in (3, 12)
                              for count in (100, 481, 2403) for weight in (0.25, 0.5, 1)]
    errors = dict.fromkeys(options, 0.0)
    locked = None
    for month, rows in panel.groupby("month", sort=True):
        if month == first:
            locked = min(options, key=errors.get)
            print("Chosen on earlier months:", locked)
            errors = dict.fromkeys(options, 0.0)
        np.testing.assert_array_equal(rows["product"], products)
        date = pd.Timestamp(month)
        start = dates.get_loc(date)
        cutoff = start + 7
        horizon = date.days_in_month - 7
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:cutoff + horizon].sum(axis=1), rows.actual, atol=1e-4)
        effects = cross_product_effect(cash, cutoff, start, horizon)
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for option in options:
            penalty, count, weight = option
            changed = base * (1 + weight * np.where(rank.le(count), effects[penalty], 0)) if weight else base
            prediction = rows.observed + changed * base.sum() / changed.sum()
            errors[option] += (prediction - rows.actual).abs().sum()
            if option == locked:
                panel.loc[rows.index, "forecast"] = prediction
    control = panel.loc[panel.month.ge(first)]
    print(sorted((round(error * 100 / control.actual.sum(), 6), option)
                 for option, error in errors.items())[:5])
    control.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
