"""Evaluate product revenue forecasts using historical buyer and order activity."""

import argparse
import calendar
import csv
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import xgboost as xgb

from app.baselines import future_months
from app.canonical_csv import money_units
from app.catalog_revenue import catalog_adjustment, catalog_neighbors
from app.daily_revenue_activity import activity_features, load_daily_activity
from app.invoice_components import (
    basket_forecast,
    buyer_baskets,
    invoice_components,
    repeat_buyer_signals,
    split_forecast,
)
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features
from app.weekly_windows import WeeklyWindows


def activity(path, entities, end):
    grouped = defaultdict(lambda: [set(), set(), 0, 0, 0])
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            entity = row["product_id"]
            month = row["sale_date"][:7]
            if entity not in entities or month > end:
                continue
            record = grouped[entity, month]
            buyers, orders = record[:2]
            if row["customer_id"]:
                buyers.add(row["customer_id"])
            orders.add(row["invoice_no"])
            value = money_units(row["revenue"])
            record[2] = max(record[2], value)
            record[3] += value
            record[4] += int(row["quantity"])
    return {
        key: (len(buyers), len(orders), largest / max(1, total), quantity)
        for key, (buyers, orders, largest, total, quantity) in grouped.items()
    }


def features(history, signals, origin, horizon, target_month):
    recent = history[max(0, origin - 5) : origin + 1]
    scale = max(1, np.mean(recent))
    row = [math.log1p(scale / 10000), horizon, len(recent)]
    for window in (1, 3, 6):
        tail = recent[-window:]
        row.extend((np.mean(tail) / scale, np.median(tail) / scale, np.mean(tail > 0)))
        row.extend(signals[max(0, origin - window + 1) : origin + 1].mean(axis=0))
    lag = origin + horizon - 12
    row.append(history[lag] / scale if lag >= 0 else np.nan)
    number = int(target_month[-2:])
    row.extend(
        (
            math.sin(number * math.tau / 12),
            math.cos(number * math.tau / 12),
            calendar.monthrange(int(target_month[:4]), number)[1],
        )
    )
    return row, scale


def forecasts(series, signals, months, cutoff, steps):
    x, y, weights, inputs, scales = [], [], [], [], []
    for history, signal in zip(series, signals, strict=True):
        for origin in range(2, cutoff + 1):
            for horizon in range(1, steps + 1):
                target = origin + horizon
                if origin < cutoff and target > cutoff:
                    break
                row, scale = features(history, signal, origin, horizon, months[target])
                if origin == cutoff:
                    inputs.append(row)
                    scales.append(scale)
                else:
                    x.append(row)
                    y.append(history[target] / scale)
                    weights.append(scale / 10000)
    fit = xgb.DMatrix(np.asarray(x), label=y, weight=weights, nthread=1)
    future = xgb.DMatrix(np.asarray(inputs), nthread=1)
    result = {}
    for q in (0.5, 0.6):
        model = xgb.train(
            dict(
                objective="reg:quantileerror",
                quantile_alpha=q,
                tree_method="hist",
                nthread=1,
                seed=42,
                max_depth=4,
                eta=0.08,
            ),
            fit,
            num_boost_round=100,
        )
        result[str(q)] = np.maximum(0, np.rint(model.predict(future) * scales)).reshape(-1, steps)
    # Compress extreme order values while preserving zero-revenue observations.
    transformed = xgb.DMatrix(np.asarray(x), label=np.log1p(y), weight=weights, nthread=1)
    log_model = xgb.train(
        dict(
            objective="reg:squarederror",
            tree_method="hist",
            nthread=1,
            seed=42,
            max_depth=3,
            eta=0.05,
        ),
        transformed,
        num_boost_round=100,
    )
    result["log_level"] = np.maximum(
        0, np.rint(np.expm1(log_model.predict(future)) * scales)
    ).reshape(-1, steps)
    return result


def seasonal_shares(history, baseline, prior_months):
    """Shrink year-ago product shares toward recent shares before reconciliation."""
    annual = history[:, -12:]
    # Compare shares within each month so cohort-wide growth is handled only once.
    shares = annual / np.maximum(1, annual.sum(axis=0))
    reference = shares[:, -3:].mean(axis=1)
    typical = shares.mean(axis=1)
    target = shares[:, :2].mean(axis=1)
    # A prior worth several months dampens isolated large historical orders.
    ratio = (2 * target + prior_months * typical) / np.maximum(
        1e-12, 2 * reference + prior_months * typical
    )
    weighted = baseline * np.clip(ratio[:, None], 0.25, 4)
    return np.rint(weighted * baseline.sum() / max(1, weighted.sum()))


