"""Compare revenue forecasts from persistent weekly activity states."""

from math import comb

import numpy as np

from app.baselines import future_months
from app.product_window_revenue import reconcile_monthly_totals
from app.renewal_revenue import main, month_start
from app.weekly_factor_revenue import WEEK, factor_candidates

MAX_WEEKS = 78
TRANSITION_PRIOR = np.array([[30.0, 5.0], [5.0, 30.0]])
EMISSION_PRIOR_DAYS = 14


def stationary(transition):
    slow, regular = transition[1, 0], transition[0, 1]
    return np.array([slow, regular]) / (slow + regular)


def posterior_states(counts, started, rates, transition):
    """Filter and smooth entity histories, then count observed state transitions."""
    log_p = counts[..., None] * np.log(rates) + (WEEK - counts[..., None]) * np.log1p(-rates)
    evidence = np.exp(log_p - log_p.max(axis=-1, keepdims=True))
    evidence[~started] = 1
    filtered, backward = np.empty_like(evidence), np.ones_like(evidence)
    prior = stationary(transition)
    for t, observation in enumerate(evidence):
        update = prior * observation
        filtered[t] = update / update.sum(axis=-1, keepdims=True)
        prior = filtered[t] @ transition

    expected = TRANSITION_PRIOR.copy()
    for t in range(len(counts) - 2, -1, -1):
        next_likelihood = backward[t + 1] * evidence[t + 1]
        update = next_likelihood @ transition.T
        backward[t] = update / update.sum(axis=-1, keepdims=True)
        joint = filtered[t, :, :, None] * transition * next_likelihood[:, None, :]
        total = joint.sum(axis=(1, 2), keepdims=True)
        expected += (joint / total)[started[t]].sum(axis=0)

    smoothed = filtered * backward
    return smoothed / smoothed.sum(axis=-1, keepdims=True), expected


def fit_activity(counts):
    """Fit group transitions and regularize the two sale-day rates per series."""
    started = np.cumsum(counts > 0, axis=0) > 0
    hits = counts.sum(axis=0)
    odds = (hits + 1) / (WEEK * started.sum(axis=0) - hits + 2)
    shifted_odds = odds[:, None] * np.array([1 / 3, 2])
    prior_rates = shifted_odds / (1 + shifted_odds)
    rates, transition = prior_rates.copy(), np.array([[0.93, 0.07], [0.10, 0.90]])
    for _ in range(12):
        states, expected = posterior_states(counts, started, rates, transition)
        supported = states * started[..., None]
        exposure = WEEK * supported.sum(axis=0)
        sales = (supported * counts[..., None]).sum(axis=0)
        rates = (sales + EMISSION_PRIOR_DAYS * prior_rates) / (exposure + EMISSION_PRIOR_DAYS)
        transition = expected / expected.sum(axis=-1, keepdims=True)
    states, _ = posterior_states(counts, started, rates, transition)
    return rates, transition, states


