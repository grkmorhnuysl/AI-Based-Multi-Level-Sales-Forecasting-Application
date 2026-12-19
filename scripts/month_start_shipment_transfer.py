"""Backtest DataCo backlog and refit the shared history model on Online Retail II."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END


def history_features(arrays, day, horizon):
    revenue, quantity, invoices, _ = arrays
    level = np.maximum(1, (revenue[:, day] - revenue[:, day - 84]) / 3)
    quantity_level = np.maximum(1, (quantity[:, day] - quantity[:, day - 84]) / 3)
    invoice_level = np.maximum(1, (invoices[:, day] - invoices[:, day - 84]) / 3)
    weekly_ends = day - 7 * np.arange(12)
    weeks = revenue[:, weekly_ends] - revenue[:, weekly_ends - 7]
    fields = [
        np.full_like(level, horizon),
        np.median(weeks, axis=1) * 4 / level,
        np.quantile(weeks, 0.75, axis=1) * 4 / level,
        weeks.max(axis=1) / level,
    ]
    for window in (7, 14, 28, 56, 84):
        totals = [a[:, day] - a[:, day - window] for a in arrays]
        sales, units, orders, selling_days = totals
        fields.extend(
            [
                sales / level,
                units / quantity_level,
                orders / invoice_level,
                selling_days / window,
                sales * quantity_level / np.maximum(1, units * level),
            ]
        )
    lag = day - 364
    annual = (
        (revenue[:, lag + horizon] - revenue[:, lag]) / level
        if lag >= 0
        else np.full_like(level, np.nan)
    )
    fields.append(annual)
    return np.column_stack(fields), level, quantity_level


def backlog_features(orders, products, issue, horizon, level, quantity_level):
    pending = orders.loc[orders.order.lt(issue) & orders.ship.ge(issue)]
    expected_before_end = pending.loc[
        pending.planned.between(issue, issue + pd.Timedelta(days=horizon), inclusive="left")
    ]
    late = pending.loc[pending.planned.lt(issue)]
    fields = []
    for frame in (pending, expected_before_end, late):
        amounts = frame.groupby("product")[["line_amount", "quantity"]].sum()
        amounts = amounts.reindex(products, fill_value=0)
        fields.extend(
            [amounts.line_amount.to_numpy() / level, amounts.quantity.to_numpy() / quantity_level]
        )
    return np.column_stack(fields)


def generate(dates, products, arrays, issue_months, orders=None):
    issues = {dates.get_loc(pd.Timestamp(month)): month for month in issue_months}
    train_days = sorted(set(range(112, max(issues), 14)) | set(issues))
    samples = []
    output = []
    for day in train_days:
        issue = dates[day]
        horizon = issue.days_in_month if day in issues else 28
        fields, level, qty_level = history_features(arrays, day, horizon)
        matrix = {"history": fields}
        if orders is not None:
            backlog = backlog_features(orders, products, issue, horizon, level, qty_level)
            matrix["with_backlog"] = np.column_stack([fields, backlog])
        actual = arrays[0][:, day + horizon] - arrays[0][:, day]
        if day in issues:
            ready = [sample for sample in samples if sample[0] <= day]
            target = np.concatenate([item[2] for item in ready])
            exposure = np.concatenate([item[3] for item in ready])
            projected = pd.DataFrame({"month": issues[day], "product": products, "actual": actual})
            for name, live in matrix.items():
                historical = np.concatenate([item[1][name] for item in ready])
                fit = xgb.DMatrix(historical, label=target, weight=exposure, nthread=4)
                model = xgb.train(
                    dict(
                        objective="reg:absoluteerror",
                        max_depth=4,
                        eta=0.07,
                        nthread=4,
                        tree_method="hist",
                        seed=42,
                    ),
                    fit,
                    num_boost_round=90,
                )
                projected[name] = np.maximum(0, model.predict(xgb.DMatrix(live, nthread=4))) * level
            output.append(projected)
            print(f"Forecasted {issues[day]}", flush=True)
        samples.append((day + horizon, matrix, (actual / level).clip(0, 10), level))
    return pd.concat(output, ignore_index=True)


def read_dataco(source):
    frame = pd.read_csv(source, dtype={"product_id": str, "order_id": str})
    frame = frame.loc[frame.line_amount.gt(0)].rename(columns={"product_id": "product"})
    for name, column in (("order", "order_at"), ("ship", "shipped_at")):
        frame[name] = pd.to_datetime(frame[column], format="%m/%d/%Y %H:%M").dt.normalize()
    frame["planned"] = frame.order + pd.to_timedelta(frame.scheduled_ship_days, unit="D")
    return frame


def dataco(source, output):
    frame = read_dataco(source)
    products = sorted(frame["product"].unique())
    dates = pd.date_range(frame.ship.min().replace(day=1), frame.ship.max(), freq="D")
    daily = frame.groupby(["product", "ship"]).agg(
        revenue=("line_amount", "sum"),
        quantity=("quantity", "sum"),
        invoices=("order_id", "nunique"),
    )
    matrices = [
        daily[column]
        .unstack(fill_value=0)
        .reindex(index=products, columns=dates, fill_value=0)
        .to_numpy()
        for column in daily
    ]
    arrays = [
        np.pad(np.cumsum(array, axis=1), ((0, 0), (1, 0))) for array in [*matrices, matrices[0] > 0]
    ]
    months = pd.period_range("2016-01", "2018-01", freq="M").astype(str)
    rows = generate(dates, products, arrays, months, orders=frame)
    for phase, mask in (
        ("selection", rows.month.lt("2017-01")),
        ("test", rows.month.ge("2017-01")),
    ):
        for name in ("history", "with_backlog"):
            wape, bias = score(rows.loc[mask, "actual"], rows.loc[mask, name])
            print(f"{phase} {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows.to_csv(output, index=False, mode="x")


def dataco_first_ship_backlog(source, forecast, output):
    orders = read_dataco(source)
    rows = pd.read_csv(forecast, dtype={"product": str})
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique DataCo product-month forecasts")
    rows["first_ship_visible_backlog"] = rows.with_backlog
    for month, group in rows.groupby("month", sort=True):
        issue = pd.Timestamp(month)
        month_end = issue + pd.offsets.MonthBegin(1)
        previously_shipped = orders.loc[orders.ship.lt(issue), "product"].unique()
        not_seen = ~group["product"].isin(previously_shipped)
        pending = orders.loc[
            orders.order.lt(issue) & orders.ship.ge(issue) & orders.planned.lt(month_end)
        ]
        visible_amount = pending.groupby("product").line_amount.sum()
        new_rows = group.loc[not_seen]
        rows.loc[new_rows.index, "first_ship_visible_backlog"] = (
            new_rows["product"].map(visible_amount).fillna(0)
        )
    for phase, mask in (
        ("selection", rows.month.lt("2017-01")),
        ("seen test", rows.month.ge("2017-01")),
    ):
        for name in ("with_backlog", "first_ship_visible_backlog"):
            wape, bias = score(rows.loc[mask, "actual"], rows.loc[mask, name])
            print(f"{phase} {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows.to_csv(output, index=False, mode="x")


def online_retail(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected an unchanged product cohort")
    dates, arrays = load_series(sales, products, enriched=False)
    forecasts = generate(dates, products, arrays, rows.month.unique())
    rows = rows.merge(forecasts, on=KEYS, validate="one_to_one")
    np.testing.assert_allclose(rows.actual * 10_000, rows.actual_units, rtol=0, atol=0.01)
    anchor = rows.hurdle_units
    budget = anchor.groupby(rows.month).transform("sum")
    new = rows.history * budget / rows.history.groupby(rows.month).transform("sum")
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    error = (early.hurdle_units - early.actual_units).abs()
    best, chosen, most_saved = anchor, None, 0
    for weight in (0.25, 0.5):
        candidate = anchor * (1 - weight) + new * weight
        gains = error - (candidate.loc[selection] - early.actual_units).abs()
        robust = gains.sum() > max(0, gains.groupby(early.month).sum().max())
        wape, _ = score(early.actual_units, candidate.loc[selection])
        print(f"selection {weight}: WAPE {wape:.4f}, robust {robust}")
        if robust and gains.sum() > most_saved:
            best, chosen, most_saved = candidate, weight, gains.sum()
    print(f"Selected on earlier months: {chosen}")
    for name, forecast in (("reference", anchor), ("selected", best)):
        wape, bias = score(rows.loc[~selection, "actual_units"], forecast.loc[~selection])
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["transfer_units"] = best
    rows[[*KEYS, "actual_units", "hurdle_units", "transfer_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--retail-sales", type=Path)
    mode.add_argument("--dataco-forecast", type=Path)
    args = parser.parse_args()
    if args.retail_sales:
        online_retail(args.source, args.retail_sales, args.output)
    elif args.dataco_forecast:
        dataco_first_ship_backlog(args.source, args.dataco_forecast, args.output)
    else:
        dataco(args.source, args.output)
