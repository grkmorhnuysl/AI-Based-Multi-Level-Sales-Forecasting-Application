"""Use dated return and cancellation amounts as separate lagged features."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales


def patterns(revenue, returns, cut):
    columns = []
    for begin, end in (
        (cut - 7, cut),
        (cut - 35, cut - 7),
        (cut - 91, cut - 7),
        (cut - 175, cut - 7),
    ):
        cancel = returns[:, begin:end]
        spend = revenue[:, begin:end].sum(axis=1)
        columns.extend(
            [
                np.log1p(cancel.sum(axis=1) / (10 + spend)),
                np.log1p((cancel > 0).sum(axis=1)),
                np.log1p(cancel.max(axis=1) / (10 + spend)),
            ]
        )
    dates = np.arange(cut - 168, cut)
    event = np.where(returns[:, cut - 168 : cut] > 0, dates, cut - 169).max(axis=1)
    columns.append(np.log1p(cut - 1 - event))
    return np.column_stack(columns)


def evaluate(sales_path, return_path, reference, output):
    panel = pd.read_csv(reference, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    revenue = load_sales(sales_path, products, dates)["revenue"]
    raw = pd.read_csv(
        return_path,
        dtype={"product_id": str},
        usecols=["sale_date", "product_id", "return_value"],
    )
    returns = (
        raw.pivot(index="product_id", columns="sale_date", values="return_value")
        .reindex(index=products, columns=dates.strftime("%Y-%m-%d"))
        .fillna(0)
        .to_numpy()
    )
    data = np.empty((len(panel), 13))
    for month, rows in panel.groupby("month"):
        start = dates.get_loc(pd.Timestamp(f"{month}-01"))
        cut = start + 7
        np.testing.assert_allclose(
            revenue[:, start:cut].sum(axis=1), rows.observed, atol=1e-4
        )
        data[rows.index] = patterns(revenue, returns, cut)
    for index, values in enumerate(data.T):
        panel[f"return_pattern_{index}"] = values
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "return_path", "reference", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