def typical_amounts(weeks, counts, states):
    """Combine capped and uncapped sale-day values, shrinking state-specific averages."""
    sales = weeks.transpose(1, 0, 2).reshape(len(weeks[0]), -1)
    active = counts.sum(axis=0)
    ordered = np.sort(sales, axis=1)
    rank = sales.shape[1] - active + np.maximum(0, (9 * active - 1) // 10)
    cap = ordered[np.arange(len(sales)), np.minimum(rank, sales.shape[1] - 1)]
    trimmed = (0.5 * weeks + 0.5 * np.minimum(weeks, cap[None, :, None])).sum(axis=2)
    typical = trimmed.sum(axis=0) / np.maximum(1, active)
    state_days = (states * counts[..., None]).sum(axis=0)
    state_revenue = (states * trimmed[..., None]).sum(axis=0)
    return typical, (state_revenue + 8 * typical[:, None]) / (state_days + 8)


def binomial_probabilities(rates, days):
    k = np.arange(days + 1)
    coefficients = np.array([comb(days, n) for n in k])
    return coefficients * rates[..., None] ** k * (1 - rates[..., None]) ** (days - k)


def monthly_count_median(rates, transition, week_states, start, end):
    """Convolve sale-day counts across the weeks intersecting the calendar month."""
    current = week_states[start // WEEK]
    joined = current[..., None]
    for week in range(start // WEEK, (end - 1) // WEEK + 1):
        if week > start // WEEK:
            joined = transition.T @ joined
        overlap = min(end, WEEK * (week + 1)) - max(start, WEEK * week)
        probabilities = binomial_probabilities(rates, overlap)
        previous_days = joined.shape[-1]
        distribution = np.zeros((*rates.shape, previous_days + overlap))
        for count in range(overlap + 1):
            distribution[..., count : count + previous_days] += (
                joined * probabilities[..., count, None]
            )
        joined = distribution
    return (np.cumsum(joined.sum(axis=1), axis=-1) < 0.5).sum(axis=-1)


def regime_forecasts(weeks, breaks):
    counts = (weeks > 0).sum(axis=-1)
    rates, transition, states = fit_activity(counts)
    typical, state_amount = typical_amounts(weeks, counts, states)
    days = np.arange(breaks[-1])
    first = states[-1] @ transition
    projected = [first]
    for _ in range(days[-1] // WEEK):
        projected.append(projected[-1] @ transition)
    week_states = np.stack(projected)
    sale_rate = (week_states * rates).sum(axis=-1)
    revenue_rate = (week_states * rates * state_amount).sum(axis=-1)
    expected = np.add.reduceat(revenue_rate[days // WEEK], breaks[:-1], axis=0)
    occurrences = np.stack(
        [
            monthly_count_median(rates, transition, week_states, low, high)
            for low, high in zip(breaks[:-1], breaks[1:], strict=True)
        ]
    )
    stationary_rate = rates @ stationary(transition)
    day_baseline = np.diff(breaks)[:, None] * stationary_rate
    active_days = np.add.reduceat(sale_rate[days // WEEK], breaks[:-1], axis=0)
    ratio = np.divide(
        active_days, day_baseline, out=np.ones_like(active_days), where=day_baseline > 0
    )
    observed = WEEK * (np.cumsum(counts > 0, axis=0) > 0).sum(axis=0)
    static_rate = counts.sum(axis=0) / np.maximum(1, observed)
    static = np.diff(breaks)[:, None] * static_rate * typical
    return expected, occurrences * typical, ratio, static


def regime_candidates(panel, start, months, reference):
    first = month_start(months[0])
    cutoff = (first - start).days
    count = min(MAX_WEEKS, cutoff // WEEK)
    weeks = panel[:, cutoff - count * WEEK : cutoff].reshape(len(panel), count, WEEK)
    weeks = weeks.transpose(1, 0, 2) / 10000
    end = month_start(future_months(months[-1], 1)[0])
    breaks = [(month_start(month) - first).days for month in months] + [(end - first).days]
    expected, median, impact, static = regime_forecasts(weeks, breaks)
    season = factor_candidates(panel, start, months, reference)["local_seasonal_direct"]
    timing = np.clip(impact, 0.4, 2.5)
    return {
        "activity_static": static,
        "regime_expected": expected,
        "regime_median_days": median,
        "regime_median_mean_mix": 0.5 * (median + expected),
        "regime_expected_with_reference": 0.5 * (expected + reference),
        "regime_timing_on_weekly_season": season * (0.5 + 0.5 * timing),
        "regime_reference_distribution": 0.5
        * (reference + reconcile_monthly_totals(expected, reference)),
        "regime_reference_timing": reconcile_monthly_totals(
            reference * (0.5 + 0.5 * timing), reference
        ),
    }


if __name__ == "__main__":
    main(candidate_factory=lambda: regime_candidates, detailed=True)
