"""Research prediction intervals from disjoint, earlier validation windows."""

from collections import defaultdict
from math import ceil, fsum

from app.forecast_metrics import summarize


def evaluate_intervals(calibration_folds, scoring_rows, *, minimum_samples=20):
    """Measure coverage and width on later rows using earlier absolute residuals."""
    if type(minimum_samples) is not int or minimum_samples < 1:
        raise ValueError("Minimum sample count must be a positive integer")
    scoring_rows = tuple(scoring_rows)
    summarize(scoring_rows)
    cutoff = min(row.origin for row in scoring_rows)
    identity = (scoring_rows[0].scope, scoring_rows[0].unit)
    errors = defaultdict(list)
    seen = set()
    for fold in calibration_folds:
        fold = tuple(fold)
        summarize(fold)
        for row in fold:
            key = (row.entity, row.target_month)
            if (row.scope, row.unit) != identity or row.target_month > cutoff or key in seen:
                raise ValueError("Calibration needs matching, earlier, nonoverlapping observations")
            seen.add(key)
            errors[row.horizon].append(abs(row.actual - row.prediction))

    targets = defaultdict(list)
    for row in scoring_rows:
        targets[row.horizon].append(row)

    report = {}
    for horizon, rows in sorted(targets.items()):
        residuals = sorted(errors[horizon])
        levels = {}
        for level in (80, 95):
            rank = ceil((len(residuals) + 1) * level / 100)
            radius = (
                residuals[rank - 1]
                if len(residuals) >= minimum_samples and rank <= len(residuals)
                else None
            )
            intervals = []
            if radius is not None:
                for row in rows:
                    intervals.append(
                        (max(0, row.prediction - radius), row.prediction + radius, row.actual)
                    )
            levels[str(level)] = {
                "nominal_percent": level,
                "calibration_samples": len(residuals),
                "scoring_samples": len(rows),
                "radius": radius,
                "coverage_percent": (
                    100 * sum(low <= actual <= high for low, high, actual in intervals) / len(rows)
                    if intervals
                    else None
                ),
                "mean_width": (
                    fsum(high - low for low, high, _ in intervals) / len(rows)
                    if intervals
                    else None
                ),
                "reason": None if intervals else "InsufficientCalibration",
            }
        report[str(horizon)] = levels
    return report
