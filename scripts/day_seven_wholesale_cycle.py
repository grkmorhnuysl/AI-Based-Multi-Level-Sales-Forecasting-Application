"""Transfer purchase-cycle signals from large customers to the product forecast."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import log_ndtr
from verify_day_seven_target import KEYS, read_panel


def wholesale_delta(sales, cutoff, horizon, products):
    start = cutoff - pd.Timedelta(days=7)
    known = sales.loc[sales.sale_date.between(cutoff - pd.Timedelta(days=180), cutoff, inclusive="left")]
    daily = known.groupby(["customer_id", "sale_date"], as_index=False).revenue.sum()
    daily = daily.sort_values("sale_date")
    past = daily.loc[daily.sale_date.lt(start)]
    yearly = past.groupby("customer_id").revenue.sum()
    large = yearly.index[yearly.ge(yearly.quantile(0.85))]
    daily = daily.loc[daily.customer_id.isin(large)].copy()
    daily["gap"] = np.log(daily.groupby("customer_id").sale_date.diff().dt.days)
    stats = daily.groupby("customer_id").agg(
        count=("sale_date", "size"), last=("sale_date", "max"),
        mean=("gap", "mean"), spread=("gap", "std"), basket=("revenue", "median"),
    )
    stats = stats.loc[stats["count"].ge(4)]
    age = (cutoff - stats["last"]).dt.days
    interval = np.exp(stats["mean"])
    spread = np.sqrt((stats.spread.pow(2) * (stats["count"] - 2) + 3 * 0.9**2)
                     / (stats["count"] + 1)).clip(lower=0.4)
    survival = log_ndtr((stats["mean"] - np.log(age)) / spread)
    future = log_ndtr((stats["mean"] - np.log(age + horizon)) / spread)
    due = -np.expm1(np.minimum(0, future - survival))
    expected = stats["count"] * horizon / 180
    delta = (due + np.maximum(0, horizon / interval - 1) - expected).clip(-2, 2) * stats.basket
    baskets = known.loc[known.customer_id.isin(stats.index)].copy()
    age_in_days = (cutoff - baskets.sale_date).dt.days
    baskets["weighted"] = baskets.revenue * np.exp2(-age_in_days / 45)
    by_pair = baskets.groupby(["customer_id", "product_id"]).weighted.sum()
    share = by_pair / by_pair.groupby(level="customer_id").transform("sum")
    allocated = share * share.index.get_level_values("customer_id").map(delta)
    return allocated.groupby(level="product_id").sum().reindex(products, fill_value=0).to_numpy()


def run(source, selection, sales_path, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    split = control.month.min()
    earlier = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    earlier = earlier.loc[earlier.month.lt(split)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([earlier, control], ignore_index=True).sort_values(KEYS)
    sales = pd.read_csv(
        sales_path, usecols=["sale_date", "customer_id", "product_id", "revenue"],
        dtype={"customer_id": str, "product_id": str}, parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    options = [(0, 0.0)] + [(count, gain) for count in (100, 481, 2403) for gain in (0.25, 0.5, 1)]
    errors = dict.fromkeys(options, 0.0)
    locked = None
    for month, rows in panel.groupby("month", sort=True):
        if month == split:
            locked = min(options, key=errors.get)
            print("Chosen on earlier months:", locked)
            errors = dict.fromkeys(options, 0.0)
        start = pd.Timestamp(month)
        delta = wholesale_delta(sales, start + pd.Timedelta(days=7), start.days_in_month - 7, rows["product"])
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for count, gain in options:
            changed = (base + np.where(rank.le(count), gain * delta, 0)).clip(lower=0)
            forecast = rows.observed + changed * base.sum() / changed.sum()
            errors[count, gain] += (forecast - rows.actual).abs().sum()
            if (count, gain) == locked:
                panel.loc[rows.index, "forecast"] = forecast
    result = panel.loc[panel.month.ge(split)]
    print(sorted((round(100 * error / result.actual.sum(), 6), option)
                 for option, error in errors.items())[:5])
    result.to_csv(output, mode="x", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales_path", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
