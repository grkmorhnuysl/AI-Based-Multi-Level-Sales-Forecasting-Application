"""Compare immutable forecasts with an explicitly versioned actuals snapshot."""

from dataclasses import dataclass

from app.forecast_metrics import ForecastObservation, summarize
from app.model_series import month_index


@dataclass(frozen=True)
class SavedPoint:
    entity: str
    month: str
    prediction: float


def monitor(
    points,
    *,
    run_id,
    origin,
    scope,
    unit,
    actuals,
    snapshot_sha256,
    complete_months,
    closed_through,
    max_wape,
    max_absolute_bias,
    max_new_series_percent,
    known_entities=None,
    previous_new_series_percent=None,
    max_new_series_increase=None,
):
    if max_new_series_increase is not None and known_entities is None:
        raise ValueError("Monitoring new-series growth requires the original known cohort")
    points = tuple(points)
    closed_index = month_index(closed_through)
    if not points or len({(p.entity, p.month) for p in points}) != len(points):
        raise ValueError("Expected unique saved forecast points")
    if any(month_index(point.month) <= month_index(origin) for point in points):
        raise ValueError("Forecast points must follow the origin")
    if len(snapshot_sha256) != 64 or any(c not in "0123456789abcdef" for c in snapshot_sha256):
        raise ValueError("Expected a lowercase SHA-256 snapshot identifier")

    if known_entities is not None:
        known_entities = set(known_entities)
    reviews = []
    rows = []
    uncovered = []
    new_series = []
    for month in sorted({p.month for p in points if month_index(p.month) <= closed_index}):
        if month not in complete_months:
            reviews.append({"kind": "missing_complete_month", "month": month})
            continue
        month_points = [p for p in points if p.month == month]
        matched = {p.entity for p in month_points}
        realized = actuals.get(month, {})
        for point in month_points:
            rows.append(
                ForecastObservation(
                    run_id,
                    snapshot_sha256,
                    scope,
                    point.entity,
                    origin,
                    month,
                    month_index(month) - month_index(origin),
                    realized.get(point.entity, 0),
                    point.prediction,
                    unit,
                )
            )
        uncovered.extend((month, entity) for entity in sorted(realized.keys() - matched))
        known = matched if known_entities is None else known_entities
        new_count = len(realized.keys() - known)
        share = 100 * new_count / len(realized) if realized else 0
        new_series.append({"month": month, "series": new_count, "percent": share})
        if (
            max_new_series_increase is not None
            and previous_new_series_percent is not None
            and share - previous_new_series_percent > max_new_series_increase
        ):
            reviews.append(
                {
                    "kind": "new_series_share_increase",
                    "month": month,
                    "percentage_points": share - previous_new_series_percent,
                }
            )
        previous_new_series_percent = share
        if share > max_new_series_percent:
            kind = "uncovered_series_share" if known_entities is None else "new_series_share"
            reviews.append({"kind": kind, "month": month, "percent": share})
    metrics = summarize(rows) if rows else None
    if metrics:
        wape, bias = metrics["wape_percent"], metrics["bias_percent"]
        if wape is not None and wape > max_wape:
            reviews.append({"kind": "wape", "percent": wape})
        if bias is not None and abs(bias) > max_absolute_bias:
            reviews.append({"kind": "bias", "percent": bias})
    return {
        "run_id": run_id,
        "snapshot_sha256": snapshot_sha256,
        "metrics": metrics,
        "uncovered_entity_months": len(uncovered),
        "new_series_by_month": new_series if known_entities is not None else None,
        "reviews": reviews,
    }
