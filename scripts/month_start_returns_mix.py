"""Test whether pre-issue returns add information to monthly sales forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_pooled_mix import features, load_series
from month_start_product_mix import SELECTION_END


def load_returns(path, dates, products):
    rows = pd.read_csv(path, dtype={"product_id": str}).set_index(["product_id", "sale_date"])
    return [
        np.pad(
            rows[name]
            .unstack(fill_value=0)
            .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
            .to_numpy()
            .cumsum(axis=1),
            ((0, 0), (1, 0)),
        )
        for name in ("return_lines", "return_units", "return_value")
    ]


def return_fields(arrays, day, scale):
    fields = []
    for window in (14, 28, 56, 84):
        lines, units, value = [array[:, day] - array[:, day - window] for array in arrays]
        fields.extend((np.log1p(lines), np.log1p(units), value / scale))
    return np.column_stack(fields).astype(np.float32)


def predict(
    rows,
    dates,
    sales,
    event_arrays,
    event_features=return_fields,
    activity=None,
    *,
    baseline_features=None,
    first_origin=112,
):
    issues = {dates.get_loc(pd.Timestamp(month + "-01")): month for month in rows.month.unique()}
    samples = []
    projected = []
    starts = sorted(set(range(first_origin, max(issues), 7)) | set(issues))
    for day in starts:
        horizon = dates[day].days_in_month if day in issues else 28
        fields, scale = features(sales, day, horizon)
        if baseline_features is not None:
            fields = np.column_stack([fields, baseline_features(event_arrays, day, scale)])
        signals = event_features(event_arrays, day, scale)
        enriched = np.column_stack([fields, signals])
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            ready = [entry for entry in samples if entry[0] <= day]
            base, extra, target, weights = (
                np.concatenate(values)
                for values in zip(*(sample[1:] for sample in ready), strict=True)
            )
            if activity is None:
                group["event_active"] = np.any(
                    [array[:, day] > array[:, day - 28] for array in event_arrays], axis=0
                )
            else:
                group["event_active"] = activity(signals)
            params = {
                "objective": "reg:squarederror",
                "max_depth": 4,
                "eta": 0.06,
                "nthread": 4,
                "seed": 42,
                "tree_method": "hist",
            }
            for name, train, live in (("base", base, fields), ("enriched", extra, enriched)):
                fit = xgb.DMatrix(train, label=target, weight=weights, nthread=4)
                model = xgb.train(params, fit, num_boost_round=100)
                forecast = np.maximum(0, model.predict(xgb.DMatrix(live, nthread=4))) * scale
                if forecast.sum() <= 0:
                    raise ValueError("Expected positive total demand")
                group[name] = forecast * (group.candidate_units.sum() / forecast.sum())
            projected.append(group)
            print(f"Forecasted {month}", flush=True)
        label = (sales[0][:, day + horizon] - sales[0][:, day]) / scale
        samples.append((day + horizon, fields, enriched, label.clip(0, 6), scale))
    return pd.concat(projected, ignore_index=True)


def blend(rows, active_only, weight):
    subset = rows.loc[rows.event_active] if active_only else rows
    anchor = subset.candidate_units
    changed = (anchor + weight * (subset.enriched - subset.base)).clip(lower=0)
    total = changed.groupby(subset.month).transform("sum")
    adjusted = changed * anchor.groupby(subset.month).transform("sum") / total.replace(0, np.nan)
    result = rows.candidate_units.copy()
    result.loc[subset.index] = adjusted.fillna(anchor)
    return result


def evaluate(source, sales, returns, output, stock_events=False, reissue_events=False):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    dates, arrays = load_series(sales, products, enriched=False)
    if reissue_events:
        from day_seven_cancel_reissues import (
            MAX_DELAY,
            features,
            link,
            read_cancellations,
        )

        rows["candidate_units"] = rows.returns_units
        cancellations = read_cancellations(returns, set(products))
        if cancellations.empty:
            raise ValueError("No cancellable transactions found for the forecast cohort")
        linked = link(cancellations, sales)
        counts = cancellations.groupby(["product_id", "date"]).size().unstack(fill_value=0)
        counts = counts.reindex(index=products, columns=dates, fill_value=0).to_numpy()
        arrays_with_events = [np.pad(counts.cumsum(axis=1), ((0, 0), (1, 0)))]

        def pending_features(_arrays, day, _scale):
            return features(linked, products, dates[day], MAX_DELAY)

        rows = predict(rows, dates, arrays, arrays_with_events, pending_features)
        result = "reissue_units"
    elif stock_events:
        from day_seven_stock_movements import extract

        rows["candidate_units"] = rows.returns_units
        raw = extract(returns, products, dates.strftime("%Y-%m-%d"))
        movement = [
            np.pad(raw[:, :, i].cumsum(axis=1), ((0, 0), (1, 0))) for i in range(raw.shape[2])
        ]
        rows = predict(rows, dates, arrays, movement, stock_fields)
        result = "stock_units"
    else:
        rows = predict(rows, dates, arrays, load_returns(returns, dates, products))
        result = "returns_units"
    select_and_write(rows, output, result)


def select_and_write(rows, output, result):
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    baseline = (early.candidate_units - early.actual_units).abs()
    chosen = None
    best_gain = 0
    best = rows.candidate_units.copy()
    for active_only in (False, True):
        for weight in (0.25, 0.5):
            forecast = blend(rows, active_only, weight)
            gain = baseline - (forecast.loc[selection] - early.actual_units).abs()
            monthly = gain.groupby(early.month).sum()
            robust = gain.sum() > max(0, monthly.max())
            wape, _ = score(early.actual_units, forecast.loc[selection])
            print(f"selection {active_only}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, best = (active_only, weight), gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    control = rows.loc[~selection]
    for name, forecast in (
        ("reference", control.candidate_units),
        ("selected", best.loc[~selection]),
    ):
        wape, bias = score(control.actual_units, forecast)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows[result] = best
    rows[[*KEYS, "actual_units", "candidate_units", result]].to_csv(output, index=False, mode="x")


def stock_fields(arrays, day, _scale):
    return np.column_stack(
        [
            np.log1p(array[:, day] - array[:, day - window])
            for window in (14, 28, 56, 84)
            for array in arrays
        ]
    ).astype(np.float32)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "returns", "output"):
        parser.add_argument(field, type=Path)
    events = parser.add_mutually_exclusive_group()
    events.add_argument("--stock-events", action="store_true")
    events.add_argument("--reissue-events", action="store_true")
    evaluate(**vars(parser.parse_args()))
