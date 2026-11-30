"""Forecast shared weekly revenue factors using data available before each origin."""

import numpy as np

from app.baselines import future_months
from app.product_window_revenue import reconcile_monthly_totals
from app.renewal_revenue import main, month_start

RANKS = (4, 12)
WEEK = 7
MAX_WEEKS = 104


def closed_weeks(panel, cutoff):
    count = min(MAX_WEEKS, cutoff // WEEK)
    if count < 26:
        raise ValueError("Expected at least 26 complete weeks before the forecast origin")
    start = cutoff - WEEK * count
    return panel[:, start:cutoff].reshape(len(panel), count, WEEK).sum(axis=2) / 10000


def seasonal_basis(days):
    phase = np.asarray(days) * (2 * np.pi / 365.2425)
    return np.column_stack(
        (np.ones(len(phase)), np.sin(phase), np.cos(phase), np.sin(2 * phase), np.cos(2 * phase))
    )


def forecast_factors(scores, dates, future):
    """Fit annual harmonics and a damped autoregressive residual from closed weeks."""
    calendar = seasonal_basis(dates)
    penalty = np.diag([0, 8, 8, 12, 12])
    coef = np.linalg.solve(calendar.T @ calendar + penalty, calendar.T @ scores)
    residual = scores - calendar @ coef
    autocorrelation = (residual[1:] * residual[:-1]).sum(axis=0) / (
        0.05 + np.square(residual[:-1]).sum(axis=0)
    )
    damping = np.clip(autocorrelation, -0.6, 0.8)
    steps = np.arange(1, len(future) + 1)[:, None]
    return seasonal_basis(future) @ coef + residual[-1] * damping**steps


def weekly_predictions(weeks, origin, horizon):
    """Use a temporal Gram matrix to recover common variation across series."""
    scale = np.maximum(25, weeks.mean(axis=1))
    transformed = np.sqrt(weeks / scale[:, None])
    center = transformed.mean(axis=1)
    centered = transformed - center[:, None]
    importance = np.clip(np.sqrt(scale / np.median(scale)), 0.25, 4)
    weighted = centered * importance[:, None]
    _, vectors = np.linalg.eigh(weighted.T @ weighted)
    basis = vectors[:, -max(RANKS) :][:, ::-1]
    dates = origin - WEEK * np.arange(weeks.shape[1], 0, -1) + 3
    future = origin + WEEK * np.arange(horizon) + 3
    projection = forecast_factors(basis, dates, future)

    recent = weeks[:, -26:]
    robust_level = np.minimum(recent, np.quantile(recent, 0.9, axis=1)[:, None]).mean(axis=1)
    neutral = (0.5 * robust_level + 0.5 * np.median(recent, axis=1))[:, None]
    scale_floor = np.maximum(0.05, center**2)[:, None]

    variations = {"local_seasonal": forecast_factors(centered.T, dates, future).T}
    for rank in RANKS:
        loadings = centered @ basis[:, :rank]
        variations[f"factor_{rank}"] = loadings @ projection[:, :rank].T
    forecasts = {}
    for name, future_change in variations.items():
        normalized = np.square(np.maximum(0, center[:, None] + future_change))
        ratio = np.clip(normalized / scale_floor, 0.4, 2.5)
        forecasts[name] = neutral * ratio
    return forecasts, neutral


def to_monthly(weekly, breaks):
    """Apply each weekly estimate to its exact overlap with target calendar months."""
    daily = np.repeat(weekly / WEEK, WEEK, axis=1)[:, : breaks[-1]]
    return np.add.reduceat(daily, breaks[:-1], axis=1).T


def factor_candidates(panel, start, months, reference):
    first = month_start(months[0])
    cutoff = (first - start).days
    end = month_start(future_months(months[-1], 1)[0])
    breaks = [(month_start(month) - first).days for month in months] + [(end - first).days]
    horizon = (breaks[-1] + WEEK - 1) // WEEK
    predictions, neutral = weekly_predictions(
        closed_weeks(panel, cutoff), first.toordinal(), horizon
    )
    monthly_neutral = np.diff(breaks)[:, None] * neutral.T / WEEK
    result = {"weekly_level_direct": monthly_neutral}
    for name, values in predictions.items():
        monthly = to_monthly(values, breaks)
        ratio = np.divide(
            monthly, monthly_neutral, out=np.ones_like(monthly), where=monthly_neutral > 0
        )
        result[f"{name}_direct"] = monthly
        result[f"{name}_level_blend"] = 0.75 * monthly + 0.25 * reference
        result[f"{name}_distribution_blend"] = 0.5 * reference + 0.5 * reconcile_monthly_totals(
            monthly, reference
        )
        result[f"{name}_relative_change"] = reconcile_monthly_totals(
            reference * (0.5 + 0.5 * ratio), reference
        )
    return result


if __name__ == "__main__":
    main(candidate_factory=lambda: factor_candidates)
