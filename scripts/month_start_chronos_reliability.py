"""Test saved Chronos corrections and additional signals on matched products."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_demand_signals import weekly_totals
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END


def regular_candidates(rows, sales, anchor_weight):
    products = rows["product"].unique()
    dates, arrays = load_series(sales, products, enriched=False)
    selling_weeks = pd.Series(0, index=rows.index)
    for month, group in rows.groupby("month", sort=True):
        day = dates.get_loc(pd.Timestamp(month))
        weekly = weekly_totals(arrays[0], day, 12)
        selling_weeks.loc[group.index] = (weekly > 0).sum(axis=1)
    base = rows.returns_units
    reference = rows.chronos_units
    difference = (reference - base) / anchor_weight
    rank = base.groupby(rows.month).rank(method="first", ascending=False)
    scopes = {
        "regular": selling_weeks.ge(9),
        "other": selling_weeks.lt(9),
        "top481": rank.le(481),
    }
    for name, mask in scopes.items():
        for weight in (0.25, 0.5):
            yield (name, weight), base + weight * difference.where(mask, 0)


def hurdle_candidates(rows, path):
    fields = [*KEYS, "actual_units", "returns_units"]
    hurdle = pd.read_csv(path, usecols=[*fields, "orders_units"], dtype={"product": str})
    hurdle = hurdle.sort_values(KEYS, ignore_index=True)
    pd.testing.assert_frame_equal(rows[fields], hurdle[fields])
    effect = hurdle.orders_units - rows.returns_units
    for weight in (0.25, 0.5, 1.0):
        yield ("hurdle", weight), rows.chronos_units + weight * effect


def evaluate(source, sales, output, anchor_weight=0.25, hurdle=None):
    if not 0 < anchor_weight <= 1:
        raise ValueError("The saved reference must include a positive Chronos weight")
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(rows["product"].nunique()).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    candidates = (
        hurdle_candidates(rows, hurdle)
        if hurdle
        else regular_candidates(rows, sales, anchor_weight)
    )
    reference = rows.chronos_units
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference_error = (early.chronos_units - early.actual_units).abs()
    winner = reference.copy()
    best_gain = 0
    chosen = None
    budget = rows.returns_units.groupby(rows.month).transform("sum")
    for name, raw in candidates:
        raw = raw.clip(lower=0)
        forecast = raw * budget / raw.groupby(rows.month).transform("sum")
        gain = reference_error - (forecast.loc[selection] - early.actual_units).abs()
        robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
        wape, _ = score(early.actual_units, forecast.loc[selection])
        print(f"selection {name}: WAPE {wape:.4f}, robust {robust}")
        if robust and gain.sum() > best_gain:
            chosen, best_gain, winner = name, gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    test = rows.loc[~selection]
    for name, prediction in (
        ("reference", test.chronos_units),
        ("selected", winner.loc[~selection]),
    ):
        wape, bias = score(test.actual_units, prediction)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    if not np.isfinite(winner).all():
        raise ValueError("Expected finite forecasts")
    result = "hurdle_units" if hurdle else "reliability_units"
    rows[result] = winner
    rows[[*KEYS, "actual_units", "chronos_units", result]].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--anchor-weight", type=float, default=0.25)
    parser.add_argument("--hurdle", type=Path)
    evaluate(**vars(parser.parse_args()))
