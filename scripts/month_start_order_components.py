"""Compare direct quantity with invoice frequency times basket size at month start."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_pooled_mix import features, load_series
from month_start_product_mix import SELECTION_END


def prepare(arrays, day, horizon):
    money, units, invoices, _ = arrays
    inputs, value_scale = features(arrays, day, horizon)
    recent = slice(day - 84, day + 1, 84)
    value = np.diff(money[:, recent], axis=1).ravel()
    sold = np.diff(units[:, recent], axis=1).ravel()
    counts = np.diff(invoices[:, recent], axis=1).ravel()
    typical_count = np.maximum(1, counts / 3)
    typical_size = np.maximum(1, sold / np.maximum(1, counts))
    typical_units = typical_count * typical_size
    old_price = money[:, day] / np.maximum(1, units[:, day])
    price = np.divide(value, sold, out=old_price, where=sold > 0)
    total_units = units[:, day + horizon] - units[:, day]
    invoice_count = invoices[:, day + horizon] - invoices[:, day]
    mean_size = total_units / np.maximum(1, invoice_count)
    targets = np.column_stack(
        [total_units / typical_units, invoice_count / typical_count, mean_size / typical_size]
    ).clip(0, 6)
    weights = np.column_stack(
        [value_scale, value_scale, value_scale * np.minimum(1, invoice_count)]
    )
    return inputs, targets, weights, (typical_units, typical_count, typical_size), price


def prepare_tail(arrays, day, horizon):
    inputs, targets, weights, scales, price = prepare(arrays, day, horizon)
    units = arrays[1]
    daily = np.diff(units[:, day - 168 : day + 1], axis=1)
    active = (daily > 0).sum(axis=1)
    position = np.maximum(0, 167 - active + np.ceil(0.9 * active).astype(int))
    threshold = np.take_along_axis(np.sort(daily, axis=1), position[:, None], axis=1)
    threshold = np.maximum(5, threshold)
    recent = daily[:, -84:]
    normal_scale = np.maximum(1, np.minimum(recent, threshold).sum(axis=1) / 3)
    excess_scale = np.maximum(1, (recent - threshold).clip(min=0).sum(axis=1) / 3)
    past_excess = (recent - threshold).clip(min=0)
    inputs = np.column_stack([inputs, np.log1p(threshold), (past_excess > 0).sum(axis=1)])
    window = np.diff(units[:, day : day + horizon + 1], axis=1)
    normal = np.minimum(window, threshold).sum(axis=1) / normal_scale
    excess = (window - threshold).clip(min=0).sum(axis=1) / excess_scale
    labels = np.column_stack([targets[:, 0], normal.clip(0, 6), excess.clip(0, 12)])
    sample_weights = np.repeat(weights[:, :1], 3, axis=1)
    return inputs, labels, sample_weights, (scales[0], normal_scale, excess_scale), price


def prepare_hurdle(arrays, day, horizon):
    features, targets, weights, scales, price = prepare(arrays, day, horizon)
    quantity = targets[:, 0]
    positive = quantity > 0
    base_weight = weights[:, 0]
    labels = np.column_stack([quantity, positive, quantity])
    training_weights = np.column_stack([base_weight, base_weight, base_weight * positive])
    return features, labels, training_weights, (scales[0], np.ones(len(positive)), scales[0]), price


def generate(rows, dates, arrays, tail, hurdle=False):
    issues = {dates.get_loc(pd.Timestamp(month + "-01")): month for month in rows.month.unique()}
    origins = sorted(set(range(168 if tail else 112, max(issues), 7)) | set(issues))
    estimator = prepare_tail if tail else prepare_hurdle if hurdle else prepare
    history = []
    groups = []
    for day in origins:
        horizon = dates[day].days_in_month if day in issues else 28
        inputs, labels, weights, scales, price = estimator(arrays, day, horizon)
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            eligible = [sample[1:] for sample in history if sample[0] <= day]
            train_x, train_y, train_w = (
                np.concatenate(values) for values in zip(*eligible, strict=True)
            )
            live = xgb.DMatrix(inputs, nthread=4)
            estimates = []
            for i, scale in enumerate(scales):
                mask = train_w[:, i] > 0
                data = xgb.DMatrix(
                    train_x[mask], label=train_y[mask, i], weight=train_w[mask, i], nthread=4
                )
                model = xgb.train(
                    dict(
                        objective="binary:logistic" if hurdle and i == 1 else "reg:squarederror",
                        max_depth=4,
                        eta=0.06,
                        nthread=4,
                        seed=42,
                        tree_method="hist",
                    ),
                    data,
                    num_boost_round=100,
                )
                estimates.append(np.maximum(0, model.predict(live)) * scale)
            direct, first, second = estimates
            factorized = first + second if tail else first * second
            if hurdle:
                active_days = arrays[-1][:, day] - arrays[-1][:, day - 84]
                group["sparse"] = active_days <= 12
            budget = group.returns_units.sum()
            for name, quantity in (("direct", direct), ("factorized", factorized)):
                forecast = quantity * price
                if forecast.sum() <= 0:
                    raise ValueError("Expected positive total demand")
                group[name] = forecast * (budget / forecast.sum())
            groups.append(group)
            print(f"Forecasted {month}", flush=True)
        history.append((day + horizon, inputs, labels, weights))
    return pd.concat(groups, ignore_index=True)


def blend(rows, method, weight):
    anchor = rows.returns_units
    if method in ("increment", "top481", "sparse"):
        increment = rows.factorized - rows.direct
        if method == "top481":
            rank = anchor.groupby(rows.month).rank(method="first", ascending=False)
            increment = increment.where(rank.le(481), 0)
        elif method == "sparse":
            increment = increment.where(rows["sparse"], 0)
        forecast = (anchor + weight * increment).clip(lower=0)
        total = forecast.groupby(rows.month).transform("sum")
        budget = anchor.groupby(rows.month).transform("sum")
        return forecast * budget / total
    return anchor * (1 - weight) + rows[method] * weight


def evaluate(source, sales, output, tail=False, hurdle=False):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    dates, arrays = load_series(sales, products, enriched=False)
    rows = generate(rows, dates, arrays, tail, hurdle)
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    baseline = (early.returns_units - early.actual_units).abs()
    chosen = None
    best_gain = 0
    winner = rows.returns_units.copy()
    if hurdle:
        methods = ("increment", "top481", "sparse")
    else:
        methods = ("increment", "top481") if tail else ("direct", "factorized", "increment")
    for method in methods:
        for weight in (0.25, 0.5):
            candidate = blend(rows, method, weight)
            gain = baseline - (candidate.loc[selection] - early.actual_units).abs()
            robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
            wape, _ = score(early.actual_units, candidate.loc[selection])
            print(f"selection {method} {weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, winner = (method, weight), gain.sum(), candidate
    print(f"Selected on earlier months: {chosen}")
    test = rows.loc[~selection]
    for name, forecast in (("reference", test.returns_units), ("selected", winner.loc[~selection])):
        wape, bias = score(test.actual_units, forecast)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["orders_units"] = winner
    rows[[*KEYS, "actual_units", "returns_units", "orders_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    component = parser.add_mutually_exclusive_group()
    component.add_argument("--tail", action="store_true")
    component.add_argument("--hurdle", action="store_true")
    evaluate(**vars(parser.parse_args()))
