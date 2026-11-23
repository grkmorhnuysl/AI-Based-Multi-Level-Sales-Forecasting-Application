"""Evaluate product revenue forecasts using historical buyer and order activity."""

import argparse
import calendar
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import xgboost as xgb

from app.baselines import future_months
from app.canonical_csv import money_units
from app.daily_revenue_activity import activity_features, load_daily_activity
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features
from app.weekly_windows import WeeklyWindows


def activity(path, entities, end):
    grouped = defaultdict(lambda: [set(), set(), 0, 0])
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
    return {
        key: (len(buyers), len(orders), largest / max(1, total))
        for key, (buyers, orders, largest, total) in grouped.items()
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


def run(csv_path, profile, config, rolling):
    snapshot = load_snapshot(csv_path, profile)
    cohort = prepare_pooled_features(snapshot, config, "product")
    entities = cohort.eligible_entities
    months = sorted(m for m in snapshot.complete if cohort.fit_start <= m <= config["test"]["end"])
    if months != [months[0], *future_months(months[0], len(months) - 1)]:
        raise ValueError("Expected consecutive complete months")
    signals = activity(
        csv_path, set(entities), config["test"]["end"] if rolling else config["test_fit"]["end"]
    )
    series = np.asarray(
        [[snapshot.series["product"][e].get(m, 0) for m in months] for e in entities]
    )
    signal_matrix = np.asarray([[signals.get((e, m), (0, 0, 0)) for m in months] for e in entities])
    daily = load_daily_activity(csv_path, {"product": set(entities)}, config["test"]["end"])[
        "product"
    ]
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
        if partition == "validation":
            selected = min(scores, key=lambda name: (abs(scores[name][1]) > 5, scores[name][0]))
            print(partition, json.dumps(scores), "selected", selected, flush=True)
        else:
            print(
                partition, selected, scores[selected], "median_12", scores["median_12"], flush=True
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("csv", "profile", "config"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--rolling", action="store_true")
    args = parser.parse_args()
    run(
        args.csv,
        args.profile,
        json.loads(args.config.read_text(encoding="utf-8-sig")),
        args.rolling,
    )
