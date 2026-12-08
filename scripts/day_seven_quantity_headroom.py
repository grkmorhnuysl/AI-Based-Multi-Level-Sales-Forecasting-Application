"""Quantify the value of future quantities in a hindsight-only diagnostic."""

import argparse
from pathlib import Path

import pandas as pd
from verify_day_seven_target import read_panel


def run(source, sales_path):
    panel = read_panel(source, "pooled")
    sales = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "quantity", "revenue"],
        dtype={"product_id": str},
        parse_dates=["sale_date"],
    )
    remaining = panel.pooled - panel.observed
    rank = remaining.groupby(panel.month).rank(method="first", ascending=False)
    for month, rows in panel.groupby("month"):
        start = pd.Timestamp(month)
        cutoff = start + pd.Timedelta(days=7)
        end = start + pd.offsets.MonthBegin(1)
        earlier = sales.sale_date.between(cutoff - pd.Timedelta(days=84), cutoff, inclusive="left")
        history = sales.loc[earlier].groupby("product_id")[["quantity", "revenue"]].sum()
        price = history.revenue / history.quantity
        later = sales.sale_date.between(cutoff, end, inclusive="left")
        quantity = sales.loc[later].groupby("product_id").quantity.sum()
        value = rows["product"].map(quantity).fillna(0) * rows["product"].map(price)
        panel.loc[rows.index, "hindsight"] = value.fillna(remaining.loc[rows.index])
    total = panel.actual.sum()
    delta = panel.hindsight - remaining
    print("Hindsight only: uses quantities recorded after day seven")
    for count in (50, 100, 200, 481):
        for weight in (0.25, 0.5):
            error = panel.pooled + weight * delta.where(rank.le(count), 0) - panel.actual
            print(count, weight, 100 * error.abs().sum() / total, 100 * error.sum() / total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("sales_path", type=Path)
    run(**vars(parser.parse_args()))
