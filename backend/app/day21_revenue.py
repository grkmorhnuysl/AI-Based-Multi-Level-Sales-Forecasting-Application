# Ay içi güncelleme ekranı. Gerçekleşen satışları kalan günlere ayrılan bütçeyle birleştirir.
"""Calculate the current month's product revenue update from sales through the issue date."""

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from io import StringIO
from uuid import UUID

from app.forecast_metrics import percentage_errors
from app.monthly_sales import SeriesError

METHOD = "day21_calendar_v1"
TEMPO_METHOD = "day21_tempo_v1"
EARLY_METHOD = "early_tempo_v1"
DAILY_METHOD = "daily_tempo_v1"
METHODS = (METHOD, TEMPO_METHOD, EARLY_METHOD, DAILY_METHOD)
PRIOR = 2000 * 10000


@dataclass(frozen=True)
class Baseline:
    forecasts: dict[str, int]
    runs: dict[str, UUID]


def read_baseline(raw, month):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    if not {"month", "product", "forecast_units"}.issubset(reader.fieldnames or ()):
        raise ValueError("CSV için month, product ve forecast_units sütunları gerekli.")
    forecasts = {}
    runs = {}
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
        if run_id := row.get("forecast_run_id"):
            try:
                runs[product] = UUID(run_id)
            except ValueError as error:
                raise ValueError("Tahmin kaydı kimliği geçersiz.") from error
    if not forecasts:
        raise ValueError("Seçilen ay için ay başı ürün tahmini bulunamadı.")
    if runs and len(runs) != len(forecasts):
        raise ValueError("Tahmin kaydı kimliği, kullanıldığında her ürün satırı için gerekli.")
    return Baseline(forecasts, runs)


def next_month(month):
    return (month + timedelta(days=32)).replace(day=1)


def sales_coverage_through(coverage, month):
    label = month.isoformat()[:7]
    if label in coverage["complete_months"]:
        return next_month(month) - timedelta(days=1)
    if label in coverage["partial_months"]:
        if through := coverage.get("partial_complete_through", {}).get(label):
            return date.fromisoformat(through)
    return None


def has_recent_history(month, complete):
    previous = month
    for _ in range(3):
        previous = (previous - timedelta(days=1)).replace(day=1)
        if previous.isoformat()[:7] not in complete:
            return False
    return True


def available_months(coverage, cutoff_day=21):
    complete = set(coverage["complete_months"])
    available = []
    for label in sorted(complete | set(coverage["partial_months"]), reverse=True):
        month = date.fromisoformat(label + "-01")
        if 2 <= month.year <= 9998 and has_recent_history(month, complete):
            through = sales_coverage_through(coverage, month)
            if through is not None and through.day >= cutoff_day:
                available.append(label)
    return available


def issue_day(method):
    return 17 if method == EARLY_METHOD else 21


