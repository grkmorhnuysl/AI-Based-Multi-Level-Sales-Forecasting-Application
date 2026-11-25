"""Summarize monthly selection errors and inspect invoices behind the largest misses."""

import argparse
from pathlib import Path

import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("errors", type=Path)
    parser.add_argument("sales", type=Path)
    args = parser.parse_args()
    rows = pd.read_csv(args.errors, dtype={"product": str})
    assert not rows.duplicated(["product", "month"]).any()
    assert len(rows) == 14418 and rows["product"].nunique() == 2403
    total = rows.actual_units.sum()
    for column in ["month", "segment", "high_volume"]:
        for key, group in rows.groupby(column):
            absolute = group.absolute_error_units.sum()
            print(
                key,
                len(group),
                "GBP",
                round(absolute / 10000, 2),
                "points",
                round(100 * absolute / total, 3),
                "WAPE",
                round(100 * absolute / group.actual_units.sum(), 3),
            )
    print(
        "overall WAPE",
        100 * rows.absolute_error_units.sum() / total,
        "bias",
        100 * rows.error_units.sum() / total,
    )
    largest = rows.nlargest(10, "absolute_error_units")
    sales = pd.read_csv(
        args.sales,
        usecols=["product_id", "sale_date", "invoice_no", "revenue"],
        dtype={"product_id": str, "invoice_no": str},
    )
    sales["month"] = sales.sale_date.str[:7]
    orders = sales.groupby(["product_id", "month", "invoice_no"]).revenue.sum()
    maximum = orders.groupby(level=[0, 1]).max()
    audit = rows.join(maximum.rename("largest_invoice"), on=["product", "month"])
    active = orders.groupby(level=[0, 1]).size().unstack(fill_value=0)
    for month in sorted(rows.month.unique()):
        history = active.loc[:, active.columns < month].iloc[:, -3:]
        regular = history.index[history.gt(0).all(axis=1)]
        current = audit.month == month
        audit.loc[current & audit["product"].isin(regular), "segment"] = (
            "regular_3_months"
        )
    for segment, group in audit.groupby("segment"):
        print(
            "activity",
            segment,
            len(group),
            "points",
            100 * group.absolute_error_units.sum() / total,
        )
    # Retrospective concentration diagnostic, never used as a forecast input.
    for label, subset in audit.groupby(audit.error_units < 0):
        print(
            "underforecast",
            label,
            "WAPE points",
            100 * subset.absolute_error_units.sum() / total,
        )
    concentrated = audit[
        (audit.error_units < 0)
        & (audit.largest_invoice * 10000 >= 0.5 * audit.actual_units)
    ]
    print(
        "underforecast with one invoice >= half of revenue",
        len(concentrated),
        "WAPE points",
        100 * concentrated.absolute_error_units.sum() / total,
    )
    for row in largest.itertuples():
        subset = sales[
            (sales.product_id == row.product)
            & sales.sale_date.str.startswith(row.month)
        ]
        orders = subset.groupby("invoice_no").revenue.sum()
        print(
            row.product,
            row.month,
            row.error_units / 10000,
            len(orders),
            round(orders.max(), 2) if len(orders) else 0,
            row.actual_units / 10000,
        )


if __name__ == "__main__":
    main()
