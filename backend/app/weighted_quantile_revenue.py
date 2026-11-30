"""Compare GBP-weighted direct revenue quantiles using closed daily histories."""

import numpy as np
import xgboost as xgb

from app.baselines import future_months
from app.model_series import month_index
from app.product_window_revenue import reconcile_monthly_totals
from app.renewal_revenue import main, month_start
from app.weekly_factor_revenue import factor_candidates

MINIMUM_MONTHS = 3
QUANTILES = (0.5, 0.65)


def closed_features(closed):
    """Scale each series by its long-window monthly rate and retain activity signals."""
    scale = np.maximum(1, 30 * closed[:, -364:].mean(axis=1))
    sold = closed > 0
    last = np.where(sold, np.arange(closed.shape[1]), -1).max(axis=1)
    first = np.where(sold, np.arange(closed.shape[1]), closed.shape[1]).min(axis=1)
    features = [
        np.log1p(scale),
        np.log1p(closed.shape[1] - 1 - last),
        np.log1p(closed.shape[1] - first),
    ]
    for window in (14, 28, 56, 91, 182):
        recent = closed[:, -window:]
        total = recent.sum(axis=1)
        active = (recent > 0).sum(axis=1)
        features.extend(
            (
                30 * total / (recent.shape[1] * scale),
                active / recent.shape[1],
                recent.max(axis=1) / np.maximum(1, total),
            )
        )
    weeks = closed[:, -56:].reshape(len(closed), 8, 7).sum(axis=2)
    features.extend(weeks[:, -4:].T / scale)
    features.append(weeks.std(axis=1) / scale)
    return np.column_stack(features).astype(np.float32), scale


def for_target(features, lead, days):
    return np.column_stack(
        (
            features,
            np.full(len(features), np.log1p(lead), dtype=np.float32),
            np.full(len(features), days / 30, dtype=np.float32),
        )
    )


def direct_rows(closed, boundaries):
    """Build labels only for complete months ending by the outer cutoff."""
    monthly = np.add.reduceat(closed, boundaries[:-1], axis=1)
    inputs, labels, weights = [], [], []
    for origin in range(MINIMUM_MONTHS, len(boundaries) - 1):
        seen = np.count_nonzero(monthly[:, :origin], axis=1) >= 2
        if not seen.any():
            continue
        features, scale = closed_features(closed[seen, : boundaries[origin]])
        for target in range(origin, len(boundaries) - 1):
            lead = target - origin + 1
            days = boundaries[target + 1] - boundaries[target]
            inputs.append(for_target(features, lead, days))
            labels.append(monthly[seen, target] / scale)
            weights.append(scale / np.sqrt(lead))
    return np.concatenate(inputs), np.concatenate(labels), np.concatenate(weights)


def predict_quantiles(closed, boundaries, days):
    inputs, labels, weights = direct_rows(closed, boundaries)
    train = xgb.QuantileDMatrix(
        inputs, label=labels, weight=weights / weights.mean(), max_bin=128, nthread=3
    )
    model = xgb.train(
        {
            "objective": "reg:quantileerror",
            "quantile_alpha": np.array(QUANTILES),
            "tree_method": "hist",
            "max_bin": 128,
            "max_depth": 4,
            "eta": 0.06,
            "nthread": 3,
            "seed": 42,
        },
        train,
        num_boost_round=90,
    )
    features, scale = closed_features(closed)
    max_lead = len(boundaries) - 1 - MINIMUM_MONTHS
    future = np.vstack(
        [for_target(features, min(lead, max_lead), size) for lead, size in enumerate(days, 1)]
    )
    values = model.inplace_predict(future).reshape(len(days), len(scale), len(QUANTILES))
    return np.sort(np.maximum(0, values), axis=-1) * scale[None, :, None]


def quantile_candidates(panel, start, months, reference):
    first = month_start(months[0])
    cutoff = (first - start).days
    first_month = start.isoformat()[:7]
    elapsed = month_index(months[0]) - month_index(first_month)
    history = (first_month, *future_months(first_month, elapsed))
    boundaries = [(month_start(month) - start).days for month in history]
    end = month_start(future_months(months[-1], 1)[0])
    offsets = [(month_start(month) - first).days for month in months] + [(end - first).days]
    values = predict_quantiles(panel[:, :cutoff] / 10000, boundaries, np.diff(offsets))
    median, higher = values[..., 0], values[..., 1]
    seasonal = factor_candidates(panel, start, months, reference)["local_seasonal_direct"]
    with_reference_total = reconcile_monthly_totals(median, reference)
    with_seasonal_total = reconcile_monthly_totals(median, seasonal)
    return {
        "gbp_weighted_median": median,
        "gbp_weighted_q65": higher,
        "gbp_weighted_median_with_reference": 0.75 * median + 0.25 * reference,
        "gbp_weighted_q65_with_reference": 0.75 * higher + 0.25 * reference,
        "gbp_weighted_median_with_weekly_season": 0.5 * (median + seasonal),
        "gbp_weighted_q65_with_weekly_season": 0.5 * (higher + seasonal),
        "gbp_median_keep_reference_total": 0.5 * (reference + with_reference_total),
        "gbp_median_keep_weekly_season_total": 0.5 * (seasonal + with_seasonal_total),
    }


if __name__ == "__main__":
    main(candidate_factory=lambda: quantile_candidates)