def predict(month, baseline, daily_sales, *, complete_history=None, method=METHOD, cutoff_day=None):
    if cutoff_day is None:
        cutoff_day = issue_day(method)
    if not 1 <= cutoff_day <= 28:
        raise ValueError("Expected cutoff day between 1 and 28")
    if method not in METHODS:
        raise ValueError("Bilinmeyen ay sonu tahmin yöntemi.")
    cutoff = month.replace(day=cutoff_day)
    prior_start = month.replace(year=month.year - 1)
    prior_end = next_month(prior_start)
    end = next_month(month)
    observed, history, tail = (defaultdict(int) for _ in range(3))
    recent = defaultdict(int)
    weekday_sales = [0] * 7
    trading = set()
    mix_start = cutoff - timedelta(days=27)
    recent_start = cutoff - timedelta(days=83)
    last_sale = 0
    for day, product, revenue in daily_sales:
        if day > cutoff or product not in baseline:
            continue
        if method in (EARLY_METHOD, DAILY_METHOD) and day >= mix_start:
            recent[product] += revenue
        if day >= month:
            observed[product] += revenue
            if revenue > 0:
                last_sale = max(last_sale, day.day)
        elif day >= prior_start and (
            complete_history is None or day.isoformat()[:7] in complete_history
        ):
            history[product] += revenue
            if day.day > cutoff_day:
                tail[product] += revenue
            if day < prior_end and revenue > 0:
                trading.add(day)
        if day >= recent_start:
            weekday_sales[day.weekday()] += revenue
    if (
        len(trading) >= 10
        and (
            max(trading).day > cutoff_day
            or (method == DAILY_METHOD and last_sale <= max(trading).day)
        )
        and (prior_end - max(trading)).days >= 6
    ):
        end = month.replace(day=max(trading).day) + timedelta(days=1)
    remaining_exposure = sum(
        weekday_sales[(cutoff.weekday() + offset) % 7] for offset in range(1, (end - cutoff).days)
    )
    elapsed = sum(weekday_sales[(month.weekday() + offset) % 7] for offset in range(cutoff_day))
    exposure = elapsed + remaining_exposure
    budget = sum(baseline.values()) * remaining_exposure / exposure if exposure else 0
    pooled = sum(tail.values()) / sum(history.values()) if history else 0.25
    planned = {
        product: amount * (tail[product] + PRIOR * pooled) / (history[product] + PRIOR)
        for product, amount in baseline.items()
    }
    plans, sales, total = sum(planned.values()), sum(observed.values()), sum(baseline.values())
    expected_observed = total - budget
    if method in (TEMPO_METHOD, EARLY_METHOD, DAILY_METHOD) and expected_observed > 0:
        # Shrink the observed pace toward the calendar plan.
        pace = (sales + PRIOR) / (expected_observed + PRIOR)
        budget *= 1 + 0.5 * (min(1.7, max(0.3, pace)) - 1)
    recent_total = sum(recent.values())
    robust = {}
    if method == DAILY_METHOD and recent_total and sales:
        for product, amount in baseline.items():
            # Dampen one-off bursts while retaining a contribution from new sales.
            prior = amount / total if total else 1 / len(baseline)
            current = observed[product] / sales
            pace_share = recent[product] / recent_total
            robust[product] = (prior * pace_share) ** 0.5 + 0.5 * (current + pace_share)
    robust_total = sum(robust.values())
    rows = []
    for product, amount in sorted(baseline.items()):
        plan_share = (
            planned[product] / plans if plans else (amount / total if total else 1 / len(baseline))
        )
        sales_share = observed[product] / sales if sales else plan_share
        share = (plan_share + sales_share) / 2
        if method == EARLY_METHOD and recent_total:
            share = 0.9 * (share + recent[product] / recent_total) / 2
        if robust_total:
            share = 0.93 * robust[product] / robust_total
        remaining = round(budget * share)
        rows.append(
            {
                "product": product,
                "observed_units": observed[product],
                "remaining_forecast_units": remaining,
                "forecast_units": observed[product] + remaining,
            }
        )
    return rows


def baseline_sources(connection, dataset_id, source_id, currency, month, baseline):
    if not baseline.runs:
        return []
    rows = connection.execute(
        """
        SELECT f.id, f.entity_id, f.model_id, f.dataset_id, f.completed_at,
               f.fit_end, p.value * 10000
        FROM forecast_run f JOIN forecast_point p ON p.run_id = f.id
        JOIN dataset d ON d.id = f.dataset_id
        WHERE f.id = ANY(%s) AND p.target_month = %s AND f.status = 'Completed'
          AND f.scope = 'product' AND f.target = 'revenue' AND d.currency = %s
          AND f.completed_at < (%s::date::timestamp AT TIME ZONE 'Europe/London')
          AND f.fit_end < %s
          AND (d.id = %s OR d.source ->> 'series_source_id' = %s)
        """,
        (list(baseline.runs.values()), month, currency, month, month, dataset_id, source_id),
    )
    verified = {
        product: (run_id, int(value), model_id, data_id, issued_at, fit_end)
        for run_id, product, model_id, data_id, issued_at, fit_end, value in rows
    }
    if any(
        (row := verified.get(product)) is None or row[:2] != (run_id, baseline.forecasts[product])
        for product, run_id in baseline.runs.items()
    ):
        raise SeriesError(
            422,
            "UnverifiedBaseline",
            "Ay başı tahmini kayıtlı çalışma, dönem, veri kaynağı ve tutarla eşleşmeli.",
        )
    return [
        {
            "product": product,
            "run_id": run_id,
            "model_id": model_id,
            "dataset_id": data_id,
            "issued_at": issued_at,
            "fit_end": fit_end,
        }
        for product, (run_id, _, model_id, data_id, issued_at, fit_end) in sorted(verified.items())
    ]


