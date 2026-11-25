"""Backtest the incremental value of open orders at the seventh-day forecast."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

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


def evaluate(source, order_events, coverage, output):
    rows = pd.read_csv(source, dtype={"month": str, "product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    if rows.empty or rows.duplicated(["month", "product"]).any():
        raise ValueError(
            "Expected a unique seventh-day forecast for each product and month"
        )
    if not rows.observed_days.eq(7).all():
        raise ValueError("Expected forecasts issued after the seventh day")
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
    for label, partition in scored.groupby(np.where(selection, "selection", "control")):
        actual = partition.actual.to_numpy()
        for name in ("forecast", "without_orders", "with_orders"):
            error = partition[name].to_numpy() - actual
            print(
                label,
                name,
                "WAPE",
                100 * abs(error).sum() / actual.sum(),
                "bias",
                100 * error.sum() / actual.sum(),
            )
    rows[
        [
            "month",
            "product",
            "observed",
            "actual",
            "forecast",
            "open_order_gbp",
            "without_orders",
            "with_orders",
        ]
    ].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "order_events", "coverage", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
