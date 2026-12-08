"""Learn absolute-error corrections from disagreements between archived forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_expert_selector import load_panel
from verify_day_seven_target import KEYS, read_panel


def run(directory, source, output):
    rows, experts = load_panel(directory)
    incumbent = read_panel(source, "forecast")
    first_control = incumbent.month.min()
    keys = KEYS + ["observed", "actual"]
    aligned = rows.loc[rows.month.ge(first_control), keys].reset_index(drop=True)
    pd.testing.assert_frame_equal(aligned, incumbent[keys])
    archive = pd.read_csv(directory / "day-seven-catboost-huber-adapter.csv",
                          dtype={"product": str}, usecols=keys + ["adapter_False_g0.5"])
    rows = rows.merge(archive, on=keys, validate="one_to_one")
    if len(rows) != 28836 or rows["adapter_False_g0.5"].isna().any():
        raise ValueError("Expected a Huber forecast for every selection and control row")
    rows = rows.merge(incumbent[KEYS + ["forecast"]].rename(columns={"forecast": "incumbent"}),
                      on=KEYS, how="left", validate="one_to_one")
    options = [("base", 0, 0)] + [
        (kind, count, weight) for kind in ("common", "disagreement", "increment")
        for count in (100, 481, 2403) for weight in (0.25, 0.5, 1)
    ]
    losses = dict.fromkeys(options, 0.0)
    history = []
    locked = None
    for month, group in rows.groupby("month", sort=True):
        observed = group.observed.to_numpy()
        raw = np.maximum(0, group["adapter_False_g0.5"].to_numpy() - observed)
        estimates = np.maximum(0, group[experts].to_numpy() - observed[:, None])
        median = np.median(estimates, axis=1)
        scale = np.maximum(20, (median + raw) / 2)
        common = np.column_stack([np.log1p(scale), np.log1p(observed / scale), raw / scale])
        different = np.column_stack([
            common, (estimates - raw[:, None]) / scale[:, None],
            (estimates.max(axis=1) - estimates.min(axis=1)) / scale,
        ])
        actual = group.actual.to_numpy()
        if len(history) >= 3:
            if month == first_control:
                locked = min(options, key=losses.get)
                print("Chosen on earlier months:", locked, flush=True)
                losses = dict.fromkeys(options, 0.0)
            old, weights, labels = (np.concatenate(block) for block in zip(*history, strict=True))
            prediction = {}
            for name, current in (("common", common), ("disagreement", different)):
                fit = xgb.DMatrix(old[:, :current.shape[1]], label=labels, weight=weights, nthread=3)
                model = xgb.train(
                    dict(objective="reg:absoluteerror", max_depth=3, eta=0.06,
                         seed=42, nthread=3, tree_method="hist"),
                    fit, num_boost_round=80,
                )
                prediction[name] = model.predict(xgb.DMatrix(current, nthread=3)) * scale
            prediction["increment"] = prediction["disagreement"] - prediction["common"]
            anchor = group.incumbent.fillna(group["adapter_False_g0.5"]).to_numpy() - observed
            rank = pd.Series(anchor).rank(method="first", ascending=False).to_numpy()
            for option in options:
                kind, count, weight = option
                changed = np.maximum(0, anchor + weight * np.where(rank <= count, prediction[kind], 0)) if weight else anchor
                forecast = observed + changed * anchor.sum() / changed.sum()
                losses[option] += np.abs(forecast - actual).sum()
                if option == locked:
                    rows.loc[group.index, "selected"] = forecast
        history.append((different, scale, ((actual - observed - raw) / scale).clip(-3, 3)))
        print(month, flush=True)
    result = rows.loc[rows.month.ge(first_control), keys + ["selected"]].rename(columns={"selected": "forecast"})
    print(sorted((round(100 * error / result.actual.sum(), 6), option)
                 for option, error in losses.items())[:6])
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("directory", "source", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
