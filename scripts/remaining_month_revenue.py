"""Train and backtest same-day forecasts of the remaining monthly product revenue."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb


def history_features(daily, dates, issue, days):
    cutoff = issue + days
    recent = daily[:, cutoff - 28 : cutoff]
    scale = np.maximum(10, recent.sum(axis=1))
    observed = daily[:, issue:cutoff].sum(axis=1)
    month = dates[issue]
    end = issue + month.days_in_month
    columns = [np.log(scale), observed / scale, np.log1p(observed)]
    for window in (7, 14, 28, 56, 84):
        tail = daily[:, cutoff - window : cutoff]
        columns.extend(
            [
                tail.sum(axis=1) / scale,
                (tail > 0).mean(axis=1),
                tail.max(axis=1) / scale,
            ]
        )
    for window in (7, 28, 56):
        tail = daily[:, issue - window : issue]
        columns.append(tail.sum(axis=1) / scale)
    for lag in (28, 56, 364):
        if issue >= lag:
            early = daily[:, issue - lag : cutoff - lag].sum(axis=1)
            late = daily[:, cutoff - lag : end - lag].sum(axis=1)
            columns.extend([early / scale, late / scale])
        else:
            columns.extend([np.full(len(scale), np.nan)] * 2)
    return np.column_stack(columns), scale, observed, end


def evaluate(sales, refresh, output, days):
    if days not in (3, 7, 10, 14, 21):
        raise ValueError("Choose a positive issue day recorded in the refresh artifact")
    rows = pd.read_csv(refresh, dtype={"product": str})
    rows = rows[rows.observed_days == days].sort_values(
        ["month", "product"], ignore_index=True
    )
    products = sorted(rows["product"].unique())
    if not products or rows.duplicated(["month", "product"]).any():
        raise ValueError(
            "Expected unique product-month refresh rows for the requested day"
        )
    frame = pd.read_csv(
        sales, usecols=["sale_date", "product_id", "revenue"], dtype={"product_id": str}
    )
    frame = frame[frame.product_id.isin(products)]
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    daily = (
        frame.groupby(["product_id", "sale_date"])
        .revenue.sum()
        .unstack(fill_value=0)
        .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
        .to_numpy()
    )
    windows = []
    for issue in range(84, len(dates) - 31, 7):
        features, scale, _, end = history_features(daily, dates, issue, days)
        target = daily[:, issue + days : end].sum(axis=1)
        windows.append((end, features, scale, target))
    completed_months = []
    for month, group in rows.groupby("month"):
        issue = dates.get_loc(pd.Timestamp(month + "-01"))
        features, scale, observed, end = history_features(daily, dates, issue, days)
        remaining = daily[:, issue + days : end].sum(axis=1)
        np.testing.assert_allclose(remaining + observed, group.actual, atol=1e-4)
        rows.loc[group.index, "observed"] = observed
        rows.loc[group.index, "pace"] = observed * (end - issue) / days
        rows.loc[group.index, "recent"] = observed + scale * (end - issue - days) / 28
        for name, training in (
            ("weekly", windows),
            ("monthly_weighted", windows + completed_months * 3),
        ):
            data = [item for item in training if item[0] <= issue + days]
            train_x = np.concatenate([item[1] for item in data])
            train_scale = np.concatenate([item[2] for item in data])
            train_y = np.concatenate([item[3] for item in data])
            for objective, quantile in (
                ("reg:quantileerror", 0.5),
                ("reg:quantileerror", 0.65),
                ("reg:squarederror", 0),
            ):
                response = train_y / train_scale
                params = {
                    "objective": objective,
                    "max_depth": 4,
                    "eta": 0.08,
                    "nthread": 4,
                    "seed": 42,
                }
                if quantile:
                    params["quantile_alpha"] = quantile
                else:
                    response = np.log1p(response)
                model = xgb.train(
                    params,
                    xgb.DMatrix(train_x, label=response, weight=train_scale, nthread=4),
                    100,
                )
                value = model.predict(xgb.DMatrix(features, nthread=4))
                if not quantile:
                    value = np.expm1(value)
                rows.loc[group.index, f"{name}_{quantile}"] = (
                    observed + np.maximum(0, value) * scale
                )
        completed_months.append((end, features, scale, remaining))
        print(month, flush=True)
    rows.to_csv(output, index=False, mode="x")
    select = rows.month <= "2011-05"
    for col in rows.columns[7:]:
        for weight in (0.5, 1):
            pred = rows[col] * weight + rows.forecast * (1 - weight)
            err = pred - rows.actual
            print(
                col,
                weight,
                *[
                    (
                        round(100 * err[mask].abs().sum() / rows.actual[mask].sum(), 3),
                        round(100 * err[mask].sum() / rows.actual[mask].sum(), 3),
                    )
                    for mask in (select, ~select)
                ],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales", "refresh", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--days", type=int, default=7)
    evaluate(**vars(parser.parse_args()))
