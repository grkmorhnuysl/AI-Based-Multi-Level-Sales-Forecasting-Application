"""Historical segment-to-entity allocation pilot on fixed Online Retail II cohorts."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from app.baselines import future_months
from app.fixed_horizon_revenue import ACTIVITY_SEASONAL, activity_predictions
from app.model_series import load_snapshot
from app.order_dependence_research import load_components
from app.pooled_features import prepare_pooled_features
from app.renewal_revenue import score_period

SCOPES = ("product", "customer")
ORIGINS = ((12, 12), (18, 6))


def groups_from_history(closed):
    """Define segments by sales value, invoice frequency, and transaction-size stability."""
    count, quantity, value = np.moveaxis(closed, -1, 0)
    annual_value = value.sum(axis=1)
    active = count > 0
    basket = quantity / np.maximum(count, 1)
    mean = basket.sum(axis=1) / np.maximum(active.sum(axis=1), 1)
    variance = (((basket - mean[:, None]) ** 2) * active).sum(axis=1)
    dispersion = np.sqrt(variance / np.maximum(active.sum(axis=1), 1))
    relative_dispersion = dispersion / np.maximum(mean, 1)
    value_class = np.searchsorted(np.quantile(annual_value, [0.5, 0.9]), annual_value)
    event_count = count.sum(axis=1)
    frequent = event_count > np.median(event_count)
    volatile = relative_dispersion > np.median(relative_dispersion)
    return value_class * 4 + frequent * 2 + volatile


def fractions(values, prior=None):
    total = values.sum(axis=0, keepdims=True)
    if prior is None:
        prior = np.full(values.shape, 1 / values.shape[0])
    return np.divide(
        values, total, out=np.broadcast_to(prior, values.shape).copy(), where=total > 0
    )


def group_level(monthly, horizon):
    """Shrink last year's matching month toward the recent median of pooled revenue."""
    seasonal = monthly[np.arange(horizon) - 12]
    return 0.65 * seasonal + 0.35 * np.median(monthly[-6:])


def standardized_profile(monthly, horizon):
    """Learn a shared normalized shape and restore each member's scale."""
    mean = monthly.mean(axis=1, keepdims=True)
    scale = monthly.std(axis=1, ddof=1, keepdims=True)
    normalized = np.divide(
        monthly - mean, scale, out=np.zeros_like(monthly), where=scale > 0
    )
    template = group_level(normalized.mean(axis=0), horizon)
    return np.maximum(0, mean + scale * template)


def estimate_allocations(closed, horizon, direct, group_ids):
    """Predict from closed months only. Realized group values are handled by the scorer."""
    revenue = closed[..., 2] / 10000
    portfolio_total = group_level(revenue.sum(axis=0), horizon)
    month_ages = np.arange(11, -1, -1)
    weights = 2 ** (-month_ages / 4)
    predictions = {
        name: np.empty_like(direct)
        for name in ("static", "dynamic", "portfolio", "shared_profile")
    }
    shares = np.empty_like(direct)
    totals = []
    memberships = group_ids == np.unique(group_ids)[:, None]
    for mask in memberships:
        monthly = revenue[mask]
        pooled = monthly.sum(axis=0)
        level = group_level(pooled, horizon)
        static = fractions(monthly.sum(axis=1, keepdims=True))
        recent = fractions(monthly @ weights[:, None], static)
        seasonal = fractions(monthly[:, np.arange(horizon) - 12], static)
        seasonal_weight = 0.25 * np.exp(-np.arange(horizon) / 12)
        dynamic = recent * (1 - seasonal_weight) + seasonal * seasonal_weight
        shares[:, mask] = dynamic.T
        predictions["static"][:, mask] = static.T * level[:, None]
        predictions["dynamic"][:, mask] = dynamic.T * level[:, None]
        predictions["shared_profile"][:, mask] = standardized_profile(
            monthly, horizon
        ).T
        totals.append(level)

    totals = np.array(totals).T
    normalization = np.divide(
        portfolio_total,
        totals.sum(axis=1),
        out=np.ones(horizon),
        where=totals.sum(axis=1) > 0,
    )
    predictions["portfolio"] = predictions["dynamic"] * normalization[:, None]
    predictions["blend_30"] = 0.7 * direct + 0.3 * predictions["dynamic"]
    if not np.allclose(predictions["dynamic"] @ memberships.T, totals):
        raise ValueError("Each allocated group must sum to its corresponding forecast")
    return predictions, shares, totals, memberships


