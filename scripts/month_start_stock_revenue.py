"""Compare month-start SKU forecasts with and without zero-price stock movements."""

from datetime import timedelta
from functools import partial
from pathlib import Path

import numpy as np
import xgboost as xgb
from app.product_window_revenue import (
    WINDOW_DAYS,
    experiment_parser,
    month_start,
    next_month,
    run,
)
from day_seven_stock_movements import extract, features, recovery_features

MIN_STOCK_HISTORY = 196  # 168 days of adjustment events and 28 days before the first event.


def stock_forecasts(windows, months, products, *, archive):
    last = next_month(months[-1])
    dates = [
        (windows.start + timedelta(days=offset)).isoformat()
        for offset in range((last - windows.start).days)
    ]
    stock = extract(archive, products, dates)
    units = np.diff(windows.totals[1], axis=1)

    def frame(start, end):
        core, seasonal, scale, _ = windows.features(start, end)
        side = np.column_stack((features(stock, start), recovery_features(stock, units, start)))
        return np.column_stack((core, seasonal)), side, scale

    training = []
    last_origin = (month_start(months[-1]) - windows.start).days
    for start in range(MIN_STOCK_HISTORY, last_origin - WINDOW_DAYS + 1, 7):
        end = start + WINDOW_DAYS
        core, side, scale = frame(start, end)
        training.append((end, core, side, scale, windows.actual(start, end) / scale))

    predictions = {}
    for month in months:
        start = (month_start(month) - windows.start).days
        end = (next_month(month) - windows.start).days
        past = [example for example in training if example[0] <= start]
        if not past:
            raise ValueError(f"No closed stock training windows at the start of {month}")
        core, side, scale = frame(start, end)
        train_core = np.concatenate([example[1] for example in past])
        train_side = np.concatenate([example[2] for example in past])
        weights = np.concatenate([example[3] for example in past]) / 10000
        target = np.concatenate([example[4] for example in past])
        elapsed = np.repeat([start - example[0] for example in past], len(products))
        predictions[month] = fit_candidates(
            train_core,
            train_side,
            core,
            side,
            weights,
            target,
            elapsed,
            scale * (end - start),
        )
        print(month, "complete origins", len(past), flush=True)
    return predictions


def fit_candidates(train_core, train_side, core, side, weights, target, elapsed, scale_days):
    candidates = {}
    for use_stock in (False, True):
        matrix = np.column_stack((train_core, train_side)) if use_stock else train_core
        inputs = np.column_stack((core, side)) if use_stock else core
        for name, label in (
            ("log", np.log1p(target)),
            ("sqrt", np.sqrt(target)),
            ("median", target),
        ):
            for half_life in (84, 10000):
                train = xgb.QuantileDMatrix(
                    matrix,
                    label=label,
                    weight=weights * np.exp2(-elapsed / half_life),
                    nthread=3,
                )
                params = dict(tree_method="hist", eta=0.065, max_depth=4, nthread=3, seed=42)
                if name == "median":
                    params.update(objective="reg:quantileerror", quantile_alpha=0.5)
                else:
                    params["objective"] = "reg:squarederror"
                pred = np.maximum(
                    0,
                    xgb.train(params, train, num_boost_round=95).inplace_predict(inputs),
                )
                if name == "log":
                    pred = np.expm1(pred)
                if name == "sqrt":
                    pred = pred**2
                prefix = "with_stock" if use_stock else "without_stock"
                model = f"{prefix}_{name}_half_life_{half_life}"
                candidates[model] = pred * scale_days / WINDOW_DAYS
    return candidates


if __name__ == "__main__":
    parser = experiment_parser(__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    run(args, generate=partial(stock_forecasts, archive=args.archive))
