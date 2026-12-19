"""Backtest the incremental value of open orders at month start or day seven."""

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
    events["recorded_at"] = pd.to_datetime(events.recorded_at, format="ISO8601", utc=True)
    month = events.expected_invoice_month
    if (
        events.isna().any().any()
        or not month.str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all()
        or events.duplicated(["order_line_id", "recorded_at"]).any()
        or events.groupby("order_line_id").product_id.nunique().gt(1).any()
    ):
        raise ValueError("Expected complete, uniquely timestamped order states and stable products")
    amounts = events[["open_quantity", "open_revenue_gbp"]]
    if not np.isfinite(amounts).all().all() or amounts.lt(0).any().any():
        raise ValueError("Order quantity and GBP value must be finite and nonnegative")
    if events.loc[events.open_quantity.eq(0), "open_revenue_gbp"].ne(0).any():
        raise ValueError("A closed or cancelled line must have zero open value")
    return events.sort_values("recorded_at", kind="stable")


def open_orders(events, month, products, issue_day=7):
    cutoff = pd.Timestamp(f"{month}-{issue_day + 1:02d}", tz="Europe/London")
    # Select the state before filtering by expected month. A rescheduled line
    # must not survive in the snapshot of its former month.
    latest = events.loc[events.recorded_at < cutoff].drop_duplicates("order_line_id", keep="last")
    eligible = latest.loc[latest.expected_invoice_month.eq(month) & latest.open_quantity.gt(0)]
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


def choose_order_increment(scored, require_robust=False):
    selection = scored.month.le("2011-05")
    remaining = scored.forecast - scored.observed
    rank = remaining.groupby(scored.month).rank(method="first", ascending=False)
    delta = scored.with_orders - scored.without_orders
    counts = (100, 481, scored["product"].nunique()) if require_robust else (100, 481, 2403)
    candidates = [(0, 0)] + [(count, gain) for count in counts for gain in (0.25, 0.5, 1)]
    options = {
        (count, gain): scored.observed
        + (remaining + gain * delta.where(rank.le(count), 0)).clip(lower=0)
        for count, gain in candidates
    }
    actual = scored.loc[selection, "actual"]
    baseline_error = scored.loc[selection, "forecast"] - actual
    tolerance = 0.05 * actual.sum()
    if not require_robust:
        tolerance = max(tolerance, abs(baseline_error.sum()))
    losses = {(0, 0): baseline_error.abs().sum()}
    for setting, forecast in options.items():
        if setting == (0, 0):
            continue
        error = forecast.loc[selection] - actual
        if abs(error.sum()) > tolerance:
            continue
        if require_robust:
            gains = baseline_error.abs() - error.abs()
            monthly = gains.groupby(scored.loc[selection, "month"]).sum()
            if gains.sum() <= max(0, monthly.max()):
                continue
        losses[setting] = error.abs().sum()
    chosen = min(losses, key=losses.get)
    print("Order-only adjustment selected before control:", chosen)
    return options[chosen]


def read_forecasts(source, month_start_control, issue_day, source_column, month_start_units=False):
    dtype = {"month": str, "product": str}
    rows = pd.read_csv(source, dtype=dtype)
    if month_start_control is not None:
        rows = pd.concat([rows, pd.read_csv(month_start_control, dtype=dtype)])
    if month_start_units or month_start_control is not None:
        if issue_day != 0:
            raise ValueError("Month-start unit exports require issue day 0")
        forecast_column = "forecast_units" if source_column == "forecast" else source_column
        rows["forecast"] = rows[forecast_column] / 10_000
        rows["actual"] = rows.actual_units / 10_000
        rows["observed_days"] = 0
        rows["observed"] = 0.0
    else:
        rows["forecast"] = rows[source_column]
    if rows.empty or rows[KEYS].isna().any().any() or rows.duplicated(KEYS).any():
        raise ValueError("Expected a unique forecast for each product and month")
    if not rows.month.str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all():
        raise ValueError("Expected forecast months in YYYY-MM format")
    if not rows.observed_days.eq(issue_day).all() or (issue_day == 0 and rows.observed.ne(0).any()):
        raise ValueError("Forecast inputs do not match the requested issue day")
    if not np.isfinite(rows[["forecast", "actual", "observed"]]).all().all():
        raise ValueError("Forecast, actual and observed revenue must be finite")
    return rows.sort_values(KEYS, ignore_index=True)


def validate_coverage(coverage, rows, issue_day):
    declared = pd.read_csv(coverage, dtype=str)
    if "issue_day" in declared:
        declared = declared.loc[declared.issue_day.eq(str(issue_day))]
    elif issue_day != 7:
        raise ValueError("Month-start coverage requires an explicit issue_day of 0")
    product_level = "product_id" in declared
    if product_level and issue_day != 0:
        raise ValueError("Product-level order coverage requires issue day 0")
    keys = ["month", "product_id"] if product_level else ["month"]
    if declared[keys].isna().any().any() or declared.duplicated(keys).any():
        raise ValueError("Coverage must contain unique, complete keys")
    complete = declared.loc[declared.complete.eq("true")]
    if product_level:
        available = pd.MultiIndex.from_frame(complete[keys])
        covered = pd.Series(pd.MultiIndex.from_frame(rows[KEYS]).isin(available), index=rows.index)
    else:
        covered = rows.month.isin(complete.month)
    if set(rows.loc[covered, "month"]) != set(rows.month):
        raise ValueError("Open order source must declare complete coverage at every issue date")
    return covered


