"""Train product-share corrections with a monthly normalized absolute-error objective."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def shares(logits, base):
    mass = base * np.exp(np.clip(logits, -12, 12))
    return mass / mass.sum(axis=1, keepdims=True)


def share_objective(base, target, smoothing):
    total = target.sum(axis=1, keepdims=True)
    transition = np.maximum(10, smoothing * base)

    def loss(logits, _):
        probabilities = shares(logits.reshape(base.shape), base)
        forecast = probabilities * total
        error = forecast - target
        distance = np.hypot(error, transition)
        slope = error / distance
        likelihood_gradient = forecast * (
            slope - (slope * probabilities).sum(axis=1, keepdims=True)
        )
        # Gauss–Newton diagonal of the grouped logit objective.
        curvature_by_value = (transition**2 / distance**3) * forecast**2
        hessian = curvature_by_value * (1 - 2 * probabilities)
        hessian += probabilities**2 * curvature_by_value.sum(axis=1, keepdims=True)
        return likelihood_gradient.ravel(), np.maximum(0.01, hessian).ravel()

    return loss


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
        issue = dates.get_loc(pd.Timestamp(month + "-01"))
        features, scale, seen, actual = build_month(sales, dates, issue, 7)
        np.testing.assert_allclose(seen, group.observed, atol=1e-4)
        np.testing.assert_allclose(seen + actual, group.actual, atol=1e-4)
        anchor = np.maximum(0.1, group.d4_q0_alloc.to_numpy() - seen)
        market = (group.forecast.to_numpy() - seen).sum()
        features = np.column_stack([features, np.log1p(anchor / scale)])
        if len(history) >= 3:
            old_x, old_base, old_actual = [
                np.stack(values) for values in zip(*history, strict=True)
            ]
            train = xgb.DMatrix(old_x.reshape(-1, features.shape[1]), nthread=3)
            future = xgb.DMatrix(features, nthread=3)
            for depth in (2, 4):
                for smoothing in (0.15, 0.4):
                    model = xgb.train(
                        {
                            "max_depth": depth,
                            "eta": 0.035,
                            "nthread": 3,
                            "seed": 42,
                            "base_score": 0,
                            "min_child_weight": 100,
                            "lambda": 20,
                        },
                        train,
                        100,
                        obj=share_objective(old_base, old_actual, smoothing),
                    )
                    logits = model.predict(future)
                    for gain in (0.5, 1):
                        pred = (
                            shares((logits * gain)[None, :], anchor[None, :])[0]
                            * market
                        )
                        tag = f"share_d{depth}_s{smoothing}_g{gain}"
                        predictions.setdefault(tag, np.full(len(rows), np.nan))[
                            group.index
                        ] = seen + pred
            print(month, flush=True)
        history.append((features, anchor, actual))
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
