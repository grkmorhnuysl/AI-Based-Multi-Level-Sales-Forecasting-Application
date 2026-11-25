"""Learn directional sales relationships between products from closed weeks."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales


def correlation(left, right):
    left = left - left.mean(axis=1, keepdims=True)
    right = right - right.mean(axis=1, keepdims=True)
    left /= np.maximum(1e-6, np.linalg.norm(left, axis=1, keepdims=True))
    right /= np.maximum(1e-6, np.linalg.norm(right, axis=1, keepdims=True))
    return right @ left.T


def learned_neighbors(weeks, horizon):
    width = weeks.shape[1] - horizon
    left = weeks[:, :width]
    future = (
        sum(weeks[:, step : step + width] for step in range(1, horizon + 1)) / horizon
    )
    own = left - left.mean(axis=1, keepdims=True)
    outcome = future - future.mean(axis=1, keepdims=True)
    coefficient = (own * outcome).sum(axis=1) / np.maximum(1e-6, (own**2).sum(axis=1))
    residual = future - own * coefficient[:, None]
    midpoint = width // 2
    first = correlation(left[:, :midpoint], residual[:, :midpoint])
    second = correlation(left[:, midpoint:], residual[:, midpoint:])
    consistent = np.where(
        np.sign(first) == np.sign(second), np.minimum(abs(first), abs(second)), 0
    )
    np.fill_diagonal(consistent, 0)
    count = min(16, len(weeks) - 1)
    selected = np.argpartition(consistent, -count, axis=1)[:, -count:]
    weights = np.take_along_axis(consistent * np.sign(first), selected, axis=1)
    support = abs(weights).sum(axis=1)
    weights /= np.maximum(1e-6, support[:, None])
    return selected, weights, support / count


def leading_factors(movement):
    historical = movement[:, :-1]
    center = historical.mean(axis=1, keepdims=True)
    historical = historical - center
    variance, temporal = np.linalg.eigh(historical.T @ historical)
    temporal = temporal[:, -12:][:, ::-1]
    variance = variance[-12:][::-1].clip(min=1e-6)
    loadings = historical @ temporal / variance
    current = (movement[:, -1:] - center).T @ loadings
    columns = []
    for horizon in (1, 3):
        n = historical.shape[1] - horizon
        own = historical[:, :n]
        future = (
            sum(historical[:, step : step + n] for step in range(1, horizon + 1))
            / horizon
        )
        outcome = future - future.mean(axis=1, keepdims=True)
        own = own - own.mean(axis=1, keepdims=True)
        slope = (own * outcome).sum(axis=1, keepdims=True) / (
            (own**2).sum(axis=1, keepdims=True) + 2
        )
        residual = outcome - own * slope
        for rank in (4, 12):
            design = temporal[:n, :rank]
            shift = design.mean(axis=0)
            design = design - shift
            coefficient = np.linalg.solve(
                design.T @ design + 0.6 * np.eye(rank), design.T @ residual.T
            )
            latest = (current[0, :rank] - shift) @ coefficient
            recent = np.vstack([temporal[-2:, :rank], current[:, :rank]])
            smooth = (recent.mean(axis=0) - shift) @ coefficient
            columns.extend([latest, smooth])
    return np.column_stack(columns)


def weekly_features(cash, cut, factors=False):
    blocks = min(78, cut // 7)
    total = cash[:, cut - blocks * 7 : cut].reshape(len(cash), blocks, 7).sum(axis=2)
    scale = np.maximum(5, total[:, :-1].mean(axis=1, keepdims=True))
    normalized = np.log1p(total / scale)
    movement = (normalized - normalized.mean(axis=0, keepdims=True)).astype(np.float32)
    if factors:
        return leading_factors(movement)
    output = []
    for horizon in (1, 3):
        indexes, weights, reliability = learned_neighbors(movement[:, :-1], horizon)
        recent = movement[:, -1] - movement[:, -9:-1].mean(axis=1)
        trend = movement[:, -3:].mean(axis=1) - movement[:, -11:-3].mean(axis=1)
        output.extend(
            [
                (weights * recent[indexes]).sum(axis=1),
                (weights * trend[indexes]).sum(axis=1),
                reliability,
            ]
        )
    return np.column_stack(output)


def evaluate(sales_path, source, output, factors=False):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    data = np.empty((len(rows), 8 if factors else 6))
    for month, panel in rows.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        np.testing.assert_allclose(
            cash[:, start : start + 7].sum(axis=1), panel.observed, atol=1e-4
        )
        data[panel.index] = weekly_features(cash, start + 7, factors)
        print(month, flush=True)
    for index, values in enumerate(data.T):
        rows[f"leading_{index}"] = values
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--factors",
        action="store_true",
        help="Use market-wide components of historical weekly sales",
    )
    evaluate(**vars(parser.parse_args()))
