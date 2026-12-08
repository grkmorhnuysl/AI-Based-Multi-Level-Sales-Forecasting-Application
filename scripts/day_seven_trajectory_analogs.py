"""Compare same-product historical analogs with and without the seven-day path."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def state(cash, cutoff):
    scale = 5 + cash[:, cutoff - 63:cutoff - 7].sum(axis=1) / 56
    early = cash[:, cutoff - 7:cutoff]
    level = np.log1p(early.mean(axis=1) / scale)
    shape = np.log1p(early / scale[:, None])
    shape -= shape.mean(axis=1, keepdims=True)
    return scale, level, shape


def estimate_delta(cash, cutoff, month_start, days, bandwidth):
    scale, level, shape = state(cash, cutoff)
    weighted = np.zeros((2, len(scale)))
    weights = np.zeros_like(weighted)
    first = month_start - days
    first -= (first - cutoff) % 7
    for prior in range(first, 62, -7):
        previous_scale, previous_level, previous_shape = state(cash, prior)
        level_gap = np.abs(previous_level - level)
        shape_gap = np.abs(previous_shape - shape).mean(axis=1)
        base_weight = np.exp2(-(cutoff - prior) / 120) * np.exp(-level_gap)
        sample_weight = np.vstack([base_weight, base_weight * np.exp(-bandwidth * shape_gap)])
        outcome = cash[:, prior:prior + days].sum(axis=1) / previous_scale
        weighted += sample_weight * np.clip(outcome, 0, 3 * days)
        weights += sample_weight
    means = weighted / np.maximum(weights, 1e-9)
    reliability = weights[1] / (weights[1] + 3)
    return (means[1] - means[0]) * scale * reliability


def run(source, selection, sales, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    split = control.month.min()
    early = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    early = early.loc[early.month.lt(split)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([early, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales, products, dates)["revenue"]
    options = [(0, 0, 0)] + [(bandwidth, count, gain) for bandwidth in (1, 3)
                              for count in (100, 481, 2403) for gain in (0.5, 1)]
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
        days = date.days_in_month - 7
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:cutoff + days].sum(axis=1), rows.actual, atol=1e-4)
        effects = {b: estimate_delta(cash, cutoff, start, days, b) for b in (1, 3)}
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for option in options:
            bandwidth, count, gain = option
            adjusted = (base + np.where(rank.le(count), effects[bandwidth] * gain, 0)).clip(lower=0) if gain else base
            prediction = rows.observed + adjusted * base.sum() / adjusted.sum()
            errors[option] += (prediction - rows.actual).abs().sum()
            if option == locked:
                panel.loc[rows.index, "forecast"] = prediction
    result = panel.loc[panel.month.ge(split)]
    print(sorted((round(100 * error / result.actual.sum(), 6), choice) for choice, error in errors.items()))
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
