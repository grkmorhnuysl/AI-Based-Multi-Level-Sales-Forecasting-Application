"""Learn customer-product repeat-purchase probabilities using closed months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_reorder_timing import customer_visits
from product_month_start_revenue import build_month, load_sales

KEYS = ["product_id", "customer_id"]


def pair_features(visits, cutoff):
    known = visits[
        visits.sale_date.ge(cutoff - pd.Timedelta(days=365))
        & visits.sale_date.lt(cutoff)
    ]
    groups = known.groupby(KEYS)
    pairs = groups.agg(
        frequency=("sale_date", "size"),
        last=("sale_date", "max"),
        median_gap=("interval", "median"),
        average_gap=("interval", "mean"),
        variability=("interval", "std"),
        amount=("revenue", "median"),
    )
    pairs = pairs[pairs.frequency.ge(3)].copy()
    pairs["age"] = (cutoff - pairs["last"]).dt.days
    pairs["elapsed_relative"] = pairs.age / pairs.median_gap.clip(lower=1)
    pairs["early_transaction"] = pairs.age.le(7).astype(float)
    demand_28 = (
        known[known.sale_date.ge(cutoff - pd.Timedelta(days=28))].groupby(KEYS).size()
    )
    demand_84 = (
        known[known.sale_date.ge(cutoff - pd.Timedelta(days=84))].groupby(KEYS).size()
    )
    pairs["recent"] = demand_28.reindex(pairs.index, fill_value=0)
    pairs["quarter"] = demand_84.reindex(pairs.index, fill_value=0)
    customer = known.groupby("customer_id").sale_date.max()
    pairs["customer_age"] = (
        cutoff - pairs.index.get_level_values("customer_id").map(customer)
    ).days
    return pairs.drop(columns="last")


def pair_labels(visits, pairs, cutoff, end):
    remaining = visits[visits.sale_date.ge(cutoff) & visits.sale_date.lt(end)]
    return (
        remaining.groupby(KEYS)
        .revenue.sum()
        .reindex(pairs.index, fill_value=0)
        .to_numpy()
    )


def product_signal(model, pairs, products, scale):
    prediction = model.predict(xgb.DMatrix(pairs.to_numpy(), nthread=3))
    estimates = pairs.assign(
        likelihood=prediction, repeat_demand=prediction * pairs.amount
    )
    aggregate = estimates.groupby(level="product_id")[
        ["likelihood", "repeat_demand"]
    ].sum()
    aggregate = aggregate.reindex(products, fill_value=0)
    return np.column_stack(
        [np.log1p(aggregate.likelihood), aggregate.repeat_demand.to_numpy() / scale]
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
    visits = customer_visits(sales_path, products)
    pair_past, product_past = [], []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        begin = dates.get_loc(month.start_time)
        cutoff, end = month.start_time + pd.Timedelta(days=7), (month + 1).start_time
        pairs = pair_features(visits, cutoff)
        common, scale, known, actual = build_month(sales, dates, begin, 7)
        current = rows.month.eq(str(month))
        if len(pair_past) >= 3:
            historical, labels = [
                np.concatenate(values) for values in zip(*pair_past, strict=True)
            ]
            model = xgb.train(
                {
                    "objective": "binary:logistic",
                    "max_depth": 4,
                    "eta": 0.07,
                    "nthread": 3,
                    "min_child_weight": 30,
                    "seed": 42,
                },
                xgb.DMatrix(historical, label=labels, nthread=3),
                100,
            )
            signal = product_signal(model, pairs, products, scale)
            features = np.column_stack([common, signal])
            if current.any():
                np.testing.assert_allclose(
                    known + actual, rows.loc[current, "actual"], atol=1e-4
                )
                np.testing.assert_allclose(
                    known, rows.loc[current, "observed"], atol=1e-4
                )
                earlier, weight, target = [
                    np.concatenate(part) for part in zip(*product_past, strict=True)
                ]
                anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
                total = (rows.loc[current, "forecast"].to_numpy() - known).sum()
                for include in (False, True):
                    columns = features.shape[1] if include else common.shape[1]
                    product_model = xgb.train(
                        {
                            "objective": "reg:squarederror",
                            "max_depth": 4,
                            "eta": 0.055,
                            "min_child_weight": 300,
                            "nthread": 3,
                            "seed": 42,
                        },
                        xgb.DMatrix(
                            earlier[:, :columns],
                            label=np.log1p(target),
                            weight=weight,
                            nthread=3,
                        ),
                        110,
                    )
                    raw = scale * np.maximum(
                        0,
                        np.expm1(
                            product_model.predict(
                                xgb.DMatrix(features[:, :columns], nthread=3)
                            )
                        ),
                    )
                    allocated = raw * total / raw.sum()
                    for kind, value in (
                        ("allocation", allocated),
                        ("blend", (allocated + anchor) / 2),
                    ):
                        tag = f"hazard_{include}_{kind}"
                        predictions.setdefault(tag, np.full(len(rows), np.nan))[
                            current
                        ] = known + value
                print(month, flush=True)
            product_past.append((features, scale, actual / scale))
        pair_past.append(
            (pairs.to_numpy(), pair_labels(visits, pairs, cutoff, end) > 0)
        )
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
