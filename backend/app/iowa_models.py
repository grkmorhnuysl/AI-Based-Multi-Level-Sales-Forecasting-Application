"""Iowa fixed-origin adapter for the versioned Phase 5 methods."""

import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from datetime import date
from functools import lru_cache
from pathlib import Path

from app.iowa_import import IowaInput

VERSION = "iowa-fixed-origin-v1"
PHASE5 = {
    "company": ("damped_real_level_trend", 24),
    "region": ("pooled_boost_calendar", 60),
    "product": ("pooled_boost_calendar", 60),
    "customer": ("pooled_boost_sales", 60),
}
CATBOOST_PARAMETERS = {
    "iterations": 100,
    "depth": 4,
    "learning_rate": 0.08,
    "loss_function": "MAE",
    "random_seed": 41,
    "thread_count": 2,
}
CATBOOST_FEATURES = [
    "last_year_seasonal_ratio",
    "log_level",
    "activity",
    "recent_ratio",
    "log_unit_value",
    "month_index",
]
REPO = Path(os.getenv("IOWA_RESEARCH_ROOT", str(Path(__file__).resolve().parents[2])))


def shift(month, delta):
    year, offset = divmod(month.year * 12 + month.month - 1 + delta, 12)
    return date(year, offset + 1, 1)


def stable_hash(value):
    encoded = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


@lru_cache(maxsize=1)
def research():
    scripts = str(REPO / "scripts")
    sys.path.insert(0, scripts)
    try:
        import iowa_phase_five
        import numpy
        import pandas

        return iowa_phase_five, numpy, pandas
    finally:
        sys.path.remove(scripts)


def history(connection, dataset_id, scope, origin):
    rows = connection.execute(
        """SELECT scope, entity, month, cents, bottles FROM iowa_month
           WHERE dataset_id = %s AND scope IN ('company', %s) AND month >= %s AND month < %s
           ORDER BY month, entity""",
        (dataset_id, scope, shift(origin, -120), origin),
    ).fetchall()
    values = defaultdict(dict)
    company = {}
    for dimension, entity, month, cents, bottles in rows:
        if dimension == "company":
            company[month] = cents
        if dimension == scope:
            values[month][entity] = (cents, bottles)
    return values, company


def eligible(values, origin, scope):
    activity = defaultdict(int)
    for delta in range(-12, 0):
        for entity in values.get(shift(origin, delta), {}):
            activity[entity] += 1
    return sorted(key for key, count in activity.items() if scope == "company" or count >= 6)


def complete(company, origin, length):
    return all(shift(origin, delta) in company for delta in range(-length, 0))


def actuals(values, origin, offsets, labels, column=0):
    return [
        [values.get(shift(origin, delta), {}).get(entity, (0, 0))[column] for entity in labels]
        for delta in offsets
    ]


def cpi_snapshot(connection, origin):
    return connection.execute(
        """SELECT sha256, source, version, published_at, revised_at, observations
           FROM iowa_external_snapshot
           WHERE series = 'CPIAUCNS' AND geography = 'US'
            AND coalesce(revised_at, published_at) < %s
           ORDER BY coalesce(revised_at, published_at) DESC, published_at DESC, sha256 LIMIT 1""",
        (origin,),
    ).fetchone()


def method_points(connection, values, company, labels, origin, scope, requested, expected=None):
    """Return USD values before final currency rounding, with recorded provenance."""
    method, width = PHASE5[scope] if requested == "phase5" else (requested, 12)
    fallback = None
    source = None
    if (
        requested == "phase5"
        and expected not in {"seasonal_naive", "naive"}
        and complete(company, origin, width)
    ):
        try:
            core, np, pd = research()
            months = [shift(origin, offset).isoformat()[:7] for offset in range(-width, 12)]
            y = np.asarray(actuals(values, origin, range(-width, 0), labels), dtype=float) / 100
            days = core.ordering_days(months, origin.isoformat()[:7])
            if scope == "company":
                snapshot = cpi_snapshot(connection, origin)
                if snapshot is None:
                    raise IowaInput("IowaCpiUnavailable", "No CPI snapshot known at this origin")
                checksum, provider, version, release, revision, entries = snapshot
                observations = pd.Series(
                    {pd.Period(row["month"], freq="M"): row["value"] for row in entries}
                ).sort_index()
                if observations.empty or observations.index.max() >= pd.Period(origin, freq="M"):
                    raise IowaInput("IowaCpiUnavailable", "No admissible CPI observations")
                path = core.inflation_path(months, observations)
                points = core.level_forecast(y, days, path, trend=True)
                source = {
                    "series": "CPIAUCNS",
                    "sha256": checksum,
                    "source": provider,
                    "version": version,
                    "published_at": release.isoformat(),
                    "revised_at": revision.isoformat() if revision else None,
                }
            else:
                quantities = np.asarray(actuals(values, origin, range(-width, 0), labels, 1))
                points = core.pooled_boost(y, quantities, days, scope != "customer")
            if not np.isfinite(points).all():
                raise IowaInput("IowaFeatureUnavailable", "Required model features are unavailable")
            return method, width, points.tolist(), source, None
        except (ImportError, ModuleNotFoundError):
            fallback = "optional_research_runtime_unavailable"
        except (IowaInput, KeyError):
            fallback = "origin_safe_external_data_unavailable"
    elif requested == "phase5":
        fallback = "insufficient_complete_history_for_requested_model"
    if expected is not None and expected not in {"seasonal_naive", "naive"}:
        return None, width, [], source, fallback
    method = expected or ("seasonal_naive" if requested == "phase5" else requested)
    previous = actuals(values, origin, range(-12, 0), labels)
    if method == "naive":
        previous = [previous[-1]] * 12
    return method, 12, [[value / 100 for value in month] for month in previous], None, fallback


