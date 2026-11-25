"""Tune the four established day-seven adjustments jointly on closed months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_forecast_increment import COLUMNS, KEYS, apply_delta
from scipy.optimize import minimize

SOURCES = ("invoice-sessions-short", "surprise", "buyer-tiers", "stock-movements")
FIXED = np.array([1.0, 0.25, 0.5, 1.0])
STOCK = ["stock_move_8", "stock_move_9"]


def read_panel(directory):
    rows = None
    for source in SOURCES:
        path = directory / f"day-seven-{source}-adapter.csv"
        columns = KEYS + ["observed", "actual", "d4_q0_alloc", *COLUMNS]
        extra = STOCK if source == "stock-movements" else []
        adapter = pd.read_csv(path, dtype={"product": str}, usecols=columns + extra)
        adapter[source] = adapter[COLUMNS[0]] - adapter[COLUMNS[1]]
        if extra:
            adapter[source] = adapter[source].where(adapter[extra].gt(0).any(axis=1), 0)
        kept = columns[:5] if rows is None else KEYS
        adapter = adapter.loc[adapter[COLUMNS].notna().all(axis=1), kept + [source]]
        rows = (
            adapter
            if rows is None
            else rows.merge(adapter, on=KEYS, validate="one_to_one")
        )
    return rows.sort_values(KEYS, ignore_index=True)


def forecast(panel, anchor, weights, groups):
    result = anchor
    for index, source in enumerate(SOURCES):
        delta = panel[source].to_numpy() * weights[groups, index]
        result = apply_delta(panel, result, delta, 1)
    return result


def fit(panel, groups, group_count, strength):
    center = np.tile(FIXED, (group_count, 1))
    weights_of_change = panel[list(SOURCES)].abs().mean().to_numpy().clip(min=1)
    anchor = panel.d4_q0_alloc.to_numpy()
    actual = panel.actual.to_numpy()

    def objective(values):
        weight = values.reshape(center.shape)
        prediction = forecast(panel, anchor, weight, groups)
        error = np.hypot(prediction - actual, 2).mean()
        regularizer = ((weight - center) ** 2 * weights_of_change).mean()
        return error + strength * regularizer

    solution = minimize(
        objective, center.ravel(), bounds=[(0, 2)] * center.size, method="L-BFGS-B"
    )
    if not solution.success:
        raise RuntimeError(solution.message)
    return solution.x.reshape(center.shape)


def evaluate(directory, anchor_path, incumbent_path, output):
    panel = read_panel(directory)
    high = (
        (panel.d4_q0_alloc - panel.observed)
        .groupby(panel.month)
        .rank(pct=True)
        .gt(0.8)
        .to_numpy()
        .astype(int)
    )
    groups = {"global": np.zeros(len(panel), dtype=int), "rank": high}
    selection = panel.month.le("2011-05")
    training = panel.month.lt("2011-05")
    validation = panel.month.eq("2011-05")
    held = panel[validation]
    actual = held.actual.to_numpy()
    held_anchor = held.d4_q0_alloc.to_numpy()
    fixed = forecast(held, held_anchor, FIXED[None, :], groups["global"][validation])
    scores = {("fixed", None): np.abs(fixed - actual).sum()}
    for name, labels in groups.items():
        for penalty in (0.05, 0.2, 0.6):
            parameters = fit(
                panel[training], labels[training], int(labels.max()) + 1, penalty
            )
            predicted = forecast(held, held_anchor, parameters, labels[validation])
            scores[name, penalty] = np.abs(predicted - actual).sum()
    for key, error in scores.items():
        print(key, "May WAPE", 100 * error / actual.sum())
    choice, penalty = min(scores, key=scores.get)
    labels = groups["global"] if choice == "fixed" else groups[choice]
    weight = (
        FIXED[None, :]
        if penalty is None
        else fit(panel[selection], labels[selection], int(labels.max()) + 1, penalty)
    )

    control = panel[~selection].copy()
    anchor = pd.read_csv(
        anchor_path, dtype={"product": str}, usecols=KEYS + ["forecast"]
    )
    incumbent = pd.read_csv(
        incumbent_path, dtype={"product": str}, usecols=KEYS + ["forecast"]
    )
    control = control.merge(
        anchor.rename(columns={"forecast": "anchor"}),
        on=KEYS,
        validate="one_to_one",
        how="left",
    )
    control = control.merge(
        incumbent.rename(columns={"forecast": "incumbent"}),
        on=KEYS,
        validate="one_to_one",
        how="left",
    )
    initial = control.anchor.to_numpy()
    expected = forecast(control, initial, FIXED[None, :], groups["global"][~selection])
    np.testing.assert_allclose(expected, control.incumbent, atol=1e-8, rtol=1e-10)
    control["forecast"] = forecast(control, initial, weight, labels[~selection])
    control.to_csv(
        output, columns=KEYS + ["observed", "actual", "forecast"], index=False, mode="x"
    )
    print("Frozen before control:", choice, penalty, weight.tolist())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "anchor_path", "incumbent_path", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