def report_scores(partition, label, names, goal_wape):
    actual_total = partition.actual.sum()
    if actual_total <= 0:
        raise ValueError(f"{label}: expected positive actual revenue for WAPE")
    for name in names:
        error = partition[name] - partition.actual
        wape = 100 * error.abs().sum() / actual_total
        bias = 100 * error.sum() / actual_total
        print(label, name, "WAPE", wape, "bias", bias)
        if goal_wape is not None and label == "control":
            print(
                name,
                "target WAPE",
                goal_wape,
                "passes both gates",
                wape <= goal_wape and abs(bias) <= 5,
            )
    for scope, group in (
        ("all", partition),
        ("top100", partition.loc[partition.revenue_rank.le(100)]),
        ("top481", partition.loc[partition.revenue_rank.le(481)]),
    ):
        without = (group.without_orders - group.actual).abs().sum()
        with_orders = (group.with_orders - group.actual).abs().sum()
        print(
            label,
            scope,
            "rows",
            len(group),
            "rows with open orders",
            int(group.open_order_lines.gt(0).sum()),
            "rows with verified order coverage",
            int(group.order_covered.sum()),
            "actual GBP",
            group.actual.sum(),
            "absolute error saved GBP",
            without - with_orders,
        )


def evaluate(
    source,
    order_events,
    coverage,
    output,
    control_reference=None,
    goal_baseline=None,
    *,
    issue_day=7,
    month_start_control=None,
    source_column="forecast",
    month_start_units=False,
    order_increment=False,
):
    if issue_day not in (0, 7):
        raise ValueError("Issue day must be 0 or 7")
    if issue_day != 7 and (control_reference or goal_baseline):
        raise ValueError("The day-seven reference and five-point gate require issue day 7")
    if issue_day != 0 and order_increment:
        raise ValueError("The month-start order increment requires issue day 0")
    rows = read_forecasts(source, month_start_control, issue_day, source_column, month_start_units)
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
        goal_wape = (
            100 * (target_rows.pooled - target_rows.actual).abs().sum() / target_rows.actual.sum()
            - 5
        )
    rows["order_covered"] = validate_coverage(coverage, rows, issue_day)
    events = read_events(order_events)
    covered = rows.loc[rows.order_covered]
    if not events.product_id.isin(covered["product"]).any():
        raise ValueError("No matching products between order history and covered forecasts")
    if (rows.actual - rows.observed < -0.0001).any():
        raise ValueError("Observed revenue exceeds the final monthly revenue")
    rows["without_orders"] = np.nan
    rows["with_orders"] = np.nan

    prior = []
    for month, group in covered.groupby("month"):
        snapshot = open_orders(events, month, group["product"], issue_day)
        observed = group.observed.to_numpy()
        baseline = np.maximum(0, group.forecast.to_numpy() - observed)
        scale = np.maximum(10, baseline + observed)
        common = np.column_stack([np.log1p(scale), observed / scale, baseline / scale])
        booked = snapshot.value.to_numpy()
        rows.loc[group.index, "open_order_gbp"] = booked
        rows.loc[group.index, "open_order_lines"] = snapshot.lines.to_numpy()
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
                rows.loc[group.index, name] = observed + np.maximum(0, baseline + correction)
        prior.append((common, enriched, scale, (actual_remaining - baseline) / scale))

    scored_months = rows.loc[rows.with_orders.notna(), "month"].unique()
    fallback = rows.month.isin(scored_months) & ~rows.order_covered
    for name in ("without_orders", "with_orders"):
        rows.loc[fallback, name] = rows.loc[fallback, "forecast"]
    scored = rows.loc[rows.month.isin(scored_months)]
    selection = scored.month <= "2011-05"
    if not selection.any() or selection.all():
        raise ValueError("Expected scored months in both historical partitions")
    if not scored.loc[~selection, "open_order_lines"].gt(0).any():
        raise ValueError("No open orders available within the historical control")
    rows["revenue_rank"] = (
        (rows.forecast - rows.observed).groupby(rows.month).rank(method="first", ascending=False)
    )
    names = ["forecast", "without_orders", "with_orders"]
    if control_reference or order_increment:
        rows["order_increment"] = choose_order_increment(scored, require_robust=order_increment)
        names.append("order_increment")
    for label, partition in rows.loc[scored.index].groupby(
        np.where(selection, "selection", "control")
    ):
        report_scores(partition, label, names, goal_wape)
    rows[
        [
            "month",
            "product",
            "observed",
            "actual",
            "forecast",
            "open_order_gbp",
            "order_covered",
            *names[1:],
        ]
    ].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "order_events", "coverage", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--control-reference", type=Path)
    parser.add_argument("--goal-baseline", type=Path)
    parser.add_argument("--issue-day", type=int, choices=(0, 7), default=7)
    parser.add_argument("--month-start-control", type=Path)
    parser.add_argument("--month-start-units", action="store_true")
    parser.add_argument("--source-column", default="forecast")
    parser.add_argument("--order-increment", action="store_true")
    evaluate(**vars(parser.parse_args()))