def validation(connection, values, company, origin, scope, requested, fitted):
    # Expanding history may include consumed years. Validation targets can only use development.
    windows, offsets, predictions, residuals = [], [], [], []
    for delta in range(-12, -109, -12):
        start = shift(origin, delta)
        years = {shift(start, h).year for h in range(12)}
        if not years <= (set(range(2013, 2018)) | set(range(2019, 2024))):
            continue
        if not complete(company, start, 12) or not complete(company, shift(start, 12), 12):
            continue
        labels = eligible(values, start, scope)
        if not labels:
            continue
        method, _, point, _, _ = method_points(
            connection, values, company, labels, start, scope, requested, expected=fitted
        )
        if method != fitted:
            continue
        realized = actuals(values, start, range(12), labels)
        windows.append(start.isoformat())
        actual = [[value / 100 for value in row] for row in realized]
        offsets.extend(value for row in actual for value in row)
        predictions.extend(value for row in point for value in row)
        scale = [
            max(1, sum(point[month][i] for month in range(12)) / 12) for i in range(len(labels))
        ]
        residuals.append(
            [
                [abs(a - b) / scale[i] for i, (a, b) in enumerate(zip(aa, bb, strict=True))]
                for aa, bb in zip(actual, point, strict=True)
            ]
        )
        if len(windows) == 2:
            break
    if not windows:
        return None, None
    delta = [forecast - actual for actual, forecast in zip(offsets, predictions, strict=True)]
    denominator = sum(offsets)
    report = {
        "kind": "development_only_rolling_diagnostics",
        "origins": windows,
        "observations": len(delta),
        "mae": sum(map(abs, delta)) / len(delta),
        "rmse": math.sqrt(sum(value**2 for value in delta) / len(delta)),
        "wape": 100 * sum(map(abs, delta)) / denominator if denominator else None,
        "bias": 100 * sum(delta) / denominator if denominator else None,
    }
    if len(windows) < 2:
        return report, None
    bands = {}
    for probability in (0.8, 0.95):
        buckets = []
        for start in (0, 6):
            errors = sorted(
                value
                for window in residuals
                for month in window[start : start + 6]
                for value in month
            )
            buckets.append(errors[math.ceil(probability * (len(errors) - 1))])
        bands[str(probability)] = buckets
    return report, bands


def train(connection, dataset_id, scope, origin, requested):
    values, company = history(connection, dataset_id, scope, origin)
    if not complete(company, origin, 12):
        raise IowaInput(
            "IowaIncompleteHistory", "Twelve consecutive positive company months required"
        )
    labels = eligible(values, origin, scope)
    if not labels:
        raise IowaInput("IowaEmptyCohort", "No series has at least six positive months")
    method, width, point, source, fallback = method_points(
        connection, values, company, labels, origin, scope, requested
    )
    metrics, bands = validation(connection, values, company, origin, scope, requested, method)
    trailing = range(-12, 0)
    covered = sum(sum(row) for row in actuals(values, origin, trailing, labels))
    total = sum(company[shift(origin, delta)] for delta in trailing)
    features = ["seasonal_lag_12"] if method == "seasonal_naive" else ["last_month_sales"]
    parameters = {"season_length": 12} if method == "seasonal_naive" else {}
    if method.startswith("pooled_boost"):
        features = CATBOOST_FEATURES + (["ordering_day_ratio"] if scope != "customer" else [])
        parameters = CATBOOST_PARAMETERS
    elif method == "damped_real_level_trend":
        features = ["sale_cents", "federal_order_days", "origin_safe_cpi_path"]
        parameters = {"damping": 0.5, "annual_log_growth_clip": 0.2, "season_half_life_years": 2}
    return {
        "version": VERSION,
        "method": method,
        "requested_method": requested,
        "selection": "published_phase5_choice" if requested == "phase5" else "explicit_reference",
        "fallback": fallback,
        "features": features,
        "parameters": parameters,
        "external_source": source,
        "fit_start": shift(origin, -width).isoformat(),
        "fit_end": shift(origin, -1).isoformat(),
        "origin": origin.isoformat(),
        "metrics": metrics,
        "bands": bands,
        "interval_status": "development_calibrated"
        if bands
        else "insufficient_development_calibration",
        "training_revenue_coverage": 100 * covered / total,
        "predictions": {entity: [month[i] for month in point] for i, entity in enumerate(labels)},
    }


def forecast_points(artifact, entity, horizon):
    data = artifact["predictions"].get(entity)
    if data is None:
        raise IowaInput("IowaUnknownEntity", "Entity is outside the trained cohort", status=404)
    origin = date.fromisoformat(artifact["origin"])
    scale = max(sum(data) / 12, 1)
    records = []
    for n, amount in enumerate(data[:horizon]):
        bands = {}
        if artifact["bands"]:
            for probability, groups in artifact["bands"].items():
                width = groups[n // 6] * scale
                bands[probability] = [round(max(0, amount - width), 2), round(amount + width, 2)]
        records.append(
            {"month": shift(origin, n).isoformat(), "revenue": round(amount, 2), "intervals": bands}
        )
    return records
