"""Learn which day-seven forecast families are reliable for each product-month."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from scipy.special import softmax

KEYS = ["month", "product"]
EXPERTS = {
    "day-seven-catboost.csv": "skuTrue_blend",
    "day-seven-trajectory.csv": "d5_trajectoryTrue_blend",
    "day-seven-regime-change.csv": "regime_True_blend",
    "day-seven-conditional-analogs.csv": "ridge0.75_gain1.3",
    "day-seven-hurdle.csv": "hurdle1.5_blend",
    "day-seven-reorder-timing-split.csv": "reorderTrue_blend",
    "day-seven-robust-velocity.csv": "depth4_robustFalse_allocated",
    "day-seven-customer-budget.csv": "budget_True_blend",
}


def load_panel(directory):
    data = pd.read_csv(directory / "product-month-start.csv", dtype={"product": str})
    names = ["forecast", "d4_q0_alloc"]
    for filename, column in EXPERTS.items():
        panel = pd.read_csv(
            directory / filename, dtype={"product": str}, usecols=[*KEYS, column]
        )
        data = data.merge(panel, on=KEYS, validate="one_to_one")
        names.append(column)
    data = data.sort_values(KEYS, ignore_index=True)
    if len(data) != 28836 or data[names].isna().any().any():
        raise ValueError("Expected predictions for all original evaluation rows")
    return data, names


def inputs(frame, names):
    seen = frame.observed.to_numpy()
    remainder = np.maximum(0, frame[names].to_numpy() - seen[:, None])
    center = np.maximum(15, np.median(remainder, axis=1))
    scaled = remainder / center[:, None]
    n, m = scaled.shape
    common = np.column_stack(
        [
            np.log1p(center),
            np.log1p(seen / center),
            np.log1p(seen),
            scaled.max(axis=1) - scaled.min(axis=1),
            (remainder > 0).mean(axis=1),
        ]
    )
    feature = np.column_stack(
        [
            np.repeat(common, m, axis=0),
            scaled.ravel(),
            (scaled - np.median(scaled, axis=1)[:, None]).ravel(),
            np.tile(np.eye(m), (n, 1)),
        ]
    )
    return feature, center, remainder


def evaluate(directory, output, relative=False):
    rows, names = load_panel(directory)
    history = []
    predictions = {}
    for month, frame in rows.groupby("month"):
        features, scale, remainder = inputs(frame, names)
        if len(history) >= 3:
            x, w, y = [np.concatenate(block) for block in zip(*history, strict=True)]
            model = xgb.train(
                {
                    "objective": "reg:squarederror",
                    "max_depth": 3,
                    "eta": 0.055,
                    "min_child_weight": 800,
                    "nthread": 3,
                    "seed": 42,
                },
                xgb.DMatrix(x, label=y, weight=w, nthread=3),
                105,
            )
            risk = model.predict(xgb.DMatrix(features, nthread=3)).reshape(
                remainder.shape
            )
            if not relative:
                risk = np.maximum(0, risk)
            choices = {
                "soft": softmax(-risk / 0.25, axis=1),
                "sharp": softmax(-risk / 0.06, axis=1),
                "hard": np.eye(len(names))[np.argmin(risk, axis=1)],
            }
            for method, weights in choices.items():
                estimate = (remainder * weights).sum(axis=1)
                if estimate.sum() <= 0:
                    raise ValueError("No positive remaining forecast")
                fixed = estimate * remainder[:, 0].sum() / estimate.sum()
                for gain in (0.5, 1):
                    name = f"expert_{method}_{gain}"
                    forecasts = (
                        frame.observed.to_numpy()
                        + gain * fixed
                        + (1 - gain) * remainder[:, 1]
                    )
                    predictions.setdefault(name, np.full(len(rows), np.nan))[
                        frame.index
                    ] = forecasts
            print(month, flush=True)
        labels = frame.actual.to_numpy() - frame.observed.to_numpy()
        loss = np.abs(remainder - labels[:, None]) / scale[:, None]
        if relative:
            loss = np.clip(loss - loss[:, [1]], -3, 3)
        else:
            loss = np.minimum(3, loss)
        history.append((features, np.repeat(scale, len(names)), loss.ravel()))
    selection = rows.month.between("2011-03", "2011-05")
    control = rows.month.gt("2011-05")
    for key, forecast in predictions.items():
        rows[key] = forecast
        error = forecast - rows.actual
        print(
            key,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, control)
            ],
        )
    oracle = np.abs(
        rows.loc[control, names].to_numpy()
        - rows.loc[control, "actual"].to_numpy()[:, None]
    ).min(axis=1)
    print(
        "Retrospective row-wise minimum, diagnostic only:",
        100 * oracle.sum() / rows.loc[control, "actual"].sum(),
    )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--relative", action="store_true")
    evaluate(**vars(parser.parse_args()))
