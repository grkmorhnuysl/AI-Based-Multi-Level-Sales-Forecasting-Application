"""Issue and evaluate the day-21 update for monthly product revenue."""

import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from app.product_window_revenue import load_reference, load_windows, month_start, next_month, score

OBSERVED_DAYS = 21
WEEKDAY_HISTORY = 84
REVENUE_PRIOR = 2000 * 10000


def bounds(windows, month):
    start = (month_start(month) - windows.start).days
    cutoff = start + OBSERVED_DAYS
    end = (next_month(month) - windows.start).days
    if cutoff < WEEKDAY_HISTORY or cutoff > windows.revenue.shape[1]:
        raise ValueError("Expected 84 days of sales history ending on the 21st day")
    return start, cutoff, end


def historical_tail(windows, month, year_ago):
    total = np.zeros(len(windows.revenue), dtype=np.int64)
    tail = np.zeros_like(total)
    current = max(windows.start, year_ago)
    while current < month_start(month):
        label = current.strftime("%Y-%m")
        start = (current - windows.start).days
        end = (next_month(label) - windows.start).days
        total += windows.actual(start, end)
        tail += windows.actual(start + OBSERVED_DAYS, end)
        current = next_month(label)
    pooled = tail.sum() / total.sum() if total.any() else 0.25
    return (tail + REVENUE_PRIOR * pooled) / (total + REVENUE_PRIOR)


def expected_close(daily, start, end, previous_start, previous_end):
    # Carry a sustained year-ago shutdown forward, keeping ordinary month-end dates.
    if previous_start >= 0:
        trading = np.flatnonzero(daily[previous_start:previous_end])
        if len(trading) >= 10 and previous_end - previous_start - trading[-1] - 1 >= 5:
            return min(end, start + trading[-1] + 1)
    return end


def shares(amounts, fallback):
    return amounts / amounts.sum() if amounts.any() else fallback


def predict(windows, month, month_start_forecast):
    """Return realized revenue, forecast remaining revenue and the unadjusted refresh."""
    start, cutoff, end = bounds(windows, month)
    day_one = month_start(month)
    year_ago = day_one.replace(year=day_one.year - 1)
    previous_label = year_ago.strftime("%Y-%m")
    previous_start = (year_ago - windows.start).days
    previous_end = (next_month(previous_label) - windows.start).days
    # Index only available dates. The calendar beyond the 21st contains weekdays, not sales.
    daily = windows.revenue[:, :cutoff].sum(axis=0)
    close = expected_close(daily, start, end, previous_start, previous_end)
    weekday_rate = daily[-WEEKDAY_HISTORY:].reshape(-1, 7).mean(axis=0)
    # Both the 84-day window and the next window start on the same weekday as day 22.
    early_exposure = weekday_rate.sum() * (OBSERVED_DAYS // 7)
    remaining_exposure = weekday_rate[np.arange(max(0, close - cutoff)) % 7].sum()
    exposure = early_exposure + remaining_exposure
    remaining_total = month_start_forecast.sum() * remaining_exposure / exposure if exposure else 0

    observed = windows.actual(start, cutoff)
    unadjusted_remaining = month_start_forecast * historical_tail(windows, month, year_ago)
    neutral = shares(month_start_forecast, np.full(len(observed), 1 / len(observed)))
    planned_share = shares(unadjusted_remaining, neutral)
    observed_share = shares(observed, planned_share)
    remaining = np.rint(remaining_total * (planned_share + observed_share) / 2).astype(np.int64)
    return observed, remaining, np.rint(unadjusted_remaining).astype(np.int64)


def forecast_rows(windows, month, products, baseline, actual=None):
    observed, remaining, unadjusted = predict(windows, month, baseline)
    cutoff = month_start(month).replace(day=OBSERVED_DAYS).isoformat()
    for index, product in enumerate(products):
        row = {
            "month": month,
            "product": product,
            "sales_through": cutoff,
            "observed_units": int(observed[index]),
            "remaining_forecast_units": int(remaining[index]),
            "forecast_units": int(observed[index] + remaining[index]),
            "month_start_forecast_units": int(baseline[index]),
        }
        if actual is not None:
            row["actual_units"] = int(actual[index])
            row["uncalibrated_update_units"] = int(observed[index] + unadjusted[index])
        yield row


def read_month_start(path, month):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["month"] == month]
    products = sorted(row["product"] for row in rows)
    baseline = {row["product"]: int(row["forecast_units"]) for row in rows}
    if (
        not products
        or len(baseline) != len(products)
        or not all(products)
        or min(baseline.values()) < 0
    ):
        raise ValueError("Expected a single nonnegative month-start forecast per product")
    return products, np.array([baseline[product] for product in products], dtype=np.int64)


def write_rows(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def issue(args):
    sales_through = month_start(args.month).replace(day=OBSERVED_DAYS)
    if args.complete_through < sales_through:
        raise ValueError("Sales must be complete through the 21st day of the target month")
    products, baseline = read_month_start(args.month_start_forecasts, args.month)
    windows = load_windows(
        args.sales, products, month_start(args.history_start), sales_through + timedelta(days=1)
    )
    write_rows(args.output, list(forecast_rows(windows, args.month, products, baseline)))


def backtest(args):
    selected = load_reference(args.selection)
    control = load_reference(args.control)
    months, products = selected[:2]
    if products != control[1] or months[-1] >= control[0][0]:
        raise ValueError("Expected one fixed product cohort and separate ordered periods")
    windows = load_windows(
        args.sales, products, month_start(args.history_start), next_month(control[0][-1])
    )
    rows = []
    report = {
        "classification": "seen_historical_exploration",
        "observed_days": OBSERVED_DAYS,
        "products": len(products),
    }
    for period, (target_months, _, actual, baseline) in (
        ("selection", selected),
        ("historical_control", control),
    ):
        partition = []
        for month, realized, start_forecast in zip(target_months, actual, baseline, strict=True):
            start, _, end = bounds(windows, month)
            if not np.array_equal(realized, windows.actual(start, end)):
                raise ValueError(f"Canonical sales differ from the reference actuals in {month}")
            partition.extend(forecast_rows(windows, month, products, start_forecast, realized))
        before = np.array([row["uncalibrated_update_units"] for row in partition])
        after = np.array([row["forecast_units"] for row in partition])
        metrics = score(actual.ravel(), after)
        wape, bias = metrics["wape_percent"], metrics["bias_percent"]
        report[period] = {
            "rows": len(partition),
            "month_start": score(actual, baseline),
            "uncalibrated_update": score(actual.ravel(), before),
            "day_21_update": metrics,
            "meets_thresholds": wape is not None and wape <= 25 and abs(bias) <= 5,
        }
        rows.extend({"partition": period, **row} for row in partition)
    write_rows(args.output, rows)
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    evaluate = commands.add_parser("backtest", help="Compare both methods at the day-21 cutoff")
    evaluate.set_defaults(command=backtest)
    for name in ("sales", "selection", "control", "output"):
        evaluate.add_argument(name, type=Path)

    forecast = commands.add_parser(
        "issue", help="Forecast one month using closed sales through day 21"
    )
    forecast.set_defaults(command=issue)
    forecast.add_argument("sales", type=Path)
    forecast.add_argument("month_start_forecasts", type=Path)
    forecast.add_argument("month")
    forecast.add_argument("output", type=Path)
    forecast.add_argument("--complete-through", type=date.fromisoformat, required=True)
    for command in (evaluate, forecast):
        command.add_argument("--history-start", default="2009-12")
    args = parser.parse_args()
    try:
        args.command(args)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
