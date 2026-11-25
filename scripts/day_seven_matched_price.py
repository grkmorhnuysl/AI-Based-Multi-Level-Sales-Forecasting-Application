"""Backtest matched-buyer and matched-order-size price signals at day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def load_prices(path, products):
    lines = pd.read_csv(
        path,
        usecols=["sale_date", "product_id", "customer_id", "quantity", "unit_price"],
        dtype={"product_id": str, "customer_id": str},
        parse_dates=["sale_date"],
    )
    lines = lines[lines.product_id.isin(products)].copy()
    lines["lot"] = np.log2(lines.quantity.to_numpy()).astype(int)
    lines["log_price"] = np.log(lines.unit_price)
    return lines


def price_features(lines, products, month):
    cut = month.start_time + pd.Timedelta(days=7)
    week = lines[
        lines.sale_date.between(cut - pd.Timedelta(days=7), cut, inclusive="left")
    ]
    prior = lines[
        lines.sale_date.between(
            cut - pd.Timedelta(days=91), cut - pd.Timedelta(days=7), inclusive="left"
        )
    ]
    signals = []
    prior_week = prior[prior.sale_date.ge(cut - pd.Timedelta(days=35))]
    for recent in (week, pd.concat([week, prior_week])):
        for keys in (["product_id", "lot"], ["product_id", "lot", "customer_id"]):
            reference = (
                prior
                if recent is week
                else prior[prior.sale_date.lt(cut - pd.Timedelta(days=35))]
            )
            regular = reference.groupby(keys).log_price.median().rename("regular")
            matched = recent.join(regular, on=keys, how="inner")
            matched = matched.assign(delta=matched.log_price - matched.regular)
            by_product = matched.groupby("product_id").delta
            signals.append(by_product.median().reindex(products).to_numpy())
            signals.append(np.log1p(by_product.size().reindex(products, fill_value=0)))
            discount = (
                matched[matched.delta < -0.05].groupby("product_id").quantity.sum()
            )
            volume = recent.groupby("product_id").quantity.sum()
            signals.append((discount / volume).reindex(products).fillna(0).to_numpy())
    first = week.groupby("product_id").unit_price.median()
    usual = prior.groupby("product_id").unit_price.median()
    signals.append(np.log(first / usual).reindex(products).to_numpy())
    return np.column_stack(signals)


def export_features(rows, products, lines, output):
    data = []
    for month in rows.month.unique():
        values = price_features(lines, products, pd.Period(month, freq="M"))
        missing = ~np.isfinite(values[:, [0, 3, 6, 9, 12]])
        data.append(np.column_stack([np.nan_to_num(values, nan=0.0), missing]))
    features = np.concatenate(data)
    for index, column in enumerate(features.T):
        rows[f"matched_price_{index}"] = column
    rows.to_csv(output, index=False, mode="x")


def quantity_at_prior_price(sales, cutoff, end, price_days=84):
    prior = slice(max(0, cutoff - price_days), cutoff)
    sold = sales["quantity"][:, prior].sum(axis=1)
    fallback = np.zeros(len(sold))
    if price_days < 84:
        broader = slice(max(0, cutoff - 84), cutoff)
        older = sales["quantity"][:, broader].sum(axis=1)
        fallback = np.divide(
            sales["revenue"][:, broader].sum(axis=1),
            older,
            out=fallback,
            where=older > 0,
        )
    price = np.divide(
        sales["revenue"][:, prior].sum(axis=1),
        sold,
        out=fallback,
        where=sold > 0,
    )
    return sales["quantity"][:, cutoff:end].sum(axis=1) * price


def evaluate(sales_path, source, output, quantity=False, features_only=False):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    lines = load_prices(sales_path, products)
    if features_only:
        export_features(rows, products, lines, output)
        return
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        begin = dates.get_loc(month.start_time)
        common, scale, known, target = build_month(sales, dates, begin, 7)
        features = np.column_stack([common, price_features(lines, products, month)])
        fitted_target = target
        if quantity:
            end = begin + month.days_in_month
            fitted_target = quantity_at_prior_price(sales, begin + 7, end)
        current = rows.month.eq(str(month))
        if current.any():
            old, width, previous = [
                np.concatenate(parts) for parts in zip(*history, strict=True)
            ]
            np.testing.assert_allclose(
                known + target, rows.loc[current, "actual"], atol=1e-4
            )
            ref = rows.loc[current, "forecast"].to_numpy() - known
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
            for level in (2, 4):
                for with_prices in (False, True):
                    columns = features.shape[1] if with_prices else common.shape[1]
                    fit = xgb.DMatrix(
                        old[:, :columns],
                        label=np.log1p(previous),
                        weight=width,
                        nthread=3,
                    )
                    future = xgb.DMatrix(features[:, :columns], nthread=3)
                    model = xgb.train(
                        {
                            "objective": "reg:squarederror",
                            "max_depth": level,
                            "eta": 0.055,
                            "min_child_weight": 300,
                            "nthread": 3,
                            "seed": 42,
                        },
                        fit,
                        110,
                    )
                    raw = scale * np.maximum(0, np.expm1(model.predict(future)))
                    adjusted = raw * ref.sum() / raw.sum()
                    for name, pred in (
                        ("raw", raw),
                        ("allocated", adjusted),
                        ("blend", (adjusted + anchor) / 2),
                    ):
                        tag = f"d{level}_price{with_prices}_{name}"
                        predictions.setdefault(tag, np.empty(len(rows)))[current] = (
                            known + pred
                        )
            print(month, flush=True)
        history.append((features, scale, fitted_target / scale))
    selection = rows.month.le("2011-05")
    for name, forecast in predictions.items():
        rows[name] = forecast
        error = forecast - rows.actual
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
    parser.add_argument("--quantity", action="store_true")
    parser.add_argument(
        "--features-only",
        action="store_true",
        help="Export matched price features for the other forecasters",
    )
    evaluate(**vars(parser.parse_args()))
