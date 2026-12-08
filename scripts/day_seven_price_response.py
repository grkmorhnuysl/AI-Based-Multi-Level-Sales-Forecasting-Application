"""Test whether past SKU-level price and sales co-movement improves day-seven WAPE."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_matched_price import load_prices, price_features
from verify_day_seven_target import KEYS, read_panel


def price_response(lines, products, month):
    start = month.start_time
    historical = lines.loc[lines.sale_date.between(start - pd.Timedelta(days=364), start, inclusive="left")].copy()
    regular = historical.groupby(["product_id", "lot"]).log_price.transform("median")
    historical["price_index"] = historical.log_price - regular
    historical["week"] = (start - historical.sale_date).dt.days.sub(1) // 7
    weekly = historical.groupby(["product_id", "week"], as_index=False).agg(
        units=("quantity", "sum"), price=("price_index", "median"),
    ).sort_values(["product_id", "week"])
    weekly["log_units"] = np.log1p(weekly.units)
    groups = weekly.groupby("product_id")
    change = groups[["price", "log_units", "week"]].diff()
    change = change.loc[change.week.eq(1)].copy()
    change["product_id"] = weekly.loc[change.index, "product_id"]
    change["cross"] = change.price * change.log_units.clip(-2, 2)
    change["variance"] = change.price.pow(2)
    estimates = change.groupby("product_id")[["cross", "variance"]].sum()
    slope = (estimates.cross / (estimates.variance + 0.25)).clip(-3, 2)
    slope = slope.reindex(products).fillna(0).to_numpy()
    known = lines.loc[lines.sale_date.lt(start + pd.Timedelta(days=7))]
    matched = price_features(known, products, month)
    shock = np.nan_to_num(matched[:, 3]).clip(-0.3, 0.3)
    # Mechanical price effect alone versus an estimated change in unit sales.
    return np.expm1(shock), np.expm1(shock * (1 + slope))


def run(source, selection, sales, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    cutoff = control.month.min()
    prior = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    prior = prior.loc[prior.month.lt(cutoff)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([prior, control], ignore_index=True).sort_values(KEYS)
    lines = load_prices(sales, control["product"].unique())
    options = [("base", 0, 0)] + [
        (kind, count, weight) for kind in ("price", "units_and_price")
        for count in (100, 481, 2403) for weight in (0.25, 0.5, 1)
    ]
    losses = dict.fromkeys(options, 0.0)
    chosen = None
    for month, rows in panel.groupby("month", sort=True):
        if month == cutoff:
            chosen = min(options, key=losses.get)
            print("Chosen on earlier months:", chosen)
            losses = dict.fromkeys(options, 0.0)
        price, combined = price_response(lines, rows["product"], pd.Period(month))
        effects = {"price": price, "units_and_price": combined}
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for option in options:
            kind, count, weight = option
            effect = np.where(rank.le(count), effects[kind], 0) if weight else 0
            revised = base * (1 + weight * effect)
            forecast = rows.observed + revised * base.sum() / revised.sum()
            losses[option] += (forecast - rows.actual).abs().sum()
            if option == chosen:
                panel.loc[rows.index, "forecast"] = forecast
    control_result = panel.loc[panel.month.ge(cutoff)]
    control_result.to_csv(output, index=False, mode="x")
    for kind in dict.fromkeys(option[0] for option in options):
        best = min((option for option in options if option[0] == kind), key=losses.get)
        print(best, 100 * losses[best] / control_result.actual.sum())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
