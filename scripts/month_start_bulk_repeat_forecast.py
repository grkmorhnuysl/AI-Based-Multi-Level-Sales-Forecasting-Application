"""Backtest forecasts of recurrent bulk purchases using pre-issue invoices."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_bulk_repeat_diagnostic import PAIR, load_invoices
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy.special import log_ndtr


def signals(invoices, issue, products):
    known = invoices.loc[
        invoices.sale_date.between(
            issue - pd.Timedelta(days=365), issue, inclusive="left"
        )
    ]
    age = (issue - known.sale_date).dt.days
    recent_revenue = known.loc[age.le(84)].groupby("product").revenue.sum()
    visits = (
        known.loc[known.quantity.ge(24) & known.customer_id.notna()]
        .groupby([*PAIR, "sale_date"], as_index=False)
        .revenue.sum()
        .sort_values("sale_date")
    )
    visits["age"] = (issue - visits.sale_date).dt.days
    visits["log_gap"] = np.log(visits.groupby(PAIR).sale_date.diff().dt.days)
    visits["recent_revenue"] = visits.revenue.where(visits.age.le(84), 0)
    visits["decayed_visit"] = np.exp(-visits.age / 42)
    stats = visits.groupby(PAIR).agg(
        count=("age", "size"),
        first=("age", "max"),
        last=("age", "min"),
        basket=("revenue", "median"),
        recent_revenue=("recent_revenue", "sum"),
        decayed_visits=("decayed_visit", "sum"),
        log_gap=("log_gap", "mean"),
        spread=("log_gap", "std"),
    )
    stats = stats.loc[stats["count"].ge(2)].copy()
    horizon = issue.days_in_month
    recent_rate = stats.recent_revenue * horizon / 84
    exposure = 42 * -np.expm1(-stats["first"].clip(lower=42) / 42)
    restated_rate = stats.decayed_visits * horizon / exposure * stats.basket
    spread = np.sqrt(
        (stats.spread.fillna(0).pow(2) * (stats["count"] - 2) + 3 * 0.9**2)
        / (stats["count"] + 1)
    ).clip(lower=0.4)
    present = log_ndtr((stats.log_gap - np.log(stats["last"])) / spread)
    future = log_ndtr((stats.log_gap - np.log(stats["last"] + horizon)) / spread)
    due = -np.expm1(np.minimum(0, future - present))
    typical_gap = np.exp(stats.log_gap)
    renewals = due * (1 + (horizon - typical_gap).clip(lower=0) / (1 + typical_gap))
    renewal_rate = renewals * stats.basket
    renewal_rate = renewal_rate.where(stats["count"].ge(4), recent_rate)
    values = (
        pd.DataFrame(
            {
                "recent": stats.recent_revenue,
                "decay": restated_rate - recent_rate,
                "renewal": renewal_rate - recent_rate,
                "replacement": renewal_rate,
            }
        )
        .groupby(level="product")
        .sum()
        .reindex(products, fill_value=0)
    )
    values["share"] = (
        values.recent.to_numpy()
        / recent_revenue.reindex(products).replace(0, np.nan).to_numpy()
    )
    values["share"] = values.share.fillna(0)
    return values


def forecasts(rows, invoices):
    candidates = {"reference": rows.hurdle_units.copy()}
    for month, group in rows.groupby("month", sort=True):
        values = signals(invoices, pd.Timestamp(month), group["product"])
        reference = group.hurdle_units.to_numpy()
        for signal in ("decay", "renewal", "replacement"):
            delta = values[signal].to_numpy() * 10_000
            if signal == "replacement":
                delta -= reference * values.share.to_numpy()
            for weight in (0.25, 0.5, 1.0):
                forecast = np.maximum(0, reference + weight * delta)
                if forecast.sum() > 0:
                    forecast *= reference.sum() / forecast.sum()
                key = (signal, weight)
                if key not in candidates:
                    candidates[key] = rows.hurdle_units.copy()
                candidates[key].loc[group.index] = forecast
    return candidates


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    invoices = load_invoices(sales, rows["product"].unique())
    first_issue = pd.Timestamp(rows.month.min())
    products = rows.loc[rows.month.eq(rows.month.min()), "product"]
    pd.testing.assert_frame_equal(
        signals(invoices, first_issue, products),
        signals(
            invoices.loc[invoices.sale_date.lt(first_issue)], first_issue, products
        ),
    )
    selection = rows.loc[rows.month.le(SELECTION_END)]
    choices = forecasts(selection, invoices)
    qualified = ["reference"]
    for name, projected in choices.items():
        wape, bias = score(selection.actual_units, projected)
        wins = all(
            score(holdback.actual_units, projected.loc[holdback.index])[0]
            < score(holdback.actual_units, holdback.hurdle_units)[0]
            for month in selection.month.unique()
            for holdback in [selection.loc[selection.month.ne(month)]]
        )
        if wins:
            qualified.append(name)
        print(f"selection {name}: WAPE {wape:.4f} bias {bias:+.4f}, stable={wins}")
    choice = min(
        qualified, key=lambda name: score(selection.actual_units, choices[name])[0]
    )
    historical = rows.loc[rows.month.gt(SELECTION_END)]
    candidates = forecasts(historical, invoices)
    for name, projected in candidates.items():
        wape, bias = score(historical.actual_units, projected)
        print(f"historical {name}: WAPE {wape:.4f} bias {bias:+.4f}")
    print(f"Selected: {choice}")
    rows["candidate_units"] = pd.concat([choices[choice], candidates[choice]])
    rows[[*KEYS, "actual_units", "hurdle_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
