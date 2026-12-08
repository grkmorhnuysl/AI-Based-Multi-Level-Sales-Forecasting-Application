"""Calculate the current month's product revenue update from day-21 sales."""

import csv
from collections import defaultdict
from datetime import timedelta
from io import StringIO

from app.forecast_metrics import percentage_errors
from app.monthly_sales import SeriesError

METHOD = "day21_calendar_v1"
PRIOR = 2000 * 10000


def read_baseline(raw, month):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    if not {"month", "product", "forecast_units"}.issubset(reader.fieldnames or ()):
        raise ValueError("CSV için month, product ve forecast_units sütunları gerekli.")
    forecasts = {}
    for row in reader:
        if row["month"] != month:
            continue
        product = row["product"]
        value = row["forecast_units"]
        if (
            not product
            or product in forecasts
            or not value
            or not value.isascii()
            or not value.isdecimal()
        ):
            raise ValueError("Her ürün için tek bir negatif olmayan tam sayı tahmin gerekli.")
        forecasts[product] = int(value)
    if not forecasts:
        raise ValueError("Seçilen ay için ay başı ürün tahmini bulunamadı.")
    return forecasts


def next_month(month):
    return (month + timedelta(days=32)).replace(day=1)


def predict(month, baseline, daily_sales):
    cutoff = month.replace(day=21)
    prior_start = month.replace(year=month.year - 1)
    prior_end = next_month(prior_start)
    end = next_month(month)
    observed, history, tail = (defaultdict(int) for _ in range(3))
    weekday_sales = [0] * 7
    trading = set()
    recent_start = cutoff - timedelta(days=83)
    for day, product, revenue in daily_sales:
        if day > cutoff or product not in baseline:
            continue
        if day >= month:
            observed[product] += revenue
        elif day >= prior_start:
            history[product] += revenue
            if day.day > 21:
                tail[product] += revenue
            if day < prior_end and revenue > 0:
                trading.add(day)
        if day >= recent_start:
            weekday_sales[day.weekday()] += revenue
    if len(trading) >= 10 and (prior_end - max(trading)).days >= 6:
        end = month.replace(day=max(trading).day) + timedelta(days=1)
    remaining_exposure = sum(
        weekday_sales[(cutoff.weekday() + offset) % 7] for offset in range(1, (end - cutoff).days)
    )
    exposure = 3 * sum(weekday_sales) + remaining_exposure
    budget = sum(baseline.values()) * remaining_exposure / exposure if exposure else 0
    pooled = sum(tail.values()) / sum(history.values()) if history else 0.25
    planned = {
        product: amount * (tail[product] + PRIOR * pooled) / (history[product] + PRIOR)
        for product, amount in baseline.items()
    }
    plans, sales, total = sum(planned.values()), sum(observed.values()), sum(baseline.values())
    rows = []
    for product, amount in sorted(baseline.items()):
        plan_share = (
            planned[product] / plans if plans else (amount / total if total else 1 / len(baseline))
        )
        sales_share = observed[product] / sales if sales else plan_share
        remaining = round(budget * (plan_share + sales_share) / 2)
        rows.append(
            {
                "product": product,
                "observed_units": observed[product],
                "remaining_forecast_units": remaining,
                "forecast_units": observed[product] + remaining,
            }
        )
    return rows


def estimate(connection, dataset_id, month, complete_through, baseline):
    dataset = connection.execute(
        "SELECT coverage, currency FROM dataset WHERE id = %s", (dataset_id,)
    ).fetchone()
    if dataset is None:
        raise SeriesError(404, "NotFound", "Veri kümesi bulunamadı.")
    coverage, currency = dataset
    cutoff = month.replace(day=21)
    label = month.isoformat()[:7]
    complete = set(coverage["complete_months"])
    covered = label in complete or label in coverage["partial_months"]
    if not covered or complete_through < cutoff:
        raise SeriesError(422, "IncompleteSales", "Aya ait satışlar 21. güne kadar tam olmalı.")
    start = month.replace(year=month.year - 1)
    previous = month
    for _ in range(3):
        previous = (previous - timedelta(days=1)).replace(day=1)
        if previous.isoformat()[:7] not in complete:
            raise SeriesError(422, "IncompleteHistory", "Önceki üç ayın satışları tam olmalı.")
    with connection.cursor() as cursor:
        daily = cursor.execute(
            """
            SELECT sale_date, product_id, SUM(revenue) * 10000 FROM sale
            WHERE dataset_id = %s AND sale_date BETWEEN %s AND %s AND product_id = ANY(%s)
            GROUP BY sale_date, product_id
            """,
            (dataset_id, start, cutoff, list(baseline)),
        )
        rows = predict(
            month, baseline, ((day, product, int(value)) for day, product, value in daily)
        )
    metrics = None
    if label in complete:
        actual = dict(
            connection.execute(
                """
            SELECT product_id, SUM(revenue) * 10000 FROM sale
            WHERE dataset_id = %s AND sale_date >= %s AND sale_date < %s AND product_id = ANY(%s)
            GROUP BY product_id
            """,
                (dataset_id, month, next_month(month), list(baseline)),
            )
        )
        for row in rows:
            row["actual_units"] = int(actual.get(row["product"], 0))
        errors = [row["forecast_units"] - row["actual_units"] for row in rows]
        metrics = percentage_errors(sum(actual.values()), sum(map(abs, errors)), sum(errors))
    return {
        "method": METHOD,
        "month": label,
        "sales_through": cutoff,
        "currency": currency,
        "minor_unit_scale": 10000,
        "metrics": metrics,
        "products": rows,
    }