def score_origin(scope, ids, panel, months, cutoff, horizon):
    closed = panel[:, cutoff - 12 : cutoff].copy()
    historical = panel[:, :cutoff, 2]
    forecasts = [
        activity_predictions(dict(zip(months[:cutoff], values, strict=True)), horizon)[
            ACTIVITY_SEASONAL
        ]
        for values in historical
    ]
    direct = np.array(forecasts).T / 10000
    group_ids = groups_from_history(closed)
    candidates, shares, group_forecast, memberships = estimate_allocations(
        closed, horizon, direct, group_ids
    )
    actual = panel[:, cutoff : cutoff + horizon, 2].T / 10000
    group_actual = actual @ memberships.T
    true_group = np.empty_like(actual)
    true_shares = np.empty_like(actual)
    for i, mask in enumerate(memberships):
        true_group[:, mask] = shares[:, mask] * group_actual[:, i, None]
        realized = fractions(actual[:, mask].T, shares[:, mask].T).T
        true_shares[:, mask] = realized * group_forecast[:, i, None]

    targets = months[cutoff : cutoff + horizon]
    steps = [(months[cutoff - 1], i + 1) for i in range(horizon)]
    fold = f"historical_fixed_{horizon}"
    return {
        "group_sizes": memberships.sum(axis=1).tolist(),
        "group_scores": score_period(
            scope,
            [f"segment_{label}" for label in np.unique(group_ids)],
            targets,
            steps,
            group_actual,
            {"group": group_forecast, "bottom_up": direct @ memberships.T},
            fold,
            detailed=True,
        ),
        "individual_scores": score_period(
            scope,
            ids,
            targets,
            steps,
            actual,
            {"direct": direct, **candidates},
            fold,
            detailed=True,
        ),
        "diagnostic_only_uses_realized_future": score_period(
            scope,
            ids,
            targets,
            steps,
            actual,
            {"group_totals_known": true_group, "shares_known": true_shares},
            fold,
            detailed=True,
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales", "profile", "contract", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    start = perf_counter()
    snapshot = load_snapshot(args.sales, args.profile)
    experiment = json.loads(args.contract.read_text(encoding="utf-8-sig"))
    fit = experiment["development_fit"]
    months = (fit["start"], *future_months(fit["start"], 23))
    if (
        months[11] != fit["end"]
        or not set(months) <= snapshot.complete - snapshot.partial
    ):
        raise ValueError(
            "Expected 24 complete months with the frozen November 2010 training cutoff"
        )

    cohorts = {
        scope: prepare_pooled_features(snapshot, experiment, scope).eligible_entities
        for scope in SCOPES
    }
    panels = load_components(args.sales, cohorts, months)
    results = {}
    for scope, ids in cohorts.items():
        expected = [
            [snapshot.series[scope][key].get(month, 0) for month in months]
            for key in ids
        ]
        if not np.array_equal(panels[scope][..., 2], expected):
            raise ValueError(f"{scope} invoice totals do not match canonical revenue")
        results[scope] = {
            months[cutoff - 1]: score_origin(
                scope, ids, panels[scope], months, cutoff, horizon
            )
            for cutoff, horizon in ORIGINS
        }
    report = {
        "classification": "seen_historical_exploration",
        "source_sha256": json.loads(args.profile.read_text(encoding="utf-8-sig"))[
            "canonical_sha256"
        ],
        "cohorts": {scope: len(ids) for scope, ids in cohorts.items()},
        "elapsed_seconds": round(perf_counter() - start, 3),
        "scopes": results,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
