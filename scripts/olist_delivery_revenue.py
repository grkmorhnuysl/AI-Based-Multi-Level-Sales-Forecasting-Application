"""Evaluate as-of order features on Olist product value by delivery month (BRL)."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

PURCHASE = "order_purchase_timestamp"
DELIVERED = "order_delivered_customer_date"
EXPECTED = "order_estimated_delivery_date"


def load(directory):
    orders = pd.read_csv(
        directory / "olist_orders_dataset.csv.gz",
        parse_dates=[PURCHASE, DELIVERED, EXPECTED],
        usecols=["order_id", PURCHASE, DELIVERED, EXPECTED],
    )
    items = pd.read_csv(
        directory / "olist_order_items_dataset.csv.gz",
        usecols=["order_id", "order_item_id", "product_id", "price"],
    )
    if items.duplicated(["order_id", "order_item_id"]).any():
        raise ValueError("Duplicate order items")
    if (items.price <= 0).any() or items.price.isna().any():
        raise ValueError("Expected positive item prices")
    result = items.merge(
        orders, on="order_id", validate="many_to_one", how="left", indicator=True
    )
    if result._merge.ne("both").any() or result[PURCHASE].isna().any():
        raise ValueError("Every item needs an order with a purchase timestamp")
    if (result[DELIVERED] < result[PURCHASE]).any():
        raise ValueError("Delivery precedes purchase")
    print("Input orders", len(orders), "items", len(items))
    return result


def aggregate(rows, products, field="price"):
    grouped = rows.groupby("product_id")[field]
    summary = grouped.size() if field == "order_id" else grouped.sum()
    return summary.reindex(products, fill_value=0).to_numpy(dtype=float)


def build_example(rows, products, month):
    start = month.start_time
    cutoff = start + pd.Timedelta(days=7)
    end = (month + 1).start_time
    delivered = rows[DELIVERED]
    purchase = rows[PURCHASE]
    expected = rows[EXPECTED]
    observed = aggregate(rows[delivered.ge(start) & delivered.lt(cutoff)], products)
    actual = aggregate(rows[delivered.ge(start) & delivered.lt(end)], products)
    recent = []
    for days in (28, 56, 84):
        window = rows[
            delivered.ge(cutoff - pd.Timedelta(days=days)) & delivered.lt(cutoff)
        ]
        recent.append(aggregate(window, products) * 28 / days)
    scale = np.maximum(5, recent[-1])
    features = np.column_stack(
        [np.log1p(scale), observed / scale, *(values / scale for values in recent)]
    )
    # Purchase may be known before closure. Final order status is not used.
    pending = purchase.lt(cutoff) & (delivered.isna() | delivered.ge(cutoff))
    due = rows[pending & expected.lt(end)]
    overdue = rows[pending & expected.lt(cutoff)]
    future = rows[pending & expected.ge(end)]
    booked = aggregate(due, products)
    enriched = np.column_stack(
        [
            features,
            booked / scale,
            aggregate(overdue, products) / scale,
            aggregate(future, products) / scale,
            np.log1p(aggregate(due, products, "order_id")),
        ]
    )
    return features, enriched, scale, observed, actual, booked


def scores(rows, forecast):
    error = rows[forecast] - rows.actual
    return (
        100 * error.abs().sum() / rows.actual.sum(),
        100 * error.sum() / rows.actual.sum(),
    )


def evaluate(directory, output):
    rows = load(directory)
    training = rows[rows[DELIVERED].between("2017-01-01", "2017-06-30 23:59:59")]
    products = training.groupby("product_id").price.sum().nlargest(500).index
    data = rows[rows.product_id.isin(products)]
    prior = []
    frames = []
    for month in pd.period_range("2017-02", "2018-07", freq="M"):
        common, enriched, scale, observed, actual, booked = build_example(
            data, products, month
        )
        print(month, "gross delivered", round(actual.sum(), 2), flush=True)
        if month >= pd.Period("2017-07"):
            fit, order_fit, weights, targets = [
                np.concatenate(block) for block in zip(*prior, strict=True)
            ]
            result = pd.DataFrame(
                {
                    "month": str(month),
                    "product": products,
                    "observed": observed,
                    "actual": actual,
                    "due_open_brl": booked,
                }
            )
            for name, train_x, future_x in (
                ("without_orders", fit, common),
                ("with_orders", order_fit, enriched),
            ):
                for quantile in (0, 0.5, 0.65):
                    params = {
                        "objective": "reg:quantileerror",
                        "quantile_alpha": quantile,
                        "eta": 0.05,
                        "max_depth": 3,
                        "nthread": 2,
                        "seed": 42,
                    }
                    labels = targets
                    if quantile == 0:
                        params.pop("quantile_alpha")
                        params["objective"] = "reg:squarederror"
                        labels = np.log1p(targets)
                    model = xgb.train(
                        params,
                        xgb.DMatrix(train_x, label=labels, weight=weights, nthread=2),
                        100,
                    )
                    pred = model.predict(xgb.DMatrix(future_x, nthread=2))
                    if quantile == 0:
                        pred = np.expm1(pred)
                    result[f"{name}_{quantile}"] = observed + scale * np.maximum(
                        0, pred
                    )
            frames.append(result)
        prior.append((common, enriched, scale, (actual - observed) / scale))
    report = pd.concat(frames, ignore_index=True)
    select = report.month <= "2018-03"
    for name in ("without_orders", "with_orders"):
        candidates = [f"{name}_{q}" for q in (0, 0.5, 0.65)]
        best = min(
            candidates,
            key=lambda col: (
                abs(scores(report[select], col)[1]) > 5,
                scores(report[select], col)[0],
            ),
        )
        for col in candidates:
            print(
                col,
                "selected",
                col == best,
                "selection",
                scores(report[select], col),
                "test",
                scores(report[~select], col),
            )
    report.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    evaluate(**vars(parser.parse_args()))