def product_totals(connection, dataset_id, start, end):
    return {
        product: int(amount)
        for product, amount in connection.execute(
            """
            SELECT product_id, SUM(revenue) * 10000 FROM sale
            WHERE dataset_id = %s AND sale_date >= %s AND sale_date < %s
            GROUP BY product_id
            """,
            (dataset_id, start, end),
        )
    }


def estimate(connection, dataset_id, month, complete_through, baseline, method=METHOD):
    dataset = connection.execute(
        "SELECT coverage, currency, source ->> 'series_source_id' FROM dataset WHERE id = %s",
        (dataset_id,),
    ).fetchone()
    if dataset is None:
        raise SeriesError(404, "NotFound", "Veri kümesi bulunamadı.")
    coverage, currency, source_id = dataset
    cutoff_day = issue_day(method)
    label = month.isoformat()[:7]
    complete = set(coverage["complete_months"])
    verified_through = sales_coverage_through(coverage, month)
    if method == DAILY_METHOD:
        through = (
            min(verified_through, complete_through)
            if verified_through and complete_through
            else verified_through
        )
        cutoff_day = (
            max(15, min(28, through.day)) if through and through.replace(day=1) == month else 15
        )
    cutoff = month.replace(day=cutoff_day)
    if (
        verified_through is None
        or verified_through < cutoff
        or (complete_through is not None and complete_through < cutoff)
    ):
        raise SeriesError(
            422,
            "IncompleteSales",
            f"Kaynakta satış kapsamı en az {cutoff_day}. güne kadar doğrulanmalı.",
        )
    start = month.replace(year=month.year - 1)
    if not has_recent_history(month, complete):
        raise SeriesError(422, "IncompleteHistory", "Önceki üç ayın satışları tam olmalı.")
    references = baseline_sources(connection, dataset_id, source_id, currency, month, baseline)
    forecasts = baseline.forecasts
    with connection.cursor() as cursor:
        daily = cursor.execute(
            """
            SELECT sale_date, product_id, SUM(revenue) * 10000 FROM sale
            WHERE dataset_id = %s AND sale_date BETWEEN %s AND %s AND product_id = ANY(%s)
            GROUP BY sale_date, product_id
            """,
            (dataset_id, start, cutoff, list(forecasts)),
        )
        rows = predict(
            month,
            forecasts,
            ((day, product, int(value)) for day, product, value in daily),
            complete_history=complete,
            method=method,
            cutoff_day=cutoff_day,
        )
    observed = product_totals(connection, dataset_id, month, cutoff + timedelta(days=1))
    metrics = None
    scope = {
        "forecast_products": len(forecasts),
        "observed_products": len(observed),
        "observed_products_in_forecast": len(observed.keys() & forecasts.keys()),
        "dataset_observed_units": sum(observed.values()),
        "forecast_observed_units": sum(observed.get(product, 0) for product in forecasts),
        "evaluated_products": 0,
        "evaluation_actual_units": None,
    }
    if label in complete:
        actual = product_totals(connection, dataset_id, month, next_month(month))
        for row in rows:
            row["actual_units"] = actual.get(row["product"], 0)
        if references:
            errors = [row["forecast_units"] - row["actual_units"] for row in rows]
            denominator = sum(row["actual_units"] for row in rows)
            metrics = percentage_errors(denominator, sum(map(abs, errors)), sum(errors))
            scope.update(evaluated_products=len(rows), evaluation_actual_units=denominator)
    return {
        "method": method,
        "month": label,
        "sales_through": cutoff,
        "verified_sales_through": verified_through,
        "baseline_status": "verified" if references else "unverified",
        "baseline_sources": references,
        "coverage": scope,
        "currency": currency,
        "minor_unit_scale": 10000,
        "metrics": metrics,
        "products": rows,
    }
