"""Train a global remaining-revenue model on weekly historical cutoffs."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import load_sales
from verify_day_seven_target import read_panel


def features(sales, dates, cutoff, horizon):
    cash = sales["revenue"]
    scale = np.maximum(20, cash[:, cutoff - 84 : cutoff].sum(axis=1) / 4)
    columns = [np.log(scale)]
    for days in (3, 7, 14, 21, 28, 56, 84, 168, 365):
        window = slice(max(0, cutoff - days), cutoff)
        daily = cash[:, window]
        total = daily.sum(axis=1)
        columns.extend((total / scale, (daily > 0).mean(axis=1), daily.max(axis=1) / scale))
        if days in (7, 28, 84):
            for name in ("quantity", "lines", "biggest_line", "domestic", "anonymous"):
                columns.append(np.log1p(sales[name][:, window].sum(axis=1)))
    weekday = dates[cutoff : cutoff + horizon].day_of_week
    for day in range(7):
        columns.append(np.full(len(scale), np.count_nonzero(weekday == day)))
    lag = cutoff - 364
    columns.append(
        cash[:, lag : lag + horizon].sum(axis=1) / scale
        if lag >= 0 else np.full(len(scale), np.nan)
    )
    return np.column_stack(columns), scale


def quantile_allocation(lgb, train_x, ratio, weight, matrix, scale, remaining):
    budget = remaining.sum()
    fit = lgb.Dataset(train_x, label=ratio, weight=weight)
    forecast = []
    for alpha in (0.2, 0.35, 0.5, 0.65, 0.8):
        model = lgb.train(
            dict(objective="quantile", alpha=alpha, num_leaves=16, learning_rate=0.06,
                 num_threads=4, seed=42, verbosity=-1),
            fit, num_boost_round=100,
        )
        forecast.append(np.maximum(0, model.predict(matrix)) * scale)
    envelope = np.sort(forecast, axis=0)
    totals = envelope.sum(axis=1)
    upper = np.searchsorted(totals, budget)
    if upper == 0 or upper == len(totals):
        edge = envelope[0 if upper == 0 else -1]
        return edge * (budget / edge.sum()) if edge.sum() > 0 else remaining
    lower = upper - 1
    position = (budget - totals[lower]) / (totals[upper] - totals[lower])
    return envelope[lower] + position * (envelope[upper] - envelope[lower])


def run(sales_path, source, column, output, product_effect=False, lightgbm=False, quantile=False):
    if quantile and (not lightgbm or product_effect):
        raise ValueError("Quantile allocation requires LightGBM without the product-effect variant")
    if lightgbm:
        import lightgbm as lgb

    panel = read_panel(source, column)
    products = panel["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(panel.month.max()).end_time.normalize())
    sales = load_sales(sales_path, products, dates)
    cash = sales["revenue"]
    training = []
    for cutoff in range(168, len(dates) - 24, 7):
        for horizon in (21, 24):
            matrix, scale = features(sales, dates, cutoff, horizon)
            target = cash[:, cutoff : cutoff + horizon].sum(axis=1)
            training.append((cutoff + horizon, matrix, scale, target))
    blends = (0, 0.25, 0.5, 0.75, 1)
    losses = ("quantile",) if quantile else ("absolute", "log")
    methods = [(loss, gain) for loss in losses for gain in blends]
    errors = dict.fromkeys(methods, 0.0)
    for month, rows in panel.groupby("month", sort=True):
        start = dates.get_loc(pd.Timestamp(month))
        cutoff = start + 7
        horizon = dates[start].days_in_month - 7
        np.testing.assert_array_equal(rows["product"], products)
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:cutoff + horizon].sum(axis=1), rows.actual, atol=1e-4)
        completed = [t for t in training if t[0] <= start]
        train_x, train_scale, train_y = (
            np.concatenate(values)
            for values in zip(*(t[1:] for t in completed), strict=True)
        )
        matrix, scale = features(sales, dates, cutoff, horizon)
        feature_types = None
        recency = 1
        if product_effect:
            product_codes = np.arange(len(products))
            train_x = np.column_stack([train_x, np.tile(product_codes, len(completed))])
            matrix = np.column_stack([matrix, product_codes])
            feature_types = ["q"] * (matrix.shape[1] - 1) + ["c"]
            recency = np.repeat([2 ** (-(start - end) / 90) for end, *_ in completed], len(products))
        if not lightgbm:
            test = xgb.DMatrix(matrix, feature_types=feature_types, nthread=4)
        remaining = rows[column].to_numpy() - rows.observed.to_numpy()
        choice = min(methods, key=errors.__getitem__)
        for loss in losses:
            ratio = train_y / train_scale
            label = ratio if loss == "absolute" else np.log1p(ratio)
            weight = (train_scale if loss == "absolute" else np.sqrt(train_scale)) * recency
            if quantile:
                value = quantile_allocation(lgb, train_x, ratio, train_scale, matrix, scale, remaining)
            elif lightgbm:
                categorical = [matrix.shape[1] - 1] if product_effect else "auto"
                fit = lgb.Dataset(train_x, label=label, weight=weight, categorical_feature=categorical)
                objective = "regression_l1" if loss == "absolute" else "regression"
                model = lgb.train(
                    dict(objective=objective, num_leaves=16, learning_rate=0.06,
                         num_threads=4, seed=42, verbosity=-1),
                    fit, num_boost_round=120,
                )
                prediction = model.predict(matrix)
            else:
                fit = xgb.DMatrix(train_x, label=label, weight=weight,
                                  feature_types=feature_types, nthread=4)
                objective = "reg:absoluteerror" if loss == "absolute" else "reg:squarederror"
                params = dict(objective=objective, max_depth=4, eta=0.06,
                              seed=42, nthread=4, tree_method="hist")
                model = xgb.train(params, fit, 120)
                prediction = model.predict(test)
            if not quantile:
                value = np.maximum(0, prediction if loss == "absolute" else np.expm1(prediction)) * scale
                value *= remaining.sum() / value.sum()
            for gain in blends:
                forecast = rows.observed + (1 - gain) * remaining + gain * value
                panel.loc[rows.index, f"{loss}_{gain}"] = forecast
                errors[loss, gain] += (forecast - rows.actual).abs().sum()
                if (loss, gain) == choice:
                    panel.loc[rows.index, "forecast"] = forecast
        print(month, choice, flush=True)
    panel.to_csv(output, index=False, mode="x")
    print("Reference WAPE", 100 * (panel[column] - panel.actual).abs().sum() / panel.actual.sum())
    print("Selected WAPE", 100 * (panel.forecast - panel.actual).abs().sum() / panel.actual.sum())
    print({str(method): round(100 * error / panel.actual.sum(), 6) for method, error in errors.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sales_path", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("column")
    parser.add_argument("output", type=Path)
    parser.add_argument("--product-effect", action="store_true")
    parser.add_argument("--lightgbm", action="store_true")
    parser.add_argument("--quantile", action="store_true")
    run(**vars(parser.parse_args()))
