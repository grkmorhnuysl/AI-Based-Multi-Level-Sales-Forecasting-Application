"""Measure the hindsight value of quantities from previously repeated bulk purchases."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END

PAIR = ["customer_id", "product", "lot"]


def load_invoices(path, products):
    fields = [
        "sale_date",
        "invoice_no",
        "customer_id",
        "product_id",
        "quantity",
        "revenue",
    ]
    sales = pd.read_csv(
        path,
        usecols=fields,
        dtype={"product_id": str, "customer_id": str, "invoice_no": str},
        parse_dates=["sale_date"],
    ).rename(columns={"product_id": "product"})
    sales = sales.loc[sales["product"].isin(products)]
    invoices = sales.groupby(
        ["sale_date", "invoice_no", "product", "customer_id"],
        dropna=False,
        as_index=False,
    )[["quantity", "revenue"]].sum()
    invoices["lot"] = np.floor(np.log2(invoices.quantity)).astype(int)
    return invoices


def repeated_bulk_mask(frame, qualified):
    return (
        frame.quantity.ge(24)
        & frame.customer_id.notna()
        & pd.MultiIndex.from_frame(frame[PAIR]).isin(qualified)
    )


def measure(invoices, issue, group):
    eligible = invoices.loc[
        invoices.sale_date.between(
            issue - pd.Timedelta(days=365), issue, inclusive="left"
        )
        & invoices.customer_id.notna()
        & invoices.quantity.ge(24)
    ]
    counts = eligible.groupby(PAIR).sale_date.nunique()
    qualified = counts.index[counts.ge(2)]
    recent = invoices.loc[
        invoices.sale_date.between(
            issue - pd.Timedelta(days=84), issue, inclusive="left"
        )
    ]
    target = invoices.loc[
        invoices.sale_date.between(
            issue, issue + pd.offsets.MonthBegin(1), inclusive="left"
        )
    ]
    products = group["product"]
    totals = (
        recent.groupby("product")[["quantity", "revenue"]]
        .sum()
        .reindex(products, fill_value=0)
    )
    bulk = (
        recent.loc[repeated_bulk_mask(recent, qualified)]
        .groupby("product")
        .revenue.sum()
    )
    bulk = bulk.reindex(products, fill_value=0)
    share = (bulk / totals.revenue.replace(0, np.nan)).fillna(0).to_numpy()
    price = (totals.revenue / totals.quantity.replace(0, np.nan)).fillna(0).to_numpy()
    actual = target.groupby("product").revenue.sum().reindex(products, fill_value=0)
    np.testing.assert_allclose(
        actual.to_numpy() * 10_000, group.actual_units, atol=0.01, rtol=0
    )
    bulk_lines = target.loc[repeated_bulk_mask(target, qualified)]
    quantity = (
        bulk_lines.groupby("product").quantity.sum().reindex(products, fill_value=0)
    )
    known_future_value = quantity.to_numpy() * price * 10_000
    scenario = group.hurdle_units.to_numpy() * (1 - share) + known_future_value
    return scenario, bulk_lines.revenue.sum()


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    invoices = load_invoices(sales, rows["product"].unique())
    quantities = {}
    for month, group in rows.groupby("month", sort=True):
        diagnostic, amount = measure(invoices, pd.Timestamp(month), group)
        rows.loc[group.index, "scenario_units"] = diagnostic
        quantities[month] = amount
    selection = rows.month.le(SELECTION_END)
    for name, group in rows.groupby(np.where(selection, "selection", "historical")):
        reference, _ = score(group.actual_units, group.hurdle_units)
        wape, bias = score(group.actual_units, group.scenario_units)
        share = (
            100
            * sum(quantities[month] for month in group.month.unique())
            / (group.actual_units.sum() / 10_000)
        )
        print(
            f"{name}: reference {reference:.4f}, hindsight {wape:.4f}, "
            f"bias {bias:+.4f}, matching bulk revenue share {share:.4f}%"
        )
    rows[[*KEYS, "actual_units", "hurdle_units", "scenario_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
