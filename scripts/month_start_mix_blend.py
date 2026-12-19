"""Fit convex product-mix blends to prior months without changing revenue totals."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy.optimize import minimize

CANDIDATES = ["absolute", "squared", "log"]


def normalize(rows, columns, groups):
    matrix = rows[columns].to_numpy(copy=True)
    groups = rows.groupby(groups).indices
    for indices in groups.values():
        totals = matrix[indices].sum(axis=0)
        if (totals <= 0).any():
            raise ValueError("Each candidate must have positive revenue within each group")
        matrix[indices] *= totals[0] / totals
    return matrix


def fit_weights(matrix, actual, penalty):
    anchor = np.zeros(matrix.shape[1])
    anchor[0] = 1
    total = actual.sum()
    if total <= 0:
        return anchor
    width = 25 * 10_000

    def loss(weights):
        error = matrix @ weights - actual
        smooth = np.hypot(error, width)
        distance = weights - anchor
        return (
            smooth.sum() / total + penalty * (distance @ distance),
            matrix.T @ (error / smooth) / total + 2 * penalty * distance,
        )

    result = minimize(
        loss,
        anchor,
        jac=True,
        method="SLSQP",
        bounds=[(0, 1)] * len(anchor),
        constraints=[{"type": "eq", "fun": lambda weights: weights.sum() - 1}],
        options={"ftol": 1e-9},
    )
    if not result.success:
        raise ValueError(f"Blend fitting failed: {result.message}")
    return result.x


def forecast(rows, mode, penalty):
    columns = ["anchor", *CANDIDATES, *(name + "_new" for name in CANDIDATES)]
    by_volume = mode != "portfolio"
    rows = rows.copy()
    rows["band"] = rows.high_volume if by_volume else 0
    if mode == "disagreement":
        raw = normalize(rows, columns, ["month"])
        disagreement = np.ptp(raw, axis=1) / np.maximum(raw[:, 0], 100 * 10_000)
        relative = pd.Series(disagreement, index=rows.index)
        percentile = relative.groupby([rows.month, rows.high_volume]).rank(pct=True)
        rows["band"] = 2 * rows.high_volume + percentile.gt(0.5).astype(int)
    matrix = normalize(rows, columns, ["month", "band"])
    actual = rows.actual_units.to_numpy()
    months = rows.month.to_numpy()
    bands = rows.band.to_numpy()
    predictions = matrix[:, 0].copy()
    calendar = sorted(set(months))
    for index, month in enumerate(calendar):
        if index < 2:
            continue
        first = max(0, index - 3) if mode == "recent_volume" else 0
        earlier = np.isin(months, calendar[first:index])
        for band in np.unique(bands):
            train = earlier & (bands == band)
            current = (months == month) & (bands == band)
            weights = fit_weights(matrix[train], actual[train], penalty)
            predictions[current] = matrix[current] @ weights
    return pd.Series(predictions, index=rows.index)


def product_forecast(rows, strength, count):
    columns = ["anchor", *CANDIDATES, *(name + "_new" for name in CANDIDATES)]
    matrix = normalize(rows, columns, ["month"])
    base = forecast(rows, "recent_volume", 0.015)
    actual = rows.actual_units.to_numpy()
    improvements = np.abs(matrix - actual[:, None]) - np.abs(base.to_numpy() - actual)[:, None]
    improvements /= np.maximum(matrix[:, :1], 100 * 10_000)
    losses = rows[KEYS].join(pd.DataFrame(improvements, index=rows.index, columns=columns))
    result = base.copy()
    for month, group in rows.groupby("month", sort=True):
        # Each expert weight uses realized errors strictly before the target month.
        history = losses.loc[losses.month.lt(month)]
        recent_months = sorted(history.month.unique())[-4:]
        if len(recent_months) < 2:
            continue
        recent = history.loc[history.month.isin(recent_months)]
        loss = recent.groupby("product")[columns].mean().reindex(group["product"])
        products = group.anchor.rank(method="first", ascending=False).le(count)
        positions = rows.index.get_indexer(group.index)
        weight = np.exp(-strength * loss.clip(-1, 1).fillna(0).to_numpy())
        estimate = np.sum(matrix[positions] * weight, axis=1) / weight.sum(axis=1)
        revised = base.loc[group.index].copy()
        revised.loc[products] = 0.75 * revised.loc[products] + 0.25 * estimate[products]
        result.loc[group.index] = revised * (group.anchor.sum() / revised.sum())
    return result


def correct_recent_errors(rows, baseline, weight):
    totals = rows.groupby("month").actual_units.transform("sum")
    budget = baseline.groupby(rows.month).transform("sum")
    realized = rows[KEYS].assign(error=rows.actual_units / totals - baseline / budget)
    adjusted = baseline.copy()
    for month, group in rows.groupby("month", sort=True):
        closed = realized.loc[realized.month.lt(month)]
        recent_months = sorted(closed.month.unique())[-3:]
        if len(recent_months) < 2:
            continue
        past = closed.loc[closed.month.isin(recent_months)]
        average_error = past.groupby("product").error.mean().reindex(group["product"])
        original = baseline.loc[group.index]
        change = average_error.fillna(0).to_numpy() * original.sum() * weight
        limit = 0.35 * original
        corrected = original + change.clip(-limit, limit)
        adjusted.loc[group.index] = corrected * original.sum() / corrected.sum()
    return adjusted


def predict(rows, method):
    if method is None:
        return rows.anchor
    if method[0] == "product":
        return product_forecast(rows, *method[1:])
    if method[0] == "residual":
        model = product_forecast(rows, 6.0, rows["product"].nunique())
        return correct_recent_errors(rows, model, method[1])
    return forecast(rows, *method)


def evaluate(original, extra, output):
    original = pd.read_csv(original, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    extra = pd.read_csv(extra, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    shared = [*KEYS, "actual_units", "high_volume"]
    pd.testing.assert_frame_equal(original[shared], extra[shared])
    rows = original[shared + CANDIDATES].copy()
    rows["anchor"] = extra.candidate_units
    for name in CANDIDATES:
        rows[name + "_new"] = extra[name]
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    options = [
        ("portfolio", 0.0),
        ("portfolio", 0.005),
        ("volume", 0.005),
        ("volume", 0.015),
        ("disagreement", 0.005),
        ("disagreement", 0.015),
        ("recent_volume", 0.015),
        ("product", 2.0, 100),
        ("product", 6.0, 100),
        ("product", 2.0, rows["product"].nunique()),
        ("product", 6.0, rows["product"].nunique()),
        ("residual", 0.25),
        ("residual", 0.5),
    ]
    scores = {None: score(early.actual_units, early.anchor)}
    for option in options:
        scores[option] = score(early.actual_units, predict(early, option))
    chosen = min(scores, key=scores.get)
    for name, (wape, bias) in sorted(scores.items(), key=lambda item: item[1]):
        print(f"selection {name}: WAPE {wape:.4f} bias {bias:+.4f}")
    rows["candidate_units"] = predict(rows, chosen)
    test = rows.loc[~selection]
    for column in ("anchor", "candidate_units"):
        wape, bias = score(test.actual_units, test[column])
        print(f"historical {column}: WAPE {wape:.4f} bias {bias:+.4f}")
    rows[[*KEYS, "actual_units", "anchor", "candidate_units"]].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("original", "extra", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
