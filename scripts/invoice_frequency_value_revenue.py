"""Evaluate separate invoice frequency and order value forecasts after day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def invoice_counts(sales_path, products, dates):
    rows = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "invoice_no"],
        dtype={"product_id": str, "invoice_no": str},
    )
    rows = rows[rows.product_id.isin(products)]
    return (
        rows.groupby(["product_id", "sale_date"])
        .invoice_no.nunique()
        .unstack(fill_value=0)
        .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
        .to_numpy()
    )


def build(sales, counts, dates, month):
    issue = dates.get_loc(month.start_time)
    cut = issue + 7
    end = issue + month.days_in_month
    features, scale, observed, revenue = build_month(sales, dates, issue, 7)
    count_scale = np.maximum(1, counts[:, max(0, cut - 84) : cut].sum(axis=1) / 3)
    invoice_value = scale / count_scale
    activity = [np.log1p(count_scale), np.log1p(invoice_value)]
    for start, stop in (
        (issue, cut),
        (cut - 14, cut),
        (cut - 28, cut),
        (cut - 56, cut),
        (cut - 84, cut),
    ):
        start = max(0, start)
        recent = counts[:, start:stop].sum(axis=1)
        amount = sales["revenue"][:, start:stop].sum(axis=1)
        typical = (amount + invoice_value) / (recent + 1)
        activity.extend([recent / count_scale, typical / invoice_value])
    return (
        np.column_stack([features, *activity]),
        count_scale,
        invoice_value,
        observed,
        counts[:, cut:end].sum(axis=1),
        revenue,
    )


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    daily = invoice_counts(sales_path, products, dates)
    history = []
    candidates = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        future, count_scale, invoice_value, observed, count, revenue = build(
            sales, daily, dates, month
        )
        current = rows.month.eq(str(month))
        if current.any():
            features, weight, price, target_count, target_total = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            np.testing.assert_allclose(
                observed + revenue, rows.loc[current, "actual"], atol=1e-4
            )
            params = {
                "objective": "reg:squarederror",
                "max_depth": 4,
                "eta": 0.05,
                "nthread": 3,
                "seed": 42,
            }
            inputs = xgb.DMatrix(future, nthread=3)
            valid = target_count > 0
            observed_value = target_total[valid] / target_count[valid]
            amount_fit = xgb.DMatrix(
                features[valid],
                label=np.log1p(observed_value / price[valid]),
                weight=weight[valid],
                nthread=3,
            )
            value_model = xgb.train(params, amount_fit, 110)
            normalized_value = np.maximum(0, np.expm1(value_model.predict(inputs)))
            for objective in ("reg:squarederror", "reg:tweedie"):
                response = target_count / weight
                count_params = {**params, "objective": objective}
                if objective == "reg:squarederror":
                    response = np.log1p(response)
                else:
                    count_params["tweedie_variance_power"] = 1.4
                count_model = xgb.train(
                    count_params,
                    xgb.DMatrix(features, label=response, weight=weight, nthread=3),
                    110,
                )
                normalized_frequency = count_model.predict(inputs)
                if objective == "reg:squarederror":
                    normalized_frequency = np.expm1(normalized_frequency)
                predicted_count = np.maximum(0, normalized_frequency) * count_scale
                baseline = rows.loc[current, "forecast"].to_numpy() - observed
                alternate = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
                for beta in (0, 0.5, 1):
                    raw = (
                        predicted_count
                        * invoice_value
                        * (1 + beta * (normalized_value - 1))
                    )
                    normalized = raw * baseline.sum() / raw.sum()
                    for label, pred in (
                        ("raw", raw),
                        ("allocated", normalized),
                        ("blend", (normalized + alternate) / 2),
                    ):
                        name = (objective[4:], beta, label)
                        candidates.setdefault(name, np.empty(len(rows)))[current] = (
                            observed + pred
                        )
            print(month, flush=True)
        history.append((future, count_scale, invoice_value, count, revenue))
    select = rows.month.le("2011-05")
    for name, prediction in candidates.items():
        rows["_".join(map(str, name))] = prediction
        error = prediction - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (select, ~select)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("sales_path", "source", "output"):
        parser.add_argument(argument, type=Path)
    evaluate(**vars(parser.parse_args()))
