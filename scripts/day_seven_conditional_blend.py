"""Learn product-dependent blend weights from earlier closed forecast months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import softmax
from verify_day_seven_target import CONTROL_MONTHS, KEYS, read_panel

EXPERTS = (
    "xgb_log",
    "xgb_l1",
    "xgb_huber",
    "xgb_tweedie",
    "xgb_quantiles",
    "catboost_l1",
    "lightgbm_l1",
    "ewma_14",
    "intermittent",
    "seasonal_364",
)
OPTIONS = [
    (kind, floor) for kind in ("global", "bands", "continuous") for floor in (0.5, 0.75, 0.9)
]


def month_inputs(rows, mode):
    observed = rows.observed.to_numpy()
    forecasts = rows[["anchor", *EXPERTS]].to_numpy() - observed[:, None]
    middle = np.median(forecasts[:, 1:], axis=1)
    rank = pd.Series(middle).rank(method="average", pct=True).to_numpy()
    columns = [np.ones(len(rows))]
    if mode == "bands":
        columns += [rank > 0.95, (rank > 0.8) & (rank <= 0.95), observed == 0]
    if mode == "continuous":
        scale = 20 + middle
        interquartile = np.diff(np.quantile(forecasts[:, 1:], (0.25, 0.75), axis=1), axis=0)[0]
        columns += [
            2 * rank - 1,
            np.minimum(observed / scale, 3) - 0.5,
            observed == 0,
            np.minimum(interquartile / scale, 2) - 0.3,
        ]
    return np.column_stack(columns), np.maximum(0, forecasts)


def blend(features, forecast, params, floor):
    weights = softmax(features @ params, axis=1)
    mixture = np.einsum("ij,ij->i", weights, forecast)
    mass = (1 - floor) * mixture + floor * forecast[:, 0]
    ratio = forecast[:, 0].sum() / mass.sum()
    return mass * ratio, mass, mixture, weights, ratio


def fit_weights(history, floor):
    shape = (history[0][0].shape[1], history[0][1].shape[1])
    # Start with more weight on the anchor even within the freely allocated share.
    prior = np.zeros(shape)
    prior[0, 0] = np.log(shape[1] - 1)
    portfolio_actual = sum(actual.sum() for _, _, actual, _ in history)
    penalty = 0.0008

    def objective(flat):
        weights = flat.reshape(shape)
        loss = 0.0
        gradient = np.zeros(shape)
        for features, forecasts, actual, observed in history:
            prediction, mass, mixture, probability, ratio = blend(
                features, forecasts, weights, floor
            )
            error = prediction + observed - actual
            smoothed = np.hypot(error, 3)
            loss += smoothed.sum()
            slope = error / smoothed
            derivative = ratio * (slope - (slope @ mass) / mass.sum())
            gradient += features.T @ (
                (1 - floor) * derivative[:, None] * probability * (forecasts - mixture[:, None])
            )
        change = weights - prior
        return (
            loss / portfolio_actual + 0.5 * penalty * np.square(change).sum(),
            (gradient / portfolio_actual + penalty * change).ravel(),
        )

    result = minimize(
        objective,
        prior.ravel(),
        jac=True,
        method="L-BFGS-B",
        options={"maxiter": 180, "ftol": 1e-10},
    )
    if not result.success:
        raise RuntimeError(result.message)
    return result.x.reshape(shape)


def run(source, huber_archive, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    control = read_panel(source, "anchor")
    first_control = CONTROL_MONTHS[0]
    selection = rows.month.lt(first_control)
    prior = pd.read_csv(
        huber_archive, dtype={"product": str}, usecols=[*KEYS, "adapter_False_g0.5"]
    )
    stronger = rows.loc[selection, KEYS].merge(prior, on=KEYS, how="left", validate="one_to_one")
    if stronger["adapter_False_g0.5"].isna().any() or rows.loc[selection, "month"].nunique() != 6:
        raise ValueError("Expected a Huber archive forecast for all six selection months")
    rows.loc[selection, "anchor"] = stronger["adapter_False_g0.5"].to_numpy()
    history = {kind: [] for kind, _ in OPTIONS}
    selection_loss = dict.fromkeys([("anchor", 1.0), *OPTIONS], 0.0)
    forecasts = []
    for month, group in rows.groupby("month", sort=True):
        in_selection = month < first_control
        if month == first_control:
            chosen = min(selection_loss, key=selection_loss.__getitem__)
            print("Locked on selection:", chosen, selection_loss, flush=True)
        actual, observed = group.actual.to_numpy(), group.observed.to_numpy()
        features = {kind: month_inputs(group, kind) for kind in history}
        result = group[[*KEYS, "actual", "observed", "anchor"]].copy()
        result["anchor_1.0"] = group.anchor
        for kind, floor in OPTIONS:
            matrix, candidates = features[kind]
            closed = history[kind]
            prediction = group.anchor.to_numpy()
            if len(closed) >= 2:
                weights = fit_weights(closed, floor)
                prediction = observed + blend(matrix, candidates, weights, floor)[0]
            result[f"{kind}_{floor}"] = prediction
            if in_selection:
                selection_loss[kind, floor] += np.abs(prediction - actual).sum()
        if in_selection:
            selection_loss["anchor", 1.0] += np.abs(group.anchor - actual).sum()
        else:
            result["forecast"] = result[f"{chosen[0]}_{chosen[1]}"]
        for kind, (matrix, candidates) in features.items():
            history[kind].append((matrix, candidates, actual, observed))
        forecasts.append(result)
        print(month, flush=True)
    result = pd.concat(forecasts, ignore_index=True)
    out = result.loc[result.month.ge(first_control)].copy()
    pd.testing.assert_frame_equal(
        out[[*KEYS, "observed", "actual"]].reset_index(drop=True),
        control[[*KEYS, "observed", "actual"]],
    )
    for kind, floor in [("anchor", 1.0), *OPTIONS]:
        name = f"{kind}_{floor}"
        error = out[name] - out.actual
        print(
            name, 100 * error.abs().sum() / out.actual.sum(), 100 * error.sum() / out.actual.sum()
        )
    result.to_csv(output, mode="x", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "huber_archive", "output"):
        parser.add_argument(field, type=Path)
    run(**vars(parser.parse_args()))
