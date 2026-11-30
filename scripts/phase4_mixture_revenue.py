"""Compare two-part revenue quantiles on the frozen Online Retail II cohorts."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import xgboost as xgb
from app.baselines import future_months
from app.fixed_horizon_revenue import ACTIVITY_SEASONAL, activity_predictions
from app.model_series import load_snapshot
from app.order_dependence_research import load_components
from app.pooled_absolute_revenue import (
    history_features,
    monthly_matrix,
    pooled_forecasts,
    with_lead,
)
from app.pooled_features import prepare_pooled_features
from app.product_window_revenue import load_reference
from app.renewal_revenue import load_daily, month_start, score_period
from app.weekly_factor_revenue import factor_candidates

SCOPES = ("product", "customer")
MIN_PREFIX = 4
LEVELS = np.array([0.10, 0.25, 0.50, 0.75, 0.90, 0.97])
SETTINGS = {
    "tree_method": "hist",
    "max_bin": 128,
    "max_depth": 3,
    "eta": 0.08,
    "min_child_weight": 10,
    "nthread": 3,
    "seed": 42,
}


def predictors(closed):
    """Include transaction composition and buyer or product activity as of the origin."""
    count, qty, value = np.moveaxis(closed[:, -12:], -1, 0)
    revenue = value / 10000
    base, scale = history_features(revenue)
    num = count.sum(axis=1)
    units = qty.sum(axis=1)
    typical_count = num / np.maximum(1, (count > 0).sum(axis=1))
    qty_invoice = units / np.maximum(1, num)
    price = revenue.sum(axis=1) / np.maximum(1, units)
    inputs = [base, np.column_stack(np.log1p((typical_count, qty_invoice, price)))]
    for width in (1, 3, 6):
        sales = revenue[:, -width:].sum(axis=1)
        invoices = count[:, -width:].sum(axis=1)
        quantity = qty[:, -width:].sum(axis=1)
        averages = np.column_stack(
            (
                invoices / (width * np.maximum(1, typical_count)),
                quantity / np.maximum(1, invoices * qty_invoice),
                sales / np.maximum(1, quantity * price),
                revenue[:, -width:].max(axis=1) / np.maximum(1, sales),
            )
        )
        inputs.append(averages)
    return np.column_stack(inputs).astype(np.float32), scale


def fitting_rows(closed):
    x, y, weights = [], [], []
    for origin in range(MIN_PREFIX, closed.shape[1]):
        seen = (closed[:, :origin, 0] > 0).sum(axis=1) >= 2
        if not seen.any():
            continue
        features, scale = predictors(closed[seen, :origin])
        for target in range(origin, closed.shape[1]):
            lead = target - origin + 1
            x.append(with_lead(features, lead))
            y.append(closed[seen, target, 2] / (10000 * scale))
            weights.append(np.sqrt(scale / lead))
    return np.concatenate(x), np.concatenate(y), np.concatenate(weights)


def fit_model(inputs, labels, importance, objective, **other):
    dataset = xgb.QuantileDMatrix(
        inputs,
        label=labels,
        weight=importance,
        max_bin=SETTINGS["max_bin"],
        nthread=3,
    )
    return xgb.train(
        {**SETTINGS, "objective": objective, **other}, dataset, num_boost_round=75
    )


def fit_median(x, y, normalized_weights):
    return fit_model(x, y, normalized_weights, "reg:quantileerror", quantile_alpha=0.5)


def fit_predictors(closed, matched_median):
    x, y, weights = fitting_rows(closed)
    sold = y > 0
    weights /= weights.mean()
    occurrence = fit_model(x, sold, weights, "binary:logistic")
    amounts = fit_model(
        x[sold], y[sold], weights[sold], "reg:quantileerror", quantile_alpha=LEVELS
    )
    median = fit_median(x, y, weights) if matched_median else None
    return occurrence, amounts, median


def overall_quantile(probability, conditional, level):
    """Invert the distribution after inserting the point mass at zero."""
    conditional_level = np.clip(1 - (1 - level) / np.maximum(probability, 1e-10), 0, 1)
    levels = np.r_[0, LEVELS]
    upper = np.clip(np.searchsorted(levels, conditional_level), 1, len(LEVELS))
    extended = np.column_stack((np.zeros(len(probability)), conditional))
    indices = np.arange(len(probability))
    lower_values = extended[indices, upper - 1]
    upper_values = extended[indices, upper]
    weight = np.clip(
        (conditional_level - levels[upper - 1]) / (levels[upper] - levels[upper - 1]),
        0,
        1,
    )
    return lower_values + weight * (upper_values - lower_values)


def future_rows(closed, positions, horizon):
    features, scale = predictors(closed[positions])
    maximum_lead = closed.shape[1] - MIN_PREFIX
    future = np.vstack(
        [with_lead(features, min(h, maximum_lead)) for h in range(1, horizon + 1)]
    )
    return future, scale, maximum_lead


def predictions(closed, positions, horizon, *, matched_median):
    occurrence, amounts, direct = fit_predictors(closed, matched_median)
    future, scale, maximum_lead = future_rows(closed, positions, horizon)
    probability = occurrence.inplace_predict(future)
    conditional = np.maximum.accumulate(
        np.maximum(0, amounts.inplace_predict(future)), axis=1
    )
    middle = overall_quantile(probability, conditional, 0.50)
    upper = overall_quantile(probability, conditional, 0.75)
    money = np.tile(scale, horizon)
    matrices = {
        "mixture_median": middle,
        "mixture_upper_blend": 0.65 * middle + 0.35 * upper,
    }
    if direct is not None:
        matrices["single_stage_median"] = np.maximum(0, direct.inplace_predict(future))
    return (
        {
            key: (values * money).reshape(horizon, -1)
            for key, values in matrices.items()
        },
        probability.reshape(horizon, -1),
        maximum_lead,
    )


def predicted_report(scope, ids, positions, panel, months, rolling_reference):
    fixed, rolling_rows = {}, []
    for cutoff in range(12, 24):
        horizon = {12: 12, 18: 6}.get(cutoff, 1)
        origin = months[cutoff - 1]
        forecasts, probability, lead = predictions(
            panel[:, :cutoff], positions, horizon, matched_median=horizon > 1
        )
        actual = panel[positions, cutoff : cutoff + horizon, 2].T / 10000
        if rolling_reference is None:
            forecasts["activity_reference"] = (
                np.array(
                    [
                        activity_predictions(
                            dict(zip(months[:cutoff], history, strict=True)), horizon
                        )[ACTIVITY_SEASONAL]
                        for history in panel[positions, :cutoff, 2]
                    ]
                ).T
                / 10000
            )
        if horizon > 1:
            fixed[origin] = {
                "max_training_lead": lead,
                "occurrence_brier": float(np.mean((probability - (actual > 0)) ** 2)),
                "occurrence_predicted": float(probability.mean()),
                "occurrence_observed": float((actual > 0).mean()),
                "scores": score_period(
                    scope,
                    ids,
                    months[cutoff : cutoff + horizon],
                    [(origin, h) for h in range(1, horizon + 1)],
                    actual,
                    forecasts,
                    f"historical_fixed_{horizon}",
                    detailed=True,
                ),
            }
        rolling_rows.append({method: values[0] for method, values in forecasts.items()})
        print(f"{scope} {origin} scored", flush=True)
    rolling = {
        method: np.vstack([row[method] for row in rolling_rows])
        for method in ("mixture_median", "mixture_upper_blend")
    }
    actual = panel[positions, 12:24, 2].T / 10000
    if rolling_reference is not None:
        reference_actual, reference_prediction = rolling_reference
        if not np.array_equal(panel[positions, 12:24, 2].T, reference_actual):
            raise ValueError(
                "Archived rolling reference target differs from frozen cohort"
            )
        rolling["reference"] = reference_prediction / 10000
    else:
        rolling["reference"] = np.vstack(
            [row["activity_reference"] for row in rolling_rows]
        )
    rolling["quarter_mixture_with_reference"] = (
        0.75 * rolling["reference"] + 0.25 * rolling["mixture_upper_blend"]
    )
    outputs = {}
    for period, span in (
        ("selection", slice(0, 6)),
        ("historical_control", slice(6, 12)),
    ):
        outputs[period] = score_period(
            scope,
            ids,
            months[12:24][span],
            [(origin, 1) for origin in months[11:23][span]],
            actual[span],
            {method: values[span] for method, values in rolling.items()},
            period,
        )
    return {"fixed": fixed, "rolling": outputs}


def fixed_reference_blend(sales, snapshot, scope, ids, positions, panel, months):
    """Blend the matched single-stage model with each scope's previous annual method."""
    start = month_start(months[0])
    daily = (
        load_daily(
            sales, {"product": (), "customer": ids}, start, month_start(months[18])
        )[scope]
        if scope == "customer"
        else None
    )
    output = {}
    for cutoff, horizon in ((12, 12), (18, 6)):
        targets = months[cutoff : cutoff + horizon]
        origin = months[cutoff - 1]
        cohort = panel[positions, :cutoff, 2]
        if scope == "product":
            _, fit_panel = monthly_matrix(
                snapshot, scope, {"start": months[0], "end": origin}
            )
            candidates, _ = pooled_forecasts(fit_panel, cohort / 10000, horizon)
            reference = candidates["pooled_conditional_median"].T
        else:
            activity = (
                np.array(
                    [
                        activity_predictions(
                            dict(zip(months[:cutoff], values, strict=True)), horizon
                        )[ACTIVITY_SEASONAL]
                        for values in cohort
                    ]
                ).T
                / 10000
            )
            reference = factor_candidates(daily, start, targets, activity)[
                "factor_12_level_blend"
            ]
        closed = panel[:, :cutoff]
        x, y, weights = fitting_rows(closed)
        model = fit_median(x, y, weights / weights.mean())
        future, scale, _ = future_rows(closed, positions, horizon)
        challenger = (
            np.maximum(0, model.inplace_predict(future)).reshape(horizon, -1) * scale
        )
        output[origin] = score_period(
            scope,
            ids,
            targets,
            [(origin, step) for step in range(1, horizon + 1)],
            panel[positions, cutoff : cutoff + horizon, 2].T / 10000,
            {
                "previous_annual_method": reference,
                "single_stage_median": challenger,
                "quarter_median_with_previous_annual_method": 0.75 * reference
                + 0.25 * challenger,
            },
            f"historical_fixed_{horizon}",
            detailed=True,
        )
        print(f"{scope} {origin} annual blend scored", flush=True)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales", "profile", "experiment", "selection", "control", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--annual-blend", action="store_true")
    args = parser.parse_args()
    start = perf_counter()
    snapshot = load_snapshot(args.sales, args.profile)
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    fit = experiment["development_fit"]
    months = (fit["start"], *future_months(fit["start"], 23))
    if (
        months[11] != fit["end"]
        or not set(months) <= snapshot.complete - snapshot.partial
    ):
        raise ValueError(
            "Expected the 24 complete historical months from experiment v1"
        )
    all_ids = {scope: tuple(sorted(snapshot.series[scope])) for scope in SCOPES}
    panels = load_components(args.sales, all_ids, months)
    print("Canonical invoice panels read", flush=True)
    selection, selection_ids, selection_actual, selection_fc = load_reference(
        args.selection
    )
    control, control_ids, control_actual, control_fc = load_reference(args.control)
    if (*selection, *control) != months[12:24] or selection_ids != control_ids:
        raise ValueError(
            "Archived rolling dates and product IDs must match the experiment"
        )
    reference = (
        np.vstack((selection_actual, control_actual)),
        np.vstack((selection_fc, control_fc)),
    )
    scopes = {}
    for scope in SCOPES:
        ids = prepare_pooled_features(snapshot, experiment, scope).eligible_entities
        expected = [
            [snapshot.series[scope][key].get(month, 0) for month in months]
            for key in ids
        ]
        locations = {key: i for i, key in enumerate(all_ids[scope])}
        positions = np.array([locations[key] for key in ids])
        if not np.array_equal(panels[scope][positions, :, 2], expected):
            raise ValueError("Invoice panel does not match canonical revenue")
        if scope == "product" and tuple(selection_ids) != ids:
            raise ValueError(
                "Archived rolling product order differs from the frozen cohort"
            )
        if args.annual_blend:
            scopes[scope] = fixed_reference_blend(
                args.sales, snapshot, scope, ids, positions, panels[scope], months
            )
        else:
            scopes[scope] = predicted_report(
                scope,
                ids,
                positions,
                panels[scope],
                months,
                reference if scope == "product" else None,
            )
    report = {
        "classification": "seen_historical_exploration",
        "mode": "annual_reference_blend"
        if args.annual_blend
        else "distribution_comparison",
        "elapsed_seconds": round(perf_counter() - start, 3),
        "scopes": scopes,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
