"""Build buyer-mix features using tiers known at the start of the month."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

TIERS = ("large_repeat", "other_repeat", "unclassified")


def buyer_tiers(daily, start, large_quantile=0.85):
    previous = daily[
        daily.sale_date.between(start - pd.Timedelta(days=180), start, inclusive="left")
    ]
    size = previous.groupby("customer_id").revenue.agg(["size", "median"])
    recurring = size[size["size"].ge(3)]
    large = recurring["median"].ge(recurring["median"].quantile(large_quantile))
    return pd.Series(np.where(large, TIERS[0], TIERS[1]), index=recurring.index)


def window_features(lines, products):
    keys = pd.MultiIndex.from_product([products, TIERS], names=["product_id", "tier"])
    stats = (
        lines.groupby(["product_id", "tier"])
        .agg(revenue=("revenue", "sum"), invoices=("invoice_no", "nunique"))
        .reindex(keys, fill_value=0)
    )
    amounts = stats.revenue.to_numpy().reshape(len(products), len(TIERS))
    count = stats.invoices.to_numpy().reshape(amounts.shape)
    return np.column_stack(
        [amounts / np.maximum(1, amounts.sum(axis=1, keepdims=True)), np.log1p(count)]
    )


def build_features(lines, buyers, products, start, large_quantile=0.85):
    cut = start + pd.Timedelta(days=7)
    tiers = buyer_tiers(buyers, start, large_quantile)
    usable = lines[
        lines.sale_date.between(start - pd.Timedelta(days=84), cut, inclusive="left")
    ].copy()
    usable["tier"] = usable.customer_id.map(tiers).fillna(TIERS[2])
    first_week = usable[usable.sale_date.ge(start)]
    previous = usable[usable.sale_date.lt(start)]
    last_28 = previous[previous.sale_date.ge(start - pd.Timedelta(days=28))]
    matrix = np.column_stack(
        [
            window_features(sample, products)
            for sample in (first_week, last_28, previous)
        ]
    )
    seen = (
        first_week.groupby("product_id").revenue.sum().reindex(products, fill_value=0)
    )
    return matrix, seen


def evaluate(sales_path, reference, output, closed_labels=False, large_quantile=0.85):
    if not 0 < large_quantile < 1:
        raise ValueError("Expected a buyer quantile between zero and one")
    rows = pd.read_csv(reference, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    raw = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "customer_id", "invoice_no", "revenue"],
        dtype={"product_id": str, "customer_id": str, "invoice_no": str},
        parse_dates=["sale_date"],
    )
    buyers = (
        raw.dropna(subset=["customer_id"])
        .groupby(["customer_id", "sale_date"], as_index=False)
        .revenue.sum()
    )
    lines = raw[raw.product_id.isin(products)]
    data = np.empty((len(rows), 18))
    for month, group in rows.groupby("month"):
        start = pd.Timestamp(f"{month}-01")
        matrix, seen = build_features(lines, buyers, products, start, large_quantile)
        np.testing.assert_allclose(seen, group.observed, atol=1e-4)
        data[group.index] = matrix
        if closed_labels:
            tiers = buyer_tiers(buyers, start, large_quantile)
            large = tiers.index[tiers.eq(TIERS[0])]
            end = start + pd.offsets.MonthBegin()
            cutoff = start + pd.Timedelta(days=7)
            closed = lines[
                lines.sale_date.between(cutoff, end, inclusive="left")
                & lines.customer_id.isin(large)
            ]
            remaining = (
                closed.groupby("product_id")
                .revenue.sum()
                .reindex(products, fill_value=0)
            )
            rows.loc[group.index, "closed_large_buyer_revenue"] = remaining.to_numpy()
    for index, values in enumerate(data.T):
        rows[f"buyer_tier_{index}"] = values
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "reference", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--closed-labels",
        action="store_true",
        help="Include an outcome for the large repeat-buyer segment",
    )
    parser.add_argument("--large-quantile", type=float, default=0.85)
    evaluate(**vars(parser.parse_args()))
