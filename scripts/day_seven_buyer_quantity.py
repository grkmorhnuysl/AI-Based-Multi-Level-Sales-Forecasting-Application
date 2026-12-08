"""Compare buyer tempo and units for recurring customer-product demand."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import log_ndtr
from verify_day_seven_target import KEYS, read_panel


def buyer_signals(lines, cutoff, horizon, products, buyer_price=False):
    known = lines.loc[lines.sale_date.between(cutoff - pd.Timedelta(days=365), cutoff, inclusive="left")]
    visits = known.groupby(["customer_id", "product_id", "sale_date"], as_index=False)[["quantity", "revenue"]].sum()
    visits = visits.sort_values("sale_date")
    pair = ["customer_id", "product_id"]
    visits["log_gap"] = np.log(visits.groupby(pair).sale_date.diff().dt.days)
    stats = visits.groupby(pair).agg(
        count=("sale_date", "size"),
        last=("sale_date", "max"),
        interval=("log_gap", "mean"),
        spread=("log_gap", "std"),
        typical_value=("revenue", "median"),
        typical_units=("quantity", "median"),
    )
    stats = stats.loc[stats["count"].ge(3)].copy()
    age = (cutoff - stats["last"]).dt.days
    interval = np.exp(stats.interval)
    spread = np.sqrt((stats.spread.pow(2) * (stats["count"] - 2) + 3 * 0.8**2) / (stats["count"] + 1)).clip(lower=0.35)
    log_survival = log_ndtr((stats.interval - np.log(age.clip(lower=1))) / spread)
    log_future = log_ndtr((stats.interval - np.log(age + horizon)) / spread)
    due = -np.expm1(np.minimum(0, log_future - log_survival))
    repeat = 1 + np.minimum(3, np.maximum(0, horizon / interval - 1)) / 2
    event_count = due * repeat * np.exp(-np.maximum(0, age / interval - 2) / 3)
    prior = known.loc[known.sale_date.ge(cutoff - pd.Timedelta(days=84))]
    product_totals = prior.groupby("product_id")[["revenue", "quantity"]].sum()
    price = product_totals.revenue / product_totals.quantity
    price_by_product = stats.index.get_level_values("product_id").map(price)
    values = stats.typical_units * price_by_product
    values = values.fillna(stats.typical_value)
    spend = prior.groupby("customer_id").revenue.sum()
    last = prior.loc[prior.sale_date.ge(cutoff - pd.Timedelta(days=28))].groupby("customer_id").revenue.sum()
    tempo = ((last.reindex(spend.index, fill_value=0) + 50) / (spend / 3 + 50)).clip(0.5, 1.5)
    activity = stats.index.get_level_values("customer_id").map(tempo).fillna(1)
    projected = pd.DataFrame({
        "units": event_count * (values - stats.typical_value),
        "tempo": event_count * stats.typical_value * (activity - 1),
        "combined": event_count * (values * activity - stats.typical_value),
    })
    if buyer_price:
        pair_recent = prior.groupby(pair).agg(
            paid=("revenue", "sum"),
            units=("quantity", "sum"),
            active_days=("sale_date", "nunique"),
        ).reindex(stats.index)
        pair_price = pair_recent.paid / pair_recent.units
        buyer_weight = pair_recent.active_days.fillna(0) / (pair_recent.active_days.fillna(0) + 3)
        adjusted_price = price_by_product + buyer_weight * (pair_price - price_by_product).fillna(0)
        pair_value = (stats.typical_units * adjusted_price).fillna(stats.typical_value)
        projected["buyer_price"] = event_count * (pair_value - stats.typical_value)
    return projected.groupby(level="product_id").sum().reindex(products, fill_value=0)


def run(source, sales_path, output, selection_source=None, buyer_price=False):
    panel = read_panel(source, "pooled")
    if selection_source:
        earlier = pd.read_csv(selection_source, dtype={"product": str},
                              usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
        earlier = earlier.loc[earlier.month.lt(panel.month.min())].rename(columns={"d4_q0_alloc": "pooled"})
        if earlier.empty or earlier.duplicated(KEYS).any() or (earlier.pooled < earlier.observed).any():
            raise ValueError("Expected unique, valid day-seven forecasts before control")
        panel = pd.concat([earlier.sort_values(KEYS), panel], ignore_index=True)
    lines = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "customer_id", "quantity", "revenue"],
        dtype={"product_id": str, "customer_id": str},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    options = [("base", 0, 0)] + [
        (kind, size, gain)
        for kind in ("units", "tempo", "combined")
        for size in (100, 481, 2403)
        for gain in (0.25, 0.5, 1)
    ]
    if buyer_price:
        options += [
            ("buyer_price", size, gain)
            for size in (100, 481, 2403)
            for gain in (0.25, 0.5, 1)
        ]
    losses = dict.fromkeys(options, 0.0)
    locked = None
    first_control = "2011-06"
    for name, rows in panel.groupby("month", sort=True):
        start = pd.Timestamp(name)
        signal = buyer_signals(
            lines, start + pd.Timedelta(days=7), start.days_in_month - 7,
            rows["product"], buyer_price=buyer_price,
        )
        base = rows.pooled - rows.observed
        rank = base.rank(method="first", ascending=False)
        if selection_source and name == first_control:
            locked = min(options, key=losses.get)
            losses = dict.fromkeys(options, 0.0)
        choice = locked if locked is not None else min(options, key=losses.get)
        for option in options:
            kind, size, gain = option
            adjustment = rows["product"].map(signal[kind]).where(rank.le(size), 0) if gain else 0
            proposed = (base + gain * adjustment).clip(lower=0)
            forecast = rows.observed + proposed * base.sum() / proposed.sum()
            losses[option] += (forecast - rows.actual).abs().sum()
            if option == choice:
                panel.loc[rows.index, "forecast"] = forecast
        print(name, choice)
    panel = panel.loc[panel.month.ge(first_control)]
    for kind in dict.fromkeys(option[0] for option in options):
        best = min((option for option in options if option[0] == kind), key=losses.get)
        print(best, 100 * losses[best] / panel.actual.sum())
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("source", "sales_path", "output"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("--selection-source", type=Path)
    parser.add_argument("--buyer-price", action="store_true")
    run(**vars(parser.parse_args()))
