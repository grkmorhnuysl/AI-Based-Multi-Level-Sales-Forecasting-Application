"""Forecast remaining monthly sales from repeat buyers' observed basket cadence."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def evaluate(sales_path, source):
    rows = pd.read_csv(source, dtype={"product": str})
    frame = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
    ).dropna(subset=["customer_id"])
    frame = frame[frame.product_id.isin(rows["product"])].assign(
        month=lambda x: x.sale_date.str[:7]
    )
    keys = ["customer_id", "product_id"]
    sales = frame.groupby(["month", *keys]).revenue.sum()
    month_counts = sales.groupby("month").sum()
    early_sales = (
        frame[frame.sale_date.str[8:10] <= "07"].groupby(["month", *keys]).revenue.sum()
    )
    candidates = {}
    for month, group in rows.groupby("month"):
        history = month_counts.loc[month_counts.index < month]
        old = sales.loc[history.index[-6:]].reset_index()
        weight = {
            key: 0.82**lag for lag, key in enumerate(reversed(history.index[-6:]))
        }
        old["weighted"] = old.revenue * old.month.map(weight)
        repeat = old.groupby(keys).agg(
            typical=("weighted", "sum"), active=("month", "size")
        )
        repeat = repeat[repeat.active >= 2].copy()
        repeat["typical"] /= sum(weight.values())
        early = early_sales.loc[month]
        repeat["early"] = early.reindex(repeat.index, fill_value=0)
        expected = repeat.typical.groupby(level="product_id").sum()
        planned = repeat.early.groupby(level="product_id").sum()
        full_early = early.groupby(level="product_id").sum()
        for deduction in (0.25, 0.5, 1):
            estimated = (repeat.typical - deduction * repeat.early).clip(lower=0)
            demand = estimated.groupby(level="product_id").sum()
            remaining = group.forecast - group.observed
            regular = group["product"].map(expected).fillna(0)
            visible = group["product"].map(planned).fillna(0)
            known = group["product"].map(full_early).fillna(0)
            estimate = group["product"].map(demand).fillna(0)
            cohort_factor = remaining.sum() / history.tail(3).mean()
            correction = cohort_factor * (estimate - 0.75 * regular) - 0.25 * (
                visible - 0.5 * known
            )
            for share in (0.25, 0.5, 1):
                corrected = (remaining + share * correction).clip(lower=0)
                adjusted = (
                    group.observed + corrected * remaining.sum() / corrected.sum()
                )
                candidates.setdefault((deduction, share), np.empty(len(rows)))[
                    group.index
                ] = adjusted
    select = rows.month <= "2011-05"
    for key, values in candidates.items():
        error = values - rows.actual
        print(
            key,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (select, ~select)
            ],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales_path", "source"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
