"""Backtest the incremental value of open orders at the seventh-day forecast."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from verify_day_seven_target import CONTROL_MONTHS, KEYS, read_panel

EVENT_COLUMNS = {
    "order_line_id": "string",
    "product_id": "string",
    "recorded_at": "string",
    "expected_invoice_month": "string",
    "open_quantity": "float64",
    "open_revenue_gbp": "float64",
}


def read_events(path):
    events = pd.read_csv(path, dtype=EVENT_COLUMNS, usecols=list(EVENT_COLUMNS))
    if (
        not events.recorded_at.str.contains(r"(?:Z|[+-]\d{2}:\d{2})$", regex=True)
        .fillna(False)
        .all()
    ):
        raise ValueError("Order timestamps must include a UTC offset")
    events["recorded_at"] = pd.to_datetime(
        events.recorded_at, format="ISO8601", utc=True
    )
    month = events.expected_invoice_month
    if (
        events.isna().any().any()
        or not month.str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all()
        or events.duplicated(["order_line_id", "recorded_at"]).any()
        or events.groupby("order_line_id").product_id.nunique().gt(1).any()
    ):
        raise ValueError(
            "Expected complete, uniquely timestamped order states and stable products"
        )
    amounts = events[["open_quantity", "open_revenue_gbp"]]
    if not np.isfinite(amounts).all().all() or amounts.lt(0).any().any():
        raise ValueError("Order quantity and GBP value must be finite and nonnegative")
    if events.loc[events.open_quantity.eq(0), "open_revenue_gbp"].ne(0).any():
        raise ValueError("A closed or cancelled line must have zero open value")
    return events.sort_values("recorded_at", kind="stable")


def open_orders(events, month, products):
    cutoff = pd.Timestamp(month + "-08", tz="Europe/London")
    # Select the state before filtering by expected month. A rescheduled line
    # must not survive in the snapshot of its former month.
    latest = events.loc[events.recorded_at < cutoff].drop_duplicates(
        "order_line_id", keep="last"
    )
    eligible = latest.loc[
        latest.expected_invoice_month.eq(month) & latest.open_quantity.gt(0)
    ]
    return (
        eligible.groupby("product_id")
        .agg(
            quantity=("open_quantity", "sum"),
            value=("open_revenue_gbp", "sum"),
            lines=("order_line_id", "size"),
        )
        .reindex(products, fill_value=0)
    )


def use_control_reference(rows, control_reference):
    reference = read_panel(control_reference, "forecast")
    control = rows.month.isin(CONTROL_MONTHS)
    values = rows.loc[control, KEYS + ["observed", "actual"]].reset_index(drop=True)
    pd.testing.assert_frame_equal(values, reference[values.columns])
    rows.loc[control, "forecast"] = reference.forecast.to_numpy()


def choose_order_increment(scored):
    scored = scored.copy()
    selection = scored.month.le("2011-05")
    remaining = scored.forecast - scored.observed
    rank = remaining.groupby(scored.month).rank(method="first", ascending=False)
    delta = scored.with_orders - scored.without_orders
    candidates = [(0, 0)] + [(count, gain) for count in (100, 481, 2403) for gain in (0.25, 0.5, 1)]
    options = {
        (count, gain): scored.observed + (remaining + gain * delta.where(rank.le(count), 0)).clip(lower=0)
        for count, gain in candidates
    }
    actual = scored.loc[selection, "actual"]
    baseline_bias = abs((scored.loc[selection, "forecast"] - actual).sum())
    tolerance = max(0.05 * actual.sum(), baseline_bias)
    losses = {}
    for setting, forecast in options.items():
        error = forecast.loc[selection] - actual
        if abs(error.sum()) <= tolerance:
            losses[setting] = error.abs().sum()
    chosen = min(losses, key=losses.get)
    print("Order-only adjustment selected before control:", chosen)
    return options[chosen]


def evaluate(source, order_events, coverage, output, control_reference=None, goal_baseline=None):
    rows = pd.read_csv(source, dtype={"month": str, "product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    if rows.empty or rows.duplicated(["month", "product"]).any():
        raise ValueError(
            "Expected a unique seventh-day forecast for each product and month"
        )
    if not rows.observed_days.eq(7).all():
        raise ValueError("Expected forecasts issued after the seventh day")
    if goal_baseline and not control_reference:
        raise ValueError("The five-point comparison requires a control reference")
    if control_reference:
        rows = rows.loc[rows.month.le("2011-05") | rows.month.isin(CONTROL_MONTHS)].copy()
        use_control_reference(rows, control_reference)
    goal_wape = None
    if goal_baseline:
        target_rows = read_panel(goal_baseline, "pooled")
        values = rows.loc[rows.month.isin(CONTROL_MONTHS), KEYS + ["observed", "actual"]]
        pd.testing.assert_frame_equal(values.reset_index(drop=True), target_rows[values.columns])
        goal_wape = 100 * (target_rows.pooled - target_rows.actual).abs().sum() / target_rows.actual.sum() - 5
    months = rows.month.unique()
    declared = pd.read_csv(coverage, dtype=str)
    if declared.month.duplicated().any() or not set(months).issubset(
        set(declared.loc[declared.complete.eq("true"), "month"])
    ):
        raise ValueError(
            "Open order source must declare complete coverage at every issue date"
        )
    events = read_events(order_events)
    if not events.product_id.isin(rows["product"]).any():
        raise ValueError("No matching products between order history and forecasts")

    prior = []
    for month, group in rows.groupby("month"):
        snapshot = open_orders(events, month, group["product"])
        observed = group.observed.to_numpy()
        baseline = np.maximum(0, group.forecast.to_numpy() - observed)
        scale = np.maximum(10, baseline + observed)
        common = np.column_stack([np.log1p(scale), observed / scale, baseline / scale])
        booked = snapshot.value.to_numpy()
        rows.loc[group.index, "open_order_gbp"] = booked
        enriched = np.column_stack(
            [
                common,
                np.log1p(snapshot.quantity),
                np.log1p(snapshot.lines),
                np.log1p(booked),
                booked / scale,
            ]
        )
        actual_remaining = group.actual.to_numpy() - observed
        if (actual_remaining < -0.0001).any():
            raise ValueError("Observed revenue exceeds the final monthly revenue")
        if len(prior) >= 3:
            reference, orders, sizes, residual = [
                np.concatenate(values) for values in zip(*prior, strict=True)
            ]
            for name, fit, future in (
                ("without_orders", reference, common),
                ("with_orders", orders, enriched),
            ):
                model = xgb.train(
                    {
                        "objective": "reg:absoluteerror",
                        "max_depth": 2,
                        "eta": 0.05,
                        "nthread": 2,
                        "seed": 42,
                    },
                    xgb.DMatrix(fit, label=residual, weight=sizes, nthread=2),
                    num_boost_round=100,
                )
                correction = model.predict(xgb.DMatrix(future, nthread=2)) * scale
                rows.loc[group.index, name] = observed + np.maximum(
                    0, baseline + correction
                )
        prior.append((common, enriched, scale, (actual_remaining - baseline) / scale))

    scored = rows.dropna(subset=["with_orders"])
    selection = scored.month <= "2011-05"
    if not selection.any() or selection.all():
        raise ValueError("Expected scored months in both historical partitions")
    if not scored.loc[~selection, "open_order_gbp"].gt(0).any():
        raise ValueError("No open orders available within the historical control")
    names = ["forecast", "without_orders", "with_orders"]
    if control_reference:
        rows["order_increment"] = choose_order_increment(scored)
        scored = rows.dropna(subset=["with_orders"])
        names.append("order_increment")
    for label, partition in scored.groupby(np.where(selection, "selection", "control")):
        actual = partition.actual.to_numpy()
        for name in names:
            error = partition[name].to_numpy() - actual
            wape = 100 * abs(error).sum() / actual.sum()
            bias = 100 * error.sum() / actual.sum()
            print(label, name, "WAPE", wape, "bias", bias)
            if goal_wape is not None and label == "control":
                print(name, "target WAPE", goal_wape, "passes both gates",
                      wape <= goal_wape and abs(bias) <= 5)
    rows[
        [
            "month",
            "product",
            "observed",
            "actual",
            "forecast",
            "open_order_gbp",
            *names[1:],
        ]
    ].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "order_events", "coverage", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--control-reference", type=Path)
    parser.add_argument("--goal-baseline", type=Path)
    evaluate(**vars(parser.parse_args()))