def family_seasonality(history, baseline, groups):
    """Estimate each product family's seasonal change relative to the whole cohort."""
    totals = np.zeros((groups.max() + 1, 12))
    np.add.at(totals, groups, history[:, -12:])
    shares = totals / np.maximum(1, totals.sum(axis=0))
    typical = shares.mean(axis=1)
    expected = shares[:, :2].mean(axis=1)
    recent = shares[:, -3:].mean(axis=1)
    factor = (expected + typical) / np.maximum(1e-12, recent + typical)
    weighted = baseline * np.clip(factor[groups, None], 0.5, 2)
    return np.rint(weighted * baseline.sum() / max(1, weighted.sum()))


def quantity_revenue(history, quantities):
    """Fit pooled unit demand and convert it at recent volume-weighted product prices."""
    inputs, labels, weights = [], [], []
    for end in range(6, history.shape[1] + 1):
        units = quantities[:, end - 6 : end]
        money = history[:, end - 6 : end]
        scale = np.maximum(1, units.mean(axis=1))
        long_price = money.sum(axis=1) / np.maximum(1, units.sum(axis=1))
        short_price = money[:, -2:].sum(axis=1) / np.maximum(1, units[:, -2:].sum(axis=1))
        price = np.where(short_price > 0, (short_price + long_price) / 2, long_price)
        row = np.column_stack(
            (
                units / scale[:, None],
                np.log1p(scale),
                np.log1p(price),
                short_price / np.maximum(1, long_price),
                (units > 0).sum(axis=1),
                money[:, -1] / np.maximum(1, money.mean(axis=1)),
            )
        )
        if end < history.shape[1]:
            inputs.append(row)
            labels.append(np.log1p(quantities[:, end] / scale))
            weights.append(np.maximum(1, money.mean(axis=1) / 10000))
    training = xgb.DMatrix(
        np.concatenate(inputs),
        label=np.concatenate(labels),
        weight=np.concatenate(weights),
        nthread=1,
    )
    model = xgb.train(
        dict(
            objective="reg:squarederror",
            tree_method="hist",
            seed=42,
            nthread=1,
            eta=0.06,
            max_depth=3,
        ),
        training,
        num_boost_round=100,
    )
    output = np.expm1(model.predict(xgb.DMatrix(row, nthread=1))) * scale * price
    return np.rint(np.maximum(0, output))[:, None]


def product_bias_adjustment(current, past_predictions, past_actuals, *, strength=0.5):
    """Shrink recent product-level forecast bias toward a neutral adjustment."""
    if not past_predictions:
        return current.copy()
    forecasts = np.column_stack(past_predictions)
    # Express old predictions and targets in shares to isolate product-level bias.
    projected = forecasts / np.maximum(1, forecasts.sum(axis=0))
    realized = past_actuals / np.maximum(1, past_actuals.sum(axis=0))
    expected = projected.sum(axis=1)
    actual = realized.sum(axis=1)
    prior = 3 * current.ravel() / max(1, current.sum()) + 1 / (10 * len(current))
    correction = np.clip((actual + prior) / (expected + prior), 0.5, 2)
    revised = current * correction[:, None] ** strength
    return np.rint(revised * current.sum() / max(1, revised.sum()))


def persistent_bias_adjustment(current, past_predictions, past_actuals, *, decay):
    """Learn a persistent share error while damping isolated order spikes."""
    if not past_predictions:
        return current.copy()
    past = np.column_stack(past_predictions)
    projected = past / np.maximum(1, past.sum(axis=0))
    actual = past_actuals / np.maximum(1, past_actuals.sum(axis=0))
    prior = current / max(1, current.sum()) + 0.1 / len(current)
    log_errors = np.clip(np.log((actual + prior) / (projected + prior)), -1.5, 1.5)
    weights = decay ** np.arange(past.shape[1] - 1, -1, -1)
    direction = np.average(np.sign(log_errors), axis=1, weights=weights)
    level = np.average(log_errors, axis=1, weights=weights)
    confidence = weights.sum() / (1 + weights.sum())
    shift = confidence * (0.5 + abs(direction)) * level
    revised = current * np.exp(shift[:, None])
    return np.rint(revised * current.sum() / max(1, revised.sum()))


