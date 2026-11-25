"""Forecast monthly product revenue from weekly-origin training examples."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb


def evaluate(errors, sales, output, quantity=False):
    rows = pd.read_csv(errors, dtype={"product": str})
    products = sorted(rows["product"].unique())
    frame = pd.read_csv(
        sales,
        usecols=["sale_date", "product_id", "invoice_no", "revenue", "quantity"],
        dtype={"product_id": str, "invoice_no": str},
    )
    frame = frame[frame.product_id.isin(products)]
    dates = pd.date_range("2009-12-01", rows.month.max() + "-01")
    dates = pd.date_range(dates[0], dates[-1] + pd.offsets.MonthEnd(0))
    daily = frame.groupby(["product_id", "sale_date"]).agg(
        revenue=("revenue", "sum"),
        invoices=("invoice_no", "nunique"),
        quantity=("quantity", "sum"),
    )
    matrices = []
    for field in ["revenue", "invoices", "quantity"]:
        table = (
            daily[field]
            .unstack(fill_value=0)
            .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
        )
        matrices.append(np.pad(table.to_numpy().cumsum(axis=1), ((0, 0), (1, 0))))
    money, invoices, units = matrices
    revenue = units if quantity else money

    def features(day, horizon):
        scale = np.maximum(1, (revenue[:, day] - revenue[:, day - 84]) / 3)
        fields = [np.log1p(scale), np.full(len(products), horizon)]
        for window in (7, 14, 28, 56, 84):
            amount = revenue[:, day] - revenue[:, day - window]
            count = invoices[:, day] - invoices[:, day - window]
            fields.extend(
                [
                    amount / scale,
                    np.log1p(count),
                    np.log1p(amount / np.maximum(count, 1)),
                ]
            )
        for lag in (28, 56):
            fields.append((revenue[:, day - lag] - revenue[:, day - lag - 28]) / scale)
        # A single seasonal stock code can have very little training history.
        # Transfer the year-on-year pattern through last year's matching interval.
        year = day - 364
        prior = np.full(len(products), np.nan)
        if year >= 28:
            earlier = revenue[:, year] - revenue[:, year - 28]
            upcoming = revenue[:, year + horizon] - revenue[:, year]
            prior = np.clip((upcoming + 20) / (earlier + 20), 0.1, 10)
        fields.append(prior)
        angle = 2 * np.pi * dates[day].day_of_year / 365.25
        fields.extend(np.full(len(products), v) for v in (np.sin(angle), np.cos(angle)))
        return np.column_stack(fields), scale

    training = []
    for day in range(84, len(dates) - 31, 7):
        horizon = dates[day].days_in_month
        features_at_issue, scale = features(day, horizon)
        actual = revenue[:, day + horizon] - revenue[:, day]
        training.append((day + horizon, features_at_issue, scale, actual))
    for month in sorted(rows.month.unique()):
        day = dates.get_loc(pd.Timestamp(month + "-01"))
        horizon = dates[day].days_in_month
        completed = [entry for entry in training if entry[0] <= day]
        x = np.concatenate([entry[1] for entry in completed])
        scale = np.concatenate([entry[2] for entry in completed])
        y = np.concatenate([entry[3] for entry in completed])
        future, level = features(day, horizon)
        current = rows.month == month
        for name, objective in [
            ("median", "reg:quantileerror"),
            ("log", "reg:squarederror"),
        ]:
            params = {
                "objective": objective,
                "max_depth": 4,
                "eta": 0.06,
                "nthread": 2,
                "seed": 42,
                "tree_method": "hist",
            }
            target = y / scale
            if name == "median":
                params["quantile_alpha"] = 0.5
            else:
                target = np.log1p(target)
            model = xgb.train(params, xgb.DMatrix(x, label=target, weight=scale), 100)
            pred = model.predict(xgb.DMatrix(future))
            if name == "log":
                pred = np.expm1(pred)
            amount = np.maximum(0, pred) * level
            if quantity:
                recent_units = units[:, day] - units[:, day - 84]
                recent_money = money[:, day] - money[:, day - 84]
                price = np.divide(
                    recent_money,
                    recent_units,
                    out=money[:, day] / np.maximum(1, units[:, day]),
                    where=recent_units > 0,
                )
                amount *= price
            mapping = dict(zip(products, amount))
            rows.loc[current, name] = rows.loc[current, "product"].map(mapping)
    rows.to_csv(output, index=False, mode="x")
    truth = rows.actual_units / 10000
    for name in ["median", "log"]:
        error = rows[name] - truth
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / truth.sum(),
            "bias",
            100 * error.sum() / truth.sum(),
        )
        # Retrospective matched calibration for comparison to the calibrated reference.
        calibrated = rows[name] * truth.sum() / rows[name].sum()
        for weight in (0.5, 1):
            blend = weight * calibrated + (1 - weight) * rows.forecast_units / 10000
            print(
                name,
                "calibrated weight",
                weight,
                "WAPE",
                100 * (blend - truth).abs().sum() / truth.sum(),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("errors", "sales", "output"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("--quantity", action="store_true")
    evaluate(**vars(parser.parse_args()))
