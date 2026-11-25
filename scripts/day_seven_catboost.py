"""Compare a chronological CatBoost model with and without a categorical SKU."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool
from product_month_start_revenue import build_month, load_sales


def pool(matrix, products, submitted=None, label=None, weight=None):
    frame = pd.DataFrame(matrix, columns=[f"f{i}" for i in range(matrix.shape[1])])
    categories = []
    if products is not None:
        frame["product"] = products
        categories.append("product")
    return Pool(
        frame, cat_features=categories, label=label, weight=weight, timestamp=submitted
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
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        issue = dates.get_loc(month.start_time)
        features, scale, observed, remaining = build_month(sales, dates, issue, 7)
        current = rows.month.eq(str(month))
        if current.any():
            train_x, weight, targets = [
                np.concatenate(parts) for parts in zip(*history, strict=True)
            ]
            calendar = np.repeat(np.arange(len(history)), len(products))
            np.testing.assert_allclose(
                observed + remaining, rows.loc[current, "actual"], atol=1e-4
            )
            baseline = rows.loc[current, "forecast"].to_numpy() - observed
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for include in (False, True):
                train_ids = np.tile(products, len(history)) if include else None
                test_ids = products if include else None
                train = pool(
                    train_x,
                    train_ids,
                    calendar,
                    np.log1p(targets),
                    weight / weight.mean(),
                )
                future = pool(features, test_ids)
                model = CatBoostRegressor(
                    loss_function="RMSE",
                    random_seed=42,
                    iterations=240,
                    depth=5,
                    learning_rate=0.055,
                    l2_leaf_reg=8,
                    has_time=True,
                    max_ctr_complexity=1,
                    thread_count=4,
                    allow_writing_files=False,
                    verbose=False,
                )
                model.fit(train)
                raw = np.maximum(0, np.expm1(model.predict(future))) * scale
                allocated = raw * baseline.sum() / raw.sum()
                for name, pred in (
                    ("raw", raw),
                    ("allocated", allocated),
                    ("blend", (allocated + anchor) / 2),
                ):
                    tag = f"sku{include}_{name}"
                    predictions.setdefault(tag, np.empty(len(rows)))[current] = (
                        observed + pred
                    )
            print(month, flush=True)
        history.append((features, scale, remaining / scale))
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
