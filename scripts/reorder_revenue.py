"""Estimate repeat purchases from customer-product reorder intervals at each issue date."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def evaluate(errors, sales, output):
    rows = pd.read_csv(errors, dtype={"product": str})
    frame = pd.read_csv(
        sales,
        usecols=["sale_date", "customer_id", "product_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
    )
    frame = frame[frame.product_id.isin(rows["product"])].dropna(subset=["customer_id"])
    orders = frame.groupby(
        ["product_id", "customer_id", "sale_date"], as_index=False
    ).revenue.sum()
    orders["day"] = (
        pd.to_datetime(orders.sale_date) - pd.Timestamp("2009-12-01")
    ).dt.days
    keys = ["product_id", "customer_id"]
    orders["interval"] = orders.groupby(keys).day.diff()
    for month in sorted(rows.month.unique()):
        origin = pd.Timestamp(month + "-01")
        day = (origin - pd.Timestamp("2009-12-01")).days
        history = orders[orders.day < day]
        active = history.groupby(keys).agg(
            count=("day", "size"),
            last=("day", "max"),
            interval=("interval", "median"),
            value=("revenue", "median"),
        )
        active = active[(active["count"] >= 3) & (active.interval > 0)].copy()
        age = day - active["last"]
        # Renewal intensity peaks around the historical median reorder time.
        due = np.exp(
            -0.5
            * (
                (age + origin.days_in_month / 2 - active.interval)
                / (active.interval * 0.6 + 7)
            )
            ** 2
        )
        active["expected"] = active.value * origin.days_in_month / active.interval * due
        expected = active.expected.groupby(level=0).sum()
        recent = history[history.day >= day - 84].join(
            active[["count"]], on=keys, how="inner"
        )
        baseline = (
            recent.groupby("product_id").revenue.sum() * origin.days_in_month / 84
        )
        current = rows.month == month
        reference = rows.loc[current, "forecast_units"] / 10000
        correction = (
            rows.loc[current, "product"]
            .map(expected.subtract(baseline, fill_value=0))
            .fillna(0)
        )
        raw = (reference + 0.5 * correction.clip(-reference, reference)).clip(lower=0)
        rows.loc[current, "renewal_units"] = raw * reference.sum() / raw.sum() * 10000
    rows.to_csv(output, index=False, mode="x")
    error = rows.renewal_units - rows.actual_units
    print(
        "WAPE",
        100 * error.abs().sum() / rows.actual_units.sum(),
        "bias",
        100 * error.sum() / rows.actual_units.sum(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("errors", "sales", "output"):
        parser.add_argument(argument, type=Path)
    evaluate(**vars(parser.parse_args()))
