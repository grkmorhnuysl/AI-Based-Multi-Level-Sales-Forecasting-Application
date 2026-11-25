"""Use historical within-month buying schedules to estimate remaining demand."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_customer_budget import distribute
from product_month_start_revenue import build_month, load_sales


def buyer_schedule(visits, month):
    start = month.start_time
    cutoff = start + pd.Timedelta(days=7)
    past = visits[
        visits.sale_date.ge((month - 12).start_time) & visits.sale_date.lt(start)
    ]
    monthly = (
        past.assign(
            month=past.sale_date.dt.to_period("M"), early=past.sale_date.dt.day.le(7)
        )
        .groupby(["customer_id", "month", "early"])
        .revenue.sum()
        .unstack(fill_value=0)
    )
    monthly = monthly.reindex(columns=[False, True], fill_value=0)
    monthly.columns = ["remaining", "first_week"]
    monthly["active_early"] = monthly.first_week.gt(0)
    monthly["remaining_if_early"] = monthly.remaining.where(monthly.active_early, 0)
    buyer = monthly.groupby(level="customer_id").agg(
        active_months=("remaining", "size"),
        early_months=("active_early", "sum"),
        later_value=("remaining", "sum"),
        later_if_early=("remaining_if_early", "sum"),
    )
    buyer = buyer.loc[buyer.active_months.ge(3)]
    current = visits[visits.sale_date.ge(start) & visits.sale_date.lt(cutoff)]
    seen = buyer.index.isin(current.customer_id)
    typical = buyer.later_value / 12
    stratum_value = np.where(
        seen, buyer.later_if_early, buyer.later_value - buyer.later_if_early
    )
    stratum_months = np.where(seen, buyer.early_months, 12 - buyer.early_months)
    conditional = (stratum_value + 3 * typical) / (stratum_months + 3)
    return buyer.index, typical.to_numpy(), conditional.to_numpy()


def schedule_features(visits, month, products, scale):
    cutoff = month.start_time + pd.Timedelta(days=7)
    customers, typical, conditional = buyer_schedule(visits, month)
    prior = visits[
        visits.sale_date.ge(cutoff - pd.Timedelta(days=180))
        & visits.sale_date.lt(cutoff)
    ]
    result = []
    for basket in (prior[prior.sale_date.lt(month.start_time)], prior):
        before = distribute(basket, customers, typical, cutoff, products, scale)[:, 0]
        after = distribute(basket, customers, conditional, cutoff, products, scale)[
            :, 0
        ]
        result.extend([before, after, after - before])
    return np.column_stack(result)


def evaluate(sales_path, source, output):
    panel = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    visits = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "customer_id", "revenue"],
        dtype={"customer_id": str, "product_id": str},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    visits = visits.groupby(
        ["customer_id", "product_id", "sale_date"], as_index=False
    ).revenue.sum()
    values = np.empty((len(panel), 6))
    for name, rows in panel.groupby("month"):
        month = pd.Period(name)
        start = dates.get_loc(month.start_time)
        _, scale, seen, later = build_month(sales, dates, start, 7)
        np.testing.assert_allclose(seen, rows.observed, atol=1e-4)
        np.testing.assert_allclose(seen + later, rows.actual, atol=1e-4)
        values[rows.index] = schedule_features(visits, month, products, scale)
    for index, values_for_column in enumerate(values.T):
        panel[f"buyer_schedule_{index}"] = values_for_column
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
