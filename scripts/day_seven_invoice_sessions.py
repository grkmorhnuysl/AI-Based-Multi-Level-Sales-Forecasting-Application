"""Evaluate purchase sessions formed from invoice minutes in Online Retail II."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_invoice_daypart import matched_lines

KEYS = ["product_id", "sale_date"]
MEASURES = [
    "revenue",
    "multi_invoice",
    "large_basket",
    "broad_basket",
    "basket_size",
    "sessions",
]


def aggregate_sessions(lines, products):
    identified = lines.customer_id.notna()
    buyer = lines.customer_id.where(identified, lines.invoice_no)
    session_id = lines.groupby(["minute", identified, buyer], sort=False).ngroup()
    lines = lines.assign(session=session_id)
    sessions = lines.groupby("session", sort=False).agg(
        invoices=("invoice_no", "nunique"),
        basket=("revenue", "sum"),
        breadth=("product_id", "nunique"),
    )
    items = lines[lines.product_id.isin(products)].join(sessions, on="session")
    return (
        items.assign(
            multi_invoice=items.revenue.where(items.invoices.gt(1), 0),
            large_basket=items.revenue.where(items.basket.ge(300), 0),
            broad_basket=items.revenue.where(items.breadth.ge(15), 0),
            basket_size=items.revenue * np.log1p(items.basket),
        )
        .groupby(KEYS)
        .agg(
            revenue=("revenue", "sum"),
            multi_invoice=("multi_invoice", "sum"),
            large_basket=("large_basket", "sum"),
            broad_basket=("broad_basket", "sum"),
            basket_size=("basket_size", "sum"),
            sessions=("session", "nunique"),
        )
    )


def feature_matrix(daily, start):
    columns = []
    for left, right in ((start, start + 7), (start - 28, start), (start - 84, start)):
        quantities = daily[:, left:right].sum(axis=1)
        shares = quantities[:, 1:-1] / np.maximum(1, quantities[:, :1])
        columns.extend([shares, np.log1p(quantities[:, -1:])])
    return np.column_stack(columns)


def evaluate(
    archive, canonical, source, output, closed_labels=False, training_start=None
):
    panel = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    first_scoring_month = panel.month.min()
    if training_start:
        first = pd.Period(training_start, freq="M")
        last = pd.Period(first_scoring_month, freq="M") - 1
        if first < pd.Period("2010-03") or first > last:
            raise ValueError(
                "Expected a training start between March 2010 and the first scoring month"
            )
        periods = pd.period_range(first, last, freq="M").astype(str)
        training = pd.MultiIndex.from_product(
            [periods, products], names=["month", "product"]
        ).to_frame(index=False)
        training["observed_days"] = 7
        panel = pd.concat([training, panel], ignore_index=True)
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    date_labels = dates.strftime("%Y-%m-%d")
    columns = [
        *KEYS,
        "invoice_no",
        "revenue",
        "customer_id",
        "source_sheet",
        "source_row",
    ]
    sales = pd.read_csv(
        canonical,
        usecols=columns,
        dtype={"product_id": str, "invoice_no": str, "customer_id": str},
    )
    sales = sales[sales.sale_date.isin(date_labels)]
    lines = pd.DataFrame.from_records(
        (
            (
                r.product_id,
                r.sale_date,
                r.invoice_no,
                r.customer_id,
                r.revenue,
                t.replace(second=0, microsecond=0),
            )
            for r, t in matched_lines(archive, sales)
        ),
        columns=[*KEYS, "invoice_no", "customer_id", "revenue", "minute"],
    )
    daily = aggregate_sessions(lines, products)
    slots = pd.MultiIndex.from_product([products, date_labels], names=KEYS)
    matrix = (
        daily.reindex(slots, fill_value=0)[MEASURES]
        .to_numpy()
        .reshape(len(products), len(dates), -1)
    )
    values = np.empty((len(panel), 15))
    for month, rows in panel.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        end = start + dates[start].days_in_month
        observed = matrix[:, start : start + 7, 0].sum(axis=1)
        actual = matrix[:, start:end, 0].sum(axis=1)
        if month >= first_scoring_month:
            np.testing.assert_allclose(observed, rows.observed, atol=1e-4)
            np.testing.assert_allclose(actual, rows.actual, atol=1e-4)
        else:
            panel.loc[rows.index, "observed"] = observed
            panel.loc[rows.index, "actual"] = actual
        values[rows.index] = feature_matrix(matrix, start)
        if closed_labels:
            panel.loc[rows.index, "closed_large_session_revenue"] = matrix[
                :, start + 7 : end, MEASURES.index("large_basket")
            ].sum(axis=1)
    for index in range(values.shape[1]):
        panel[f"session_{index}"] = values[:, index]
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "canonical", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--closed-labels", action="store_true")
    parser.add_argument(
        "--training-start",
        help="Include earlier closed months without scoring forecasts",
    )
    evaluate(**vars(parser.parse_args()))
