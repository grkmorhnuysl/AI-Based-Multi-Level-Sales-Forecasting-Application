"""Test customer concentration as a day-seven product-demand signal."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_reorder_timing import customer_visits
from product_month_start_revenue import build_month, load_sales


def concentration(visits, products, cutoff):
    first = cutoff - pd.Timedelta(days=7)
    recent = visits[visits.sale_date.ge(first) & visits.sale_date.lt(cutoff)]
    previous = visits[
        visits.sale_date.ge(first - pd.Timedelta(days=84)) & visits.sale_date.lt(first)
    ]
    columns = []
    for panel in (recent, previous, pd.concat([recent, previous])):
        shoppers = panel.groupby(["product_id", "customer_id"]).revenue.sum()
        grouped = shoppers.groupby(level="product_id")
        dollars = grouped.sum().reindex(products, fill_value=0).to_numpy()
        peak = grouped.max().reindex(products, fill_value=0).to_numpy()
        spread = (
            shoppers.pow(2)
            .groupby(level="product_id")
            .sum()
            .reindex(products, fill_value=0)
            .to_numpy()
        )
        number = grouped.size().reindex(products, fill_value=0)
        columns.extend(
            [
                peak / np.maximum(1, dollars),
                np.sqrt(spread) / np.maximum(1, dollars),
                np.log1p(number),
                np.log1p(peak),
            ]
        )
    prior_buyers = (
        previous.groupby(["product_id", "customer_id"]).revenue.sum().reset_index()
    )
    leaders = (
        prior_buyers.sort_values("revenue", ascending=False)
        .drop_duplicates("product_id")
        .set_index("product_id")
        .customer_id
    )
    dominant = recent[recent.customer_id.eq(recent.product_id.map(leaders))]
    volume = recent.groupby("product_id").revenue.sum().reindex(products, fill_value=0)
    repeated_leader = (
        dominant.groupby("product_id").revenue.sum().reindex(products, fill_value=0)
    )
    columns.append(repeated_leader.to_numpy() / np.maximum(1, volume.to_numpy()))
    return np.column_stack(columns)


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    visits = customer_visits(sales_path, products)
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        common, scale, known, actual = build_month(sales, dates, start, 7)
        features = np.column_stack(
            [
                common,
                concentration(
                    visits, products, month.start_time + pd.Timedelta(days=7)
                ),
            ]
        )
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(known, rows.loc[current, "observed"], atol=1e-4)
            np.testing.assert_allclose(
                known + actual, rows.loc[current, "actual"], atol=1e-4
            )
            old, weight, target = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            target_total = (rows.loc[current, "forecast"].to_numpy() - known).sum()
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
            for include in (False, True):
                width = features.shape[1] if include else common.shape[1]
                model = xgb.train(
                    {
                        "objective": "reg:squarederror",
                        "max_depth": 4,
                        "eta": 0.055,
                        "min_child_weight": 300,
                        "nthread": 3,
                        "seed": 42,
                    },
                    xgb.DMatrix(
                        old[:, :width], label=np.log1p(target), weight=weight, nthread=3
                    ),
                    110,
                )
                raw = (
                    np.maximum(
                        0,
                        np.expm1(
                            model.predict(xgb.DMatrix(features[:, :width], nthread=3))
                        ),
                    )
                    * scale
                )
                allocated = raw * target_total / raw.sum()
                for tag, pred in (
                    ("allocated", allocated),
                    ("blend", (allocated + anchor) / 2),
                ):
                    name = f"concentration_{include}_{tag}"
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        known + pred
                    )
            print(month, flush=True)
        history.append((features, scale, actual / scale))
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
    evaluate(**vars(parser.parse_args()))
