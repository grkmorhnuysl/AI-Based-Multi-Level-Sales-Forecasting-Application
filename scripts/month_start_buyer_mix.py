"""Backtest customer and product purchase timing signals at month start."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_wholesale_cycle import wholesale_delta
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy.special import log_ndtr


def repeat_product_delta(sales, issue, horizon, products):
    history_days = 365
    start = issue - pd.Timedelta(days=history_days)
    known = sales.loc[sales.sale_date.ge(start) & sales.sale_date.lt(issue)]
    keys = ["customer_id", "product_id"]
    visits = known.groupby([*keys, "sale_date"], as_index=False).revenue.sum()
    visits = visits.sort_values("sale_date")
    visits["gap"] = np.log(visits.groupby(keys).sale_date.diff().dt.days)
    stats = visits.groupby(keys).agg(
        count=("sale_date", "size"),
        first=("sale_date", "min"),
        last=("sale_date", "max"),
        mean=("gap", "mean"),
        spread=("gap", "std"),
        basket=("revenue", "median"),
    )
    stats = stats.loc[stats["count"].ge(4)]
    age = (issue - stats["last"]).dt.days
    live_days = (issue - stats["first"]).dt.days
    spread = np.sqrt(
        (stats.spread.pow(2) * (stats["count"] - 2) + 3 * 0.9**2) / (stats["count"] + 1)
    ).clip(lower=0.4)
    present = log_ndtr((stats["mean"] - np.log(age)) / spread)
    future = log_ndtr((stats["mean"] - np.log(age + horizon)) / spread)
    due = -np.expm1(np.minimum(0, future - present))
    remaining = (horizon - np.exp(stats["mean"])).clip(lower=0)
    additional = due * remaining / (np.exp(stats["mean"]) + 1)
    expected = horizon * stats["count"] / live_days
    change = (due + additional - expected).clip(-2, 2) * stats.basket
    return change.groupby(level="product_id").sum().reindex(products, fill_value=0).to_numpy()


def forecasts(rows, sales):
    options = {"reference": rows.calibrated_units.copy()}
    for month, group in rows.groupby("month", sort=True):
        issue = pd.Timestamp(month)
        reference = group.calibrated_units
        rank = reference.rank(method="first", ascending=False)
        signals = {
            "buyer": wholesale_delta(sales, issue, issue.days_in_month, group["product"]),
            "buyer_product": repeat_product_delta(
                sales, issue, issue.days_in_month, group["product"]
            ),
        }
        for name, values in signals.items():
            delta = pd.Series(values * 10_000, index=group.index)
            for count in (100, len(group)):
                for weight in (0.25, 0.5, 1.0):
                    mask = rank.le(count)
                    original = reference.loc[mask]
                    updated = (original + weight * delta.loc[mask]).clip(lower=0)
                    if updated.sum() > 0:
                        updated *= original.sum() / updated.sum()
                    else:
                        updated = original
                    key = (name, count, weight)
                    if key not in options:
                        options[key] = rows.calibrated_units.copy()
                    options[key].loc[mask.index[mask]] = updated
    return options


def evaluate(source, sales_path, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    sales = pd.read_csv(
        sales_path,
        usecols=["sale_date", "customer_id", "product_id", "revenue"],
        dtype={"customer_id": str, "product_id": str},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    sales = sales.loc[sales.product_id.isin(rows["product"])]
    selection = rows.month.le(SELECTION_END)
    candidates = forecasts(rows.loc[selection], sales)
    selection_actual = rows.loc[selection, "actual_units"]
    scores = {method: score(selection_actual, forecast) for method, forecast in candidates.items()}
    choice = min(scores, key=scores.get)
    for name, (wape, bias) in sorted(scores.items(), key=lambda item: item[1])[:5]:
        print(f"selection {name}: WAPE {wape:.4f} bias {bias:+.4f}", flush=True)
    control = rows.loc[~selection]
    test = forecasts(control, sales)
    for name in dict.fromkeys(["reference", choice]):
        wape, bias = score(control.actual_units, test[name])
        print(f"historical {name}: WAPE {wape:.4f} bias {bias:+.4f}")
    rows["candidate_units"] = pd.concat([candidates[choice], test[choice]])
    rows[[*KEYS, "actual_units", "calibrated_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales_path", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
