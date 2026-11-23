"""Monthly feature experiment with strict target exclusion and lag coverage."""

from statistics import fmean, median, pstdev

from app.daily_revenue_activity import activity_features
from app.model_series import indexed_month, month_index

LAGS = (1, 2, 3, 6, 12)
WINDOWS = (3, 6, 12)


def monthly_features(series, target_month):
    target = month_index(target_month)
    prior = [series.get(indexed_month(target - lag)) for lag in range(1, 13)]
    if any(value is None for value in prior):
        return None
    features = {f"lag_{lag}": prior[lag - 1] for lag in LAGS}
    for window in WINDOWS:
        values = prior[:window]
        features.update(
            {
                f"mean_{window}": fmean(values),
                f"median_{window}": median(values),
                f"std_{window}": pstdev(values),
                f"zero_share_{window}": values.count(0) / window,
            }
        )
    features["months_since_sale"] = next(
        (i for i, value in enumerate(prior) if value > 0), len(prior)
    )
    return features


def monthly_training_features(cohort, cutoff):
    rows = []
    excluded = 0
    for entity, series in sorted(cohort.items()):
        before = len(rows)
        for month in sorted(series):
            if month > cutoff:
                break
            features = monthly_features(series, month)
            if features is not None:
                rows.append((entity, month, features, series[month]))
        excluded += len(rows) == before
    return rows, excluded


def origin_activity(activity, origin, scale):
    """Freeze daily windows at the first day after the last complete origin month."""
    if scale <= 0:
        raise ValueError("Activity scale must be positive")
    return activity_features(activity, indexed_month(month_index(origin) + 1), scale)
