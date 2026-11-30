"""Additional models for the Iowa fixed-origin study."""

import numpy as np
from catboost import CatBoostRegressor


def ridge_adjustment(train, exposure, price, factors):
    """Fit scope-level annual changes from the past, then apply a shrunk adjustment."""
    if len(train) < 24:
        return np.ones((12, 1))
    real_rate = train.sum(axis=1) / exposure[:-12] / price[:-12]
    change = np.log(real_rate[12:] / real_rate[:-12])
    differences = factors[12:] - factors[:-12]
    observed = differences[:-12]
    center, scale = observed.mean(axis=0), np.maximum(observed.std(axis=0), 1e-9)
    x = (observed - center) / scale
    coefficient = np.linalg.solve(x.T @ x + 24 * np.eye(x.shape[1]), x.T @ (change - change.mean()))
    projected = np.clip((differences[-12:] - center) / scale, -3, 3)
    return np.exp(np.clip(projected @ coefficient, -0.12, 0.12))[:, None]


def pooled_boost(train, quantity, days, use_calendar):
    def features(y, q, before, after):
        scale = y.mean(axis=0)
        denominator = np.where(scale > 0, scale, 1)
        activity = (y > 0).mean(axis=0)
        recent = y[-3:].mean(axis=0) / denominator
        unit_value = y.sum(axis=0) / np.maximum(q.sum(axis=0), 1)
        statics = np.stack([np.log1p(scale), activity, recent, np.log1p(unit_value)], axis=1)
        values = [np.clip(y / denominator, 0, 20).ravel()[:, None], np.tile(statics, (12, 1)),
                  np.repeat(np.arange(12), len(scale))[:, None]]
        if use_calendar:
            values.append(np.repeat(after / before, len(scale))[:, None])
        return np.column_stack(values), scale

    features_by_year, data_by_year, weights_by_year = [], [], []
    for end in range(12, len(train), 12):
        x, scale = features(train[end - 12:end], quantity[end - 12:end], days[end - 12:end], days[end:end + 12])
        has_history = np.tile(scale > 0, 12)
        features_by_year.append(x[has_history])
        ratios = train[end:end + 12] / np.where(scale > 0, scale, 1)
        data_by_year.append(np.clip(ratios.ravel()[has_history], 0, 20))
        weights_by_year.append(np.sqrt(np.tile(scale, 12)[has_history]))
    weights = np.concatenate(weights_by_year)
    model = CatBoostRegressor(iterations=100, depth=4, learning_rate=0.08, loss_function="MAE",
                              random_seed=41, thread_count=2, verbose=False, allow_writing_files=False)
    model.fit(np.concatenate(features_by_year), np.concatenate(data_by_year), sample_weight=weights / weights.mean())
    x, scale = features(train[-12:], quantity[-12:], days[-24:-12], days[-12:])
    return np.maximum(model.predict(x).reshape(12, -1), 0) * scale
