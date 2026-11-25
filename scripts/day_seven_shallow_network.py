"""Test a regularized shallow model for seventh-day remaining revenue."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import build_month, load_sales
from scipy.optimize import minimize
from scipy.special import expit


def inputs(features, base, scales):
    safe = np.nan_to_num(features, nan=0.0)
    # Compress right-skewed counts and ratios while preserving their signs.
    safe = np.sign(safe) * np.log1p(np.abs(safe))
    return np.column_stack((safe, np.log1p(base / scales)))


def fit_model(x, scale, actual, month, width, penalty):
    mean = x.mean(axis=0)
    deviation = np.maximum(x.std(axis=0), 0.1)
    x = np.clip((x - mean) / deviation, -5, 5)
    columns = x.shape[1]
    weight = scale / scale.sum()
    target = actual / scale
    month_weight = np.bincount(month, weights=weight)
    random = np.random.default_rng(42)
    initial = np.r_[
        random.normal(0, 0.12, size=columns * width + width), np.zeros(width), 0.5
    ]

    def unpack(params):
        return (
            params[: columns * width].reshape(columns, width),
            params[columns * width : (columns + 1) * width],
            params[-width - 1 : -1],
            params[-1],
        )

    def objective(params):
        network, shifts, coefficients, intercept = unpack(params)
        activation = np.tanh(x @ network + shifts)
        summed = activation @ coefficients + intercept
        prediction = np.logaddexp(0, summed)
        error = prediction - target
        denom = np.hypot(error, 0.2)
        month_error = np.bincount(month, weights=weight * error) / month_weight
        gradient = (
            weight * (error / denom + penalty * month_error[month]) * expit(summed)
        )
        back = (gradient[:, None] * coefficients) * (1 - activation**2)
        l2 = 0.002
        loss = weight @ denom + penalty * (month_weight @ (month_error**2)) / 2
        loss += l2 * (params[:-1] @ params[:-1]) / 2
        derivative = np.r_[
            (x.T @ back).ravel(),
            back.sum(axis=0),
            activation.T @ gradient,
            gradient.sum(),
        ]
        derivative[:-1] += l2 * params[:-1]
        return loss, derivative

    fit = minimize(
        objective, initial, jac=True, method="L-BFGS-B", options={"maxiter": 125}
    )
    if not np.isfinite(fit.fun):
        raise RuntimeError(fit.message)
    network, shifts, coefficients, intercept = unpack(fit.x)

    def predict(features):
        norm = np.clip((features - mean) / deviation, -5, 5)
        return np.logaddexp(
            0, np.tanh(norm @ network + shifts) @ coefficients + intercept
        )

    return predict


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    history = []
    predictions = {}
    for month, group in rows.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        features, scale, observed, actual = build_month(sales, dates, start, 7)
        np.testing.assert_allclose(observed + actual, group.actual, atol=1e-4)
        base = group.forecast.to_numpy() - observed
        other = group.d4_q0_alloc.to_numpy() - observed
        x = inputs(features, base, scale)
        if len(history) >= 3:
            old_x, weight, target = [
                np.concatenate(parts) for parts in zip(*history, strict=True)
            ]
            codes = np.repeat(np.arange(len(history)), len(products))
            for penalty in (0, 0.5, 2):
                predict = fit_model(old_x, weight, target, codes, 8, penalty)
                raw = predict(x) * scale
                allocated = raw * base.sum() / raw.sum()
                for name, pred in (
                    ("raw", raw),
                    ("blend", (raw + other) / 2),
                    ("allocated", (allocated + other) / 2),
                ):
                    key = f"p{penalty}_{name}"
                    predictions.setdefault(key, np.full(len(rows), np.nan))[
                        group.index
                    ] = observed + pred
            print(month, flush=True)
        history.append((x, scale, actual))
    selection = rows.month.between("2011-03", "2011-05")
    for name, forecast in predictions.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, rows.month.gt("2011-05"))
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