def additive_bias_adjustment(current, past_predictions, past_actuals):
    """Correct a missed revenue share even when the original forecast was near zero."""
    if not past_predictions:
        return current.copy()
    past = np.column_stack(past_predictions)
    actual = past_actuals / np.maximum(1, past_actuals.sum(axis=0))
    predicted = past / np.maximum(1, past.sum(axis=0))
    errors = actual - predicted
    # A median limits the effect of one unusually large order; sparse histories get less weight.
    correction = np.median(errors, axis=1, keepdims=True)
    reliability = len(past_predictions) / (3 + len(past_predictions))
    revised = np.maximum(0, current + reliability * current.sum() * correction)
    return np.rint(revised * current.sum() / max(1, revised.sum()))


def volume_bias_adjustment(current, past_forecasts, past_actuals):
    """Estimate absolute-error-minimizing multipliers for predicted-volume bands."""
    if not past_forecasts:
        return current.copy()

    def bands(values):
        boundaries = np.quantile(values, [0.5, 0.8, 0.95])
        return np.searchsorted(boundaries, values, side="right")

    past = np.column_stack(past_forecasts)
    old_bands = np.column_stack([bands(column) for column in past.T])
    new_bands = bands(current.ravel())
    updated = current.astype(float, copy=True)
    for group in range(4):
        mask = (old_bands == group) & (past > 0)
        costs = past[mask]
        if not costs.size:
            continue
        ratios = past_actuals[mask] / costs
        order = np.argsort(ratios)
        midpoint = np.searchsorted(costs[order].cumsum(), costs.sum() / 2)
        multiplier = np.clip(ratios[order[midpoint]], 0.25, 2)
        updated[new_bands == group] *= np.sqrt(multiplier)
    return np.rint(updated * current.sum() / max(1, updated.sum()))


