"""Training-only segments and absolute error concentration for research folds."""

from collections import defaultdict
from math import fsum
from statistics import median

from app.forecast_metrics import summarize
from app.model_series import covered_series, month_index


def training_segments(snapshot, scope, entities, fit):
    profiles = {}
    for entity in entities:
        source = snapshot.series[scope][entity]
        history = covered_series(
            source, snapshot.complete - snapshot.partial, fit["start"], fit["end"]
        )
        last_sale = max((m for m, value in history.items() if value), default=None)
        sales = sum(value > 0 for value in history.values())
        profiles[entity] = {
            "volume": sum(history.values()),
            "zero_share": 1 - sales / len(history),
            "sales_frequency": sales / len(history),
            "age_months": month_index(fit["end"])
            - month_index(min(m for m in source if m <= fit["end"]))
            + 1,
            "recency_months": (
                month_index(fit["end"]) - month_index(last_sale) if last_sale else None
            ),
        }
    thresholds = {}
    for name in next(iter(profiles.values())):
        values = [p[name] for p in profiles.values() if p[name] is not None]
        thresholds[name] = median(values) if values else None
    return thresholds, {
        entity: {
            name: "unknown" if value is None else "lower" if value <= thresholds[name] else "upper"
            for name, value in profile.items()
        }
        for entity, profile in profiles.items()
    }


def segment_metrics(rows, segments):
    groups = defaultdict(list)
    for row in rows:
        for dimension, band in segments[row.entity].items():
            groups[dimension, band].append(row)
    return {f"{dimension}/{band}": summarize(group) for (dimension, band), group in groups.items()}


def error_concentration(rows, limit=10):
    errors = [(abs(r.actual - r.prediction), r) for r in rows]
    total = fsum(error for error, _ in errors)
    ranked = sorted(errors, key=lambda item: (-item[0], item[1].target_month, item[1].entity))
    return [
        {
            "entity": row.entity,
            "target_month": row.target_month,
            "actual": row.actual,
            "prediction": row.prediction,
            "absolute_error": error,
            "share_percent": 100 * error / total if total else None,
        }
        for error, row in ranked[:limit]
    ]
