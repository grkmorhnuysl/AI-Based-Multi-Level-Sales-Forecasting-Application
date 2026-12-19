"""Learn month-start product shares from completed rolling sales windows."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END


def load_series(path, products, enriched):
    sales = pd.read_csv(
        path,
        usecols=["sale_date", "product_id", "revenue", "quantity", "invoice_no", "customer_id"],
        dtype={"product_id": str, "invoice_no": str, "customer_id": str},
    )
    sales = sales.loc[sales.product_id.isin(products)]
    daily = sales.groupby(["product_id", "sale_date"]).agg(
        revenue=("revenue", "sum"),
        quantity=("quantity", "sum"),
        orders=("invoice_no", "nunique"),
    )
    if enriched:
        invoices = sales.groupby(["product_id", "sale_date", "invoice_no"]).revenue.sum()
        daily["largest"] = invoices.groupby(level=[0, 1]).max()
        daily["bulk"] = invoices.where(invoices.ge(150), 0).groupby(level=[0, 1]).sum()
        anonymous = sales.revenue.where(sales.customer_id.isna(), 0)
        daily["anonymous"] = anonymous.groupby([sales.product_id, sales.sale_date]).sum()
    dates = pd.date_range("2009-12-01", sales.sale_date.max(), freq="D")
    matrices = [
        daily[field]
        .unstack(fill_value=0)
        .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
        .to_numpy()
        for field in daily
    ]
    sales_days = matrices[0] > 0
    return dates, [
        np.pad(np.cumsum(array, axis=1), ((0, 0), (1, 0))) for array in [*matrices, sales_days]
    ]


def features(arrays, day, horizon):
    revenue, quantity, orders, *invoice_signals, active = arrays
    level = np.maximum(10, (revenue[:, day] - revenue[:, day - 84]) / 3)
    fields = [np.log1p(level), np.full_like(level, horizon)]
    prior = day - 364
    for width in (7, 14, 28, 56, 84, 168):
        left = max(0, day - width)
        money = revenue[:, day] - revenue[:, left]
        units = quantity[:, day] - quantity[:, left]
        invoices = orders[:, day] - orders[:, left]
        selling_days = active[:, day] - active[:, left]
        fields.extend(
            (
                money / level,
                np.log1p(units),
                np.log1p(invoices),
                selling_days / width,
                money / np.maximum(1, units),
                money / np.maximum(1, invoices),
            )
        )
    for lag in (28, 56, 84):
        fields.append((revenue[:, day - lag] - revenue[:, max(0, day - lag - 28)]) / level)
    for offset in (-56, -28, 0, 28):
        left = prior + offset
        if left >= 0:
            past = revenue[:, left + horizon] - revenue[:, left]
        else:
            past = np.full_like(level, np.nan)
        fields.append(past / level)
    if invoice_signals:
        for array in invoice_signals:
            for width in (28, 84, 168):
                left = max(0, day - width)
                fields.append(
                    (array[:, day] - array[:, left])
                    / np.maximum(1, revenue[:, day] - revenue[:, left])
                )
        weeks = [
            revenue[:, day - offset] - revenue[:, day - offset - 7] for offset in range(0, 84, 7)
        ]
        recent = np.column_stack(weeks)
        fields.extend(
            (
                np.median(recent, axis=1) / level,
                np.max(recent, axis=1) / level,
                np.std(recent, axis=1) / level,
            )
        )
    return np.column_stack(fields).astype(np.float32), level


def predict_models(rows, dates, arrays, enriched):
    issues = {dates.get_loc(pd.Timestamp(month + "-01")): month for month in rows.month.unique()}
    origins = sorted(set(range(112, max(issues), 5 if enriched else 7)) | set(issues))
    samples = []
    projected = []
    for day in origins:
        horizon = dates[day].days_in_month if day in issues else 28
        x, scale = features(arrays, day, horizon)
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            recent = [entry for entry in samples if entry[0] <= day]
            training_x = np.concatenate([sample[1] for sample in recent])
            training_y = np.concatenate([sample[2] for sample in recent])
            training_scale = np.concatenate([sample[3] for sample in recent])
            train = xgb.DMatrix(training_x, weight=training_scale, nthread=4)
            live = xgb.DMatrix(x, nthread=4)
            params = dict(max_depth=4, eta=0.06, nthread=4, seed=42, tree_method="hist")
            group["expanding"] = group.calibrated_units
            for name, objective, target in (
                ("absolute", "reg:absoluteerror", training_y),
                ("squared", "reg:squarederror", np.clip(training_y, 0, 6)),
                ("log", "reg:squarederror", np.log1p(training_y)),
            ):
                if enriched:
                    half_life = 180 if name != "log" else 90
                    age = np.repeat([day - sample[0] for sample in recent], len(scale))
                    train.set_weight(training_scale * np.exp2(-age / half_life))
                train.set_label(target)
                model = xgb.train({**params, "objective": objective}, train, num_boost_round=100)
                forecast = model.predict(live)
                if name == "log":
                    forecast = np.expm1(forecast)
                group[name] = np.maximum(0, forecast) * scale * 10_000
            projected.append(group)
            print(f"Forecasted {month}", flush=True)
        target = arrays[0][:, day + horizon] - arrays[0][:, day]
        samples.append((day + horizon, x, target / scale, scale))
    return pd.concat(projected, ignore_index=True)


def make_blends(rows):
    results = {"expanding": rows["expanding"].copy()}
    for name in ("absolute", "squared", "log"):
        for part in ("all", "top100", "high_volume"):
            if part == "all":
                group = rows
            elif part == "top100":
                rank = rows.groupby("month")["expanding"].rank(ascending=False, method="first")
                group = rows.loc[rank.le(100)]
            else:
                group = rows.loc[rows.high_volume.eq(1)]
            total = group.groupby("month")["expanding"].transform("sum")
            direct = group[name] * total / group.groupby("month")[name].transform("sum")
            for weight in (0.25, 0.5, 0.75, 1):
                forecast = rows["expanding"].copy()
                forecast.loc[group.index] = group["expanding"] * (1 - weight) + direct * weight
                results[f"{name}:{part}:{weight}"] = forecast
    return results


def evaluate(source, sales, output, enriched=False, anchor_column="calibrated_units"):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if rows.duplicated(KEYS).any() or not rows.groupby("month").size().eq(len(products)).all():
        raise ValueError("Expected the same product cohort every month")
    rows["calibrated_units"] = rows[anchor_column]
    dates, arrays = load_series(sales, products, enriched)
    pooled = predict_models(rows, dates, arrays, enriched)
    selection = pooled.month.le(SELECTION_END)
    scores = {
        name: score(pooled.loc[selection, "actual_units"], candidate)
        for name, candidate in make_blends(pooled.loc[selection]).items()
    }
    method = min(scores, key=scores.get)
    for name, (wape, bias) in sorted(scores.items(), key=lambda item: item[1])[:6]:
        print(f"selection {name}: WAPE {wape:.4f} bias {bias:+.4f}")
    test = pooled.loc[~selection]
    results = make_blends(test)
    for name in dict.fromkeys(["expanding", method]):
        wape, bias = score(test.actual_units, results[name])
        print(f"historical {name}: WAPE {wape:.4f} bias {bias:+.4f}")
    pooled["candidate_units"] = make_blends(pooled)[method]
    pooled.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--enriched", action="store_true")
    parser.add_argument("--anchor-column", default="calibrated_units")
    evaluate(**vars(parser.parse_args()))