def run(
    csv_path,
    profile,
    config,
    rolling,
    selection_errors=None,
    control_errors=None,
    *,
    uncalibrated_errors=False,
):
    if (selection_errors or control_errors) and not rolling:
        raise ValueError("Selection error export requires rolling forecasts")
    snapshot = load_snapshot(csv_path, profile)
    cohort = prepare_pooled_features(snapshot, config, "product")
    entities = cohort.eligible_entities
    # Letter suffixes distinguish variants sold under the same numeric stock code.
    _, families = np.unique(
        [re.sub(r"(?<=\d)[A-Za-z]+$", "", e) for e in entities], return_inverse=True
    )
    months = sorted(m for m in snapshot.complete if cohort.fit_start <= m <= config["test"]["end"])
    if months != [months[0], *future_months(months[0], len(months) - 1)]:
        raise ValueError("Expected consecutive complete months")
    signals = activity(
        csv_path, set(entities), config["test"]["end"] if rolling else config["test_fit"]["end"]
    )
    series = np.asarray(
        [[snapshot.series["product"][e].get(m, 0) for m in months] for e in entities]
    )
    signal_matrix = np.asarray(
        [[signals.get((e, m), (0, 0, 0, 0)) for m in months] for e in entities]
    )
    quantities = signal_matrix[:, :, 3]
    signal_matrix = signal_matrix[:, :, :3]
    daily = load_daily_activity(csv_path, {"product": set(entities)}, config["test"]["end"])[
        "product"
    ]
    neighbors = catalog_neighbors(csv_path, entities, cohort.cutoff) if rolling else None
    components = invoice_components(csv_path, entities, months[:-1]) if rolling else None
    baskets = buyer_baskets(csv_path, entities, months[:-1]) if rolling else None
    cutoff_volume = series[:, : months.index(cohort.cutoff) + 1].sum(axis=1)
    high_volume = cutoff_volume >= np.quantile(cutoff_volume, 0.8)
    weekly = WeeklyWindows(daily, entities, months[0], months[-1]) if rolling else None
    # Features for historical training rows end at the same month boundary as for forecasts.
    lagged_daily = np.asarray(
        [
            [
                activity_features(
                    daily[e], future_months(m, 1)[0], max(1, series[i, : j + 1][-6:].mean())
                )
                for j, m in enumerate(months[:-1])
            ]
            for i, e in enumerate(entities)
        ]
    )
    signal_matrix = np.concatenate([signal_matrix[:, :-1], lagged_daily], axis=2)
    buyer_signals = (
        np.concatenate([repeat_buyer_signals(baskets), lagged_daily], axis=2) if rolling else None
    )
    recent_predictions = []
    recent_adjusted = []
    selected = None
    scaling = {}
    for partition, origin in (("validation", cohort.cutoff), ("test", config["test_fit"]["end"])):
        cutoff = months.index(origin)
        actuals = series[:, cutoff + 1 : cutoff + 7]
        blocks = defaultdict(list)
        steps = 1 if rolling else 6
        for origin_index in range(cutoff, cutoff + 6, steps):
            history = series[:, : origin_index + 1]
            predictions = forecasts(
                history, signal_matrix[:, : origin_index + 1], months, origin_index, steps
            )
            median = np.median(history[:, -12:], axis=1, keepdims=True)
            predictions["median_12"] = np.broadcast_to(np.rint(median), (len(entities), steps))
            # Estimate seasonality from the same cohort one year earlier.
            recent = history[:, -3:]
            level = (recent.mean(axis=1) + np.median(recent, axis=1)) / 2
            annual = history[:, -12:].sum(axis=0)
            active_share = np.count_nonzero(recent, axis=1) / 3
            for strength in (0.0, 0.5, 1.0):
                season = (annual[:steps] / max(1, annual[-3:].mean())) ** strength
                predictions[f"recent_season_{strength}"] = np.rint(
                    (level * (0.8 + 0.2 * active_share))[:, None] * season
                )
            daily_rows = np.asarray(
                [activity_features(daily[e], months[origin_index + 1], 1) for e in entities]
            )
            # Blend four- and eight-week rates; discount products whose activity has stopped.
            rate = (daily_rows[:, 6] / 28 + daily_rows[:, 8] / 56) / 2
            usual_gap = 56 / np.maximum(1, daily_rows[:, 7])
            survival = np.exp(-np.maximum(0, daily_rows[:, 0] - usual_gap) / (14 + usual_gap))
            days = [
                calendar.monthrange(*map(int, m.split("-")))[1]
                for m in months[origin_index + 1 : origin_index + 1 + steps]
            ]
            if weekly is not None:
                predictions["weekly_windows"] = weekly.predict(months[origin_index + 1], days[0])
            predictions["daily_rate"] = np.rint((rate * survival)[:, None] * days)
            predictions["daily_blend"] = np.rint(
                (predictions["daily_rate"] + predictions["0.5"]) / 2
            )
            # Forecast the cohort total independently, then partially reconcile product forecasts.
            # Both the year-ago month and recent daily rate are available at this origin.
            seasonal_ratio = annual[:steps] / max(1, annual[-3:].mean())
            estimated_total = daily_rows[:, 8].sum() / 56 * np.array(days) * seasonal_ratio
            bottom_up = predictions["log_level"]
            adjustment = estimated_total / np.maximum(1, bottom_up.sum(axis=0))
            for strength in (0.5, 1.0):
                predictions[f"reconciled_log_{strength}"] = np.rint(
                    bottom_up * adjustment**strength
                )
            if rolling:
                predictions["family_seasonality"] = family_seasonality(
                    history, predictions["reconciled_log_0.5"], families
                )
                predictions["catalog_seasonality"] = catalog_adjustment(
                    history, predictions["reconciled_log_0.5"], neighbors
                )
                calendar_factor = weekly.weekday_mix(months[origin_index + 1], days[0])
                predictions["weekday_mix"] = np.rint(
                    predictions["reconciled_log_0.5"] * calendar_factor
                )
                robust = weekly.recent_weekly_level(months[origin_index + 1], days[0])
                # Blend the within-month sales pattern with the pooled model at a common total.
                cohort_total = predictions["reconciled_log_0.5"].sum()
                # Fit only to completed invoice months; the cohort was frozen at development cutoff.
                stop = origin_index + 1
                base = predictions["reconciled_log_0.5"]
                order_estimates = (
                    ("invoice_top_blend", split_forecast(components[:, :stop]), 0.5),
                    (
                        "repeat_top_blend",
                        split_forecast(components[:, :stop], buyer_signals[:, :stop]),
                        0.5,
                    ),
                    ("basket_top_blend", basket_forecast(baskets[:stop]), 0.25),
                )
                for name, estimate, share in order_estimates:
                    blend = base.copy()
                    total = estimate[high_volume].sum()
                    if total > 0:
                        normalized_high = estimate[high_volume] * base[high_volume].sum() / total
                        blend[high_volume] = np.rint(
                            (1 - share) * base[high_volume] + share * normalized_high
                        )
                    predictions[name] = blend
                normalized = robust * cohort_total / max(1, robust.sum())
                unit_estimate = quantity_revenue(history, quantities[:, : origin_index + 1])
                unit_estimate = unit_estimate * cohort_total / max(1, unit_estimate.sum())
                predictions["quantity_blend"] = np.rint(
                    (predictions["reconciled_log_0.5"] + unit_estimate) / 2
                )
                relative = weekly.predict(months[origin_index + 1], days[0], relative=True)
                relative = relative * cohort_total / max(1, relative.sum())
                predictions["weekly_share_blend"] = np.rint(
                    (predictions["reconciled_log_0.5"] + relative) / 2
                )
                for share in (0.25, 0.5):
                    predictions[f"weekly_level_blend_{share}"] = np.rint(
                        (1 - share) * predictions["reconciled_log_0.5"] + share * normalized
                    )
                for prior_months in (1, 4):
                    predictions[f"seasonal_shares_{prior_months}"] = seasonal_shares(
                        history, predictions["reconciled_log_0.5"], prior_months
                    )
                predictions["seasonal_shares_weekday"] = np.rint(
                    predictions["seasonal_shares_4"] * calendar_factor
                )
                anchor = predictions["seasonal_shares_weekday"]
                gap, momentum = weekly.activity_change(months[origin_index + 1])
                for name, factor in (
                    ("trading_gap", gap),
                    ("trading_frequency", momentum),
                    ("gap_frequency", gap * momentum),
                ):
                    adjusted = anchor * np.sqrt(factor)
                    predictions[name] = np.rint(adjusted * anchor.sum() / max(1, adjusted.sum()))
                level = weekly.active_day_value_change(months[origin_index + 1])
                for name, prior in (
                    ("active_day_value", anchor),
                    ("activity_and_value", predictions["gap_frequency"]),
                ):
                    adjusted = prior * level
                    predictions[name] = np.rint(adjusted * anchor.sum() / max(1, adjusted.sum()))
                predictions["activity_rebound"] = weekly.rebound_forecast(
                    months[origin_index + 1], days[0], predictions["gap_frequency"]
                )
                past_actuals = history[:, history.shape[1] - len(recent_predictions) :]
                predictions["gap_bias_adjusted"] = product_bias_adjustment(
                    predictions["trading_gap"], recent_predictions[-3:], past_actuals[:, -3:]
                )
                for name, decay in (("persistent_bias", 1.0), ("recent_persistent_bias", 0.75)):
                    predictions[name] = persistent_bias_adjustment(
                        predictions["trading_gap"], recent_predictions, past_actuals, decay=decay
                    )
                # Estimate a cohort-wide drift from earlier months only. The ratio of
                # recent to longer-run errors is independent of the final calibration scale.
                cohort_factor = 1.0
                if len(recent_predictions) >= 3:
                    sums = np.column_stack(recent_predictions).sum(axis=0)
                    ratios = past_actuals.sum(axis=0) / np.maximum(1, sums)
                    ratios = np.clip(ratios, 0.4, 2.5)
                    cohort_factor = np.sqrt(np.mean(ratios[-2:]) / np.median(ratios))
                predictions["persistent_cohort_drift"] = np.rint(
                    predictions["recent_persistent_bias"] * cohort_factor
                )
                for window in (3, 6):
                    predictions[f"full_bias_{window}"] = product_bias_adjustment(
                        predictions["trading_gap"],
                        recent_predictions[-window:],
                        past_actuals[:, -window:],
                        strength=1.0,
                    )
                additive = additive_bias_adjustment(
                    predictions["trading_gap"], recent_predictions[-3:], past_actuals[:, -3:]
                )
                predictions["additive_bias"] = additive
                predictions["combined_bias"] = np.rint(
                    (additive + predictions["gap_bias_adjusted"]) / 2
                )
                predictions["volume_bias"] = volume_bias_adjustment(
                    predictions["gap_bias_adjusted"], recent_adjusted, past_actuals[:, -3:]
                )
                recent_adjusted = [*recent_adjusted, predictions["gap_bias_adjusted"]][-3:]
                recent_predictions = [*recent_predictions, predictions["trading_gap"]][-6:]
            for name, values in predictions.items():
                blocks[name].append(values)
        candidates = {name: np.concatenate(values, axis=1) for name, values in blocks.items()}
        for name, values in list(candidates.items()):
            if partition == "validation":
                scaling[name] = actuals.sum() / max(1, values.sum())
            candidates[name + "_calibrated"] = np.rint(values * scaling[name])
        scores = {}
        for name, predictions in candidates.items():
            error = predictions - actuals
            scores[name] = (
                100 * abs(error).sum() / actuals.sum(),
                100 * error.sum() / actuals.sum(),
            )
        output = selection_errors if partition == "validation" else control_errors
        if output is not None:
            reference = candidates[
                "gap_bias_adjusted" if uncalibrated_errors else "gap_bias_adjusted_calibrated"
            ]
            rows = []
            for j, month in enumerate(months[cutoff + 1 : cutoff + 7]):
                for i, entity in enumerate(entities):
                    prior = np.flatnonzero(series[i, : cutoff + j + 1])
                    if not len(prior) or cutoff + j - prior[0] < 3:
                        segment = "short_history"
                    elif cutoff + j - prior[-1] >= 2:
                        segment = "long_gap"
                    else:
                        segment = "recent_sale"
                    actual = int(actuals[i, j])
                    predicted = int(reference[i, j])
                    error = predicted - actual
                    rows.append(
                        (
                            entity,
                            month,
                            segment,
                            int(high_volume[i]),
                            actual,
                            predicted,
                            error,
                            abs(error),
                        )
                    )
            with output.open("x", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(
                    (
                        "product",
                        "month",
                        "segment",
                        "high_volume",
                        "actual_units",
                        "forecast_units",
                        "error_units",
                        "absolute_error_units",
                    )
                )
                writer.writerows(sorted(rows, key=lambda row: -row[-1]))
            if partition == "test" or control_errors is None:
                return
        if partition == "validation":
            selected = min(scores, key=lambda name: (abs(scores[name][1]) > 5, scores[name][0]))
            print(partition, json.dumps(scores), "selected", selected, flush=True)
        else:
            incumbent = "reconciled_log_0.5_calibrated"
            if rolling:
                for name in (
                    "invoice_top_blend",
                    "repeat_top_blend",
                    "basket_top_blend",
                    "catalog_seasonality",
                    "weekday_mix",
                    "seasonal_shares_weekday",
                    "trading_gap",
                    "trading_frequency",
                    "gap_frequency",
                    "active_day_value",
                    "activity_and_value",
                    "activity_rebound",
                    "gap_bias_adjusted",
                    "persistent_bias",
                    "recent_persistent_bias",
                    "persistent_cohort_drift",
                    "additive_bias",
                    "combined_bias",
                    "full_bias_3",
                    "full_bias_6",
                    "volume_bias",
                ):
                    calibrated = name + "_calibrated"
                    error = candidates[calibrated][high_volume] - actuals[high_volume]
                    print(
                        calibrated,
                        scores[calibrated],
                        "top volume WAPE",
                        100 * abs(error).sum() / actuals[high_volume].sum(),
                    )
            for group, mask in (("top_volume", high_volume), ("other", ~high_volume)):
                errors = abs(candidates[incumbent][mask] - actuals[mask]).sum()
                print(
                    group,
                    "incumbent WAPE",
                    100 * errors / actuals[mask].sum(),
                    "share of absolute error",
                    errors / abs(candidates[incumbent] - actuals).sum(),
                )
            if rolling:
                for idx, month in enumerate(months[cutoff + 1 : cutoff + 7]):
                    previous = candidates["gap_bias_adjusted_calibrated"][:, idx]
                    current = candidates[selected][:, idx]
                    actual = actuals[:, idx]
                    difference = np.abs(current - actual).sum() - np.abs(previous - actual).sum()
                    print(month, "selected WAPE change (points)", 100 * difference / actual.sum())
            print("incumbent", scores[incumbent])
            print(
                partition, selected, scores[selected], "median_12", scores["median_12"], flush=True
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("csv", "profile", "config"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--rolling", action="store_true")
    parser.add_argument("--selection-errors", type=Path)
    parser.add_argument("--control-errors", type=Path)
    parser.add_argument(
        "--uncalibrated-errors",
        action="store_true",
        help="Export rolling forecasts without the factor fitted to the full selection period",
    )
    args = parser.parse_args()
    run(
        args.csv,
        args.profile,
        json.loads(args.config.read_text(encoding="utf-8-sig")),
        args.rolling,
        args.selection_errors,
        args.control_errors,
        uncalibrated_errors=args.uncalibrated_errors,
    )
