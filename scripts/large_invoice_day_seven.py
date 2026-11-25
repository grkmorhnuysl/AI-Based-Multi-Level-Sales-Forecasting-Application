"""Separate regular and large-invoice revenue at the same seventh-day issue date."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = pd.Index(rows["product"].unique())
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    invoices = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "invoice_no", "revenue"],
        dtype={"product_id": str, "invoice_no": str},
    )
    invoices = invoices[invoices.product_id.isin(products)]
    invoices = invoices.groupby(
        ["product_id", "sale_date", "invoice_no"], as_index=False
    ).revenue.sum()
    invoices["date"] = pd.to_datetime(invoices.sale_date)
    predictions = {}
    previous = []
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        issue = dates.get_loc(month.start_time)
        features, scale, observed, actual = build_month(sales, dates, issue, 7)
        cutoff = month.start_time + pd.Timedelta(days=7)
        first = month.start_time - pd.Timedelta(days=180)
        historical = invoices[invoices.date.ge(first) & invoices.date.lt(cutoff)]
        cap = historical.groupby("product_id").revenue.quantile(0.9).clip(lower=20)
        amounts = invoices[
            invoices.date.ge(first) & invoices.date.lt((month + 1).start_time)
        ].copy()
        amounts["excess"] = (
            amounts.revenue - amounts.product_id.map(cap).fillna(20)
        ).clip(lower=0)
        additional = []
        for days in (7, 28, 84, 180):
            eligible = amounts[
                amounts.date.ge(cutoff - pd.Timedelta(days=days))
                & amounts.date.lt(cutoff)
            ]
            stats = eligible.groupby("product_id").agg(
                excess=("excess", "sum"), count=("invoice_no", "size")
            )
            stats = stats.reindex(products, fill_value=0)
            additional.extend(
                [stats.excess.to_numpy() / scale, np.log1p(stats["count"].to_numpy())]
            )
        enriched = np.column_stack([features, *additional])
        large = (
            amounts.loc[amounts.date.ge(cutoff)]
            .groupby("product_id")
            .excess.sum()
            .reindex(products, fill_value=0)
            .to_numpy()
        )
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                observed + actual, rows.loc[current, "actual"], atol=1e-4
            )
            x, weights, ordinary, exceptional = [
                np.concatenate(values) for values in zip(*previous, strict=True)
            ]
            params = {
                "objective": "reg:squarederror",
                "max_depth": 4,
                "eta": 0.06,
                "seed": 42,
                "nthread": 3,
            }
            prediction = []
            for labels in (ordinary, exceptional):
                fit = xgb.DMatrix(x, label=np.log1p(labels), weight=weights, nthread=3)
                model = xgb.train(params, fit, 100)
                pred = model.predict(xgb.DMatrix(enriched, nthread=3))
                prediction.append(np.maximum(0, np.expm1(pred)) * scale)
            base = rows.loc[current, "forecast"].to_numpy() - observed
            incumbent = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for multiplier in (0.5, 1, 1.5):
                total = prediction[0] + multiplier * prediction[1]
                allocated = total * base.sum() / total.sum()
                for label, prediction_remainder in (
                    ("raw", total),
                    ("allocated", allocated),
                    ("blend", (allocated + incumbent) / 2),
                ):
                    name = f"{label}_{multiplier}"
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        observed + prediction_remainder
                    )
            print(month, flush=True)
        previous.append(
            (enriched, scale, np.maximum(0, actual - large) / scale, large / scale)
        )
    selection = rows.month.le("2011-05")
    for name, pred in predictions.items():
        rows[name] = pred
        error = pred - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, ~selection)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
