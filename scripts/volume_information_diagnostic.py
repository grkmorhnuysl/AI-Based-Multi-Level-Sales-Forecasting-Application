"""Measure the diagnostic value of future volumes using only historical unit values."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def evaluate(errors, sales):
    rows = pd.read_csv(errors, dtype={"product": str})
    frame = pd.read_csv(
        sales,
        usecols=["sale_date", "product_id", "quantity", "invoice_no", "revenue"],
        dtype={"product_id": str, "invoice_no": str},
    )
    monthly = (
        frame.assign(month=frame.sale_date.str[:7])
        .groupby(["product_id", "month"])
        .agg(
            quantity=("quantity", "sum"),
            invoices=("invoice_no", "nunique"),
            revenue=("revenue", "sum"),
        )
    )
    print("Diagnostic only. Volumes below are observed after the forecast date.")
    for field in ["invoices", "quantity"]:
        observed = monthly[field].unstack(fill_value=0)
        value = monthly.revenue.unstack(fill_value=0)
        signed, absolute, total = 0, 0, 0
        for month, group in rows.groupby("month"):
            prior = value.columns[value.columns < month][-3:]
            denominator = observed[prior].sum(axis=1)
            older = value.columns[value.columns < month]
            fallback = value[older].sum(axis=1) / observed[older].sum(axis=1).replace(
                0, np.nan
            )
            rate = (value[prior].sum(axis=1) / denominator.replace(0, np.nan)).fillna(
                fallback
            )
            forecast = group["product"].map(observed[month] * rate)
            if forecast.isna().any():
                raise ValueError("Missing historical product rate")
            actual = group.actual_units / 10000
            err = forecast - actual
            total += actual.sum()
            signed += err.sum()
            absolute += err.abs().sum()
        print(field, "WAPE", 100 * absolute / total, "bias", 100 * signed / total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("errors", "sales"):
        parser.add_argument(argument, type=Path)
    evaluate(**vars(parser.parse_args()))
