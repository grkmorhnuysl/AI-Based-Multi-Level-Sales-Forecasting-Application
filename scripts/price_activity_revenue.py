"""Test recent product activity and price shifts through an explicitly regularized model."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales
from scipy.optimize import minimize


def month_features(sales, dates, month):
    start = dates.get_loc(month.start_time)
    cut = start + 7
    end = start + month.days_in_month
    cash = sales["revenue"]
    quantity = sales["quantity"]
    scale = np.maximum(5, cash[:, max(0, cut - 84) : cut].sum(axis=1) / 3)
    known = cash[:, start:cut].sum(axis=1)
    recent = cash[:, cut - 28 : cut].sum(axis=1)
    previous = cash[:, max(0, cut - 56) : cut - 28].sum(axis=1)
    q_recent = quantity[:, cut - 28 : cut].sum(axis=1)
    q_previous = quantity[:, max(0, cut - 56) : cut - 28].sum(axis=1)
    price_diff = np.log((recent + 25) / (q_recent + 10)) - np.log(
        (previous + 25) / (q_previous + 10)
    )
    first = (cash[:, start:cut] > 0).sum(axis=1)
    breadth = (cash[:, cut - 28 : cut] > 0).sum(axis=1)
    covariates = np.column_stack(
        [
            np.ones(len(scale)),
            np.log1p(scale) / 8,
            np.log((recent + 25) / (previous + 25)),
            np.log((known + 10) / (np.maximum(10, recent / 4) + 10)),
            np.log((q_recent + 10) / (q_previous + 10)),
            price_diff,
            breadth / 28,
            first / 7,
            np.log1p(sales["lines"][:, start:cut].sum(axis=1)) / 5,
            np.full(len(scale), (month.days_in_month - 7) / 24),
        ]
    )
    return covariates, scale, known, cash[:, cut:end].sum(axis=1)


def fit(features, baseline, actual, penalty):
    def objective(coef):
        raw = baseline * np.exp(features @ coef)
        difference = raw - actual
        # Huber smoothing at 15 GBP keeps the objective close to total absolute error.
        norm = np.hypot(difference, 15)
        return norm.mean() + penalty * (coef @ coef), (
            features.T @ (difference * raw / norm) / len(raw) + 2 * penalty * coef
        )

    result = minimize(
        objective,
        np.zeros(features.shape[1]),
        jac=True,
        method="L-BFGS-B",
        bounds=[(-1.5, 1.5)] * features.shape[1],
    )
    if not result.success:
        raise ValueError(result.message)
    return result.x


def evaluate(sales_path, source):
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
        features, scale, observed, actual = month_features(
            sales, dates, pd.Period(month)
        )
        np.testing.assert_allclose(observed + actual, group.actual, atol=1e-4)
        reference = group.forecast.to_numpy() - observed
        base = (group.d4_q0_alloc.to_numpy() - observed + reference) / 2
        if len(history) >= 3:
            train_features, train_base, train_y = (
                np.concatenate(values) for values in zip(*history, strict=True)
            )
            for penalty in (0.2, 2, 20):
                coefficients = fit(train_features, train_base, train_y, penalty)
                raw = (base + 0.02 * scale) * np.exp(features @ coefficients)
                for kind, pred in (
                    ("free", raw),
                    ("allocated", raw * reference.sum() / raw.sum()),
                ):
                    name = (penalty, kind)
                    predictions.setdefault(name, np.full(len(rows), np.nan))[
                        group.index
                    ] = observed + pred
        history.append((features, base + 0.02 * scale, actual))
    selection = rows.month.between("2011-03", "2011-05")
    for name, prediction in predictions.items():
        error = prediction - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, rows.month > "2011-05")
            ],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sales_path", type=Path)
    parser.add_argument("source", type=Path)
    evaluate(**vars(parser.parse_args()))
