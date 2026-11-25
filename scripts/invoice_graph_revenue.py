"""Forecast seventh-day SKU revenue using historical invoice co-purchases."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales
from scipy.sparse import csr_matrix


def invoice_pairs(path, products):
    rows = pd.read_csv(
        path,
        usecols=["sale_date", "invoice_no", "product_id"],
        dtype={"invoice_no": str, "product_id": str},
    )
    rows = rows[rows.product_id.isin(products)].drop_duplicates()
    return rows


def neighbors(invoices, products, issue):
    cutoff = issue + pd.Timedelta(days=7)
    start = cutoff - pd.Timedelta(days=180)
    rows = invoices[
        invoices.sale_date.ge(str(start.date()))
        & invoices.sale_date.lt(str(cutoff.date()))
    ]
    codes, ids = pd.factorize(rows.invoice_no)
    items = products.get_indexer(rows.product_id)
    purchases = csr_matrix(
        (np.ones(len(rows)), (codes, items)), shape=(len(ids), len(products))
    )
    support = np.asarray(purchases.sum(axis=0)).ravel()
    count = (purchases.T @ purchases).toarray()
    count /= np.sqrt((support[:, None] + 10) * (support[None, :] + 10))
    np.fill_diagonal(count, 0)
    top = np.argpartition(count, -15, axis=1)[:, -15:]
    weights = np.take_along_axis(count, top, axis=1)
    weights /= np.maximum(1e-12, weights.sum(axis=1, keepdims=True))
    return top, weights


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = pd.Index(rows["product"].unique())
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    invoices = invoice_pairs(sales_path, products)
    history = []
    candidates = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        issue = dates.get_loc(month.start_time)
        features, scale, observed, target = build_month(sales, dates, issue, 7)
        top, weights = neighbors(invoices, products, month.start_time)
        signal = []
        for start, stop in (
            (issue, issue + 7),
            (issue - 7, issue),
            (max(0, issue - 28), issue),
            (max(0, issue - 56), issue),
        ):
            revenue = sales["revenue"][:, start:stop].sum(axis=1)
            signal.append(np.sum(weights * (revenue / scale)[top], axis=1))
        enriched = np.column_stack([features, *signal])
        current = rows.month.eq(str(month))
        if current.any():
            train_features, train_scale, train_y = [
                np.concatenate(parts) for parts in zip(*history, strict=True)
            ]
            np.testing.assert_allclose(
                observed + target, rows.loc[current, "actual"], atol=1e-4
            )
            base = rows.loc[current, "forecast"].to_numpy() - observed
            alternate = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for objective in ("reg:squarederror", "reg:tweedie", "reg:absoluteerror"):
                params = {
                    "objective": objective,
                    "max_depth": 4,
                    "eta": 0.05,
                    "nthread": 4,
                    "seed": 42,
                }
                response = train_y
                if objective == "reg:squarederror":
                    response = np.log1p(response)
                elif objective == "reg:tweedie":
                    params["tweedie_variance_power"] = 1.5
                model = xgb.train(
                    params,
                    xgb.DMatrix(
                        train_features, label=response, weight=train_scale, nthread=4
                    ),
                    120,
                )
                raw = model.predict(xgb.DMatrix(enriched, nthread=4))
                if objective == "reg:squarederror":
                    raw = np.expm1(raw)
                pred = np.maximum(0, raw) * scale
                allocation = pred * base.sum() / pred.sum()
                for suffix, result in (
                    ("raw", pred),
                    ("allocated", allocation),
                    ("blend", (allocation + alternate) / 2),
                ):
                    name = objective[4:] + "_" + suffix
                    candidates.setdefault(name, np.empty(len(rows)))[current] = (
                        observed + result
                    )
            print(month, flush=True)
        history.append((enriched, scale, target / scale))
    select = rows.month.le("2011-05")
    for name, forecast in candidates.items():
        rows[name] = forecast
        error = forecast - rows.actual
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
