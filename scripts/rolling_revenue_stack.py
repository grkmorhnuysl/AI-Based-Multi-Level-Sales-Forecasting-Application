"""Train or issue a day-seven remaining-revenue model from as-of base forecasts."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls


FEATURES = {
    "olist": ["with_orders_0", "with_orders_0.5", "with_orders_0.65", "without_orders_0"],
    "retail": ["forecast", "d4_q0_alloc", "d4_q0.5_alloc", "adapter_False_g0.5"],
}


def matrix(rows, fields):
    values = rows[fields].to_numpy() - rows.observed.to_numpy()[:, None]
    if not np.isfinite(values).all():
        raise ValueError("Incomplete candidate forecasts")
    return np.maximum(0, values)


def fit(rows, scenario):
    fields = FEATURES[scenario]
    x = matrix(rows, fields)
    y = (rows.actual - rows.observed).to_numpy()
    # Temper large product-months while retaining their contribution to total revenue.
    weights = 1 / np.sqrt(np.maximum(1, x.mean(axis=1)))
    coef, _ = nnls(x * weights[:, None], y * weights)
    predicted = x @ coef
    if predicted.sum() <= 0:
        raise ValueError("No positive fitted revenue")
    coef *= y.sum() / predicted.sum()
    model = dict(scenario=scenario, fields=fields, weights=coef.tolist(),
                 trained_through=rows.month.max())
    if scenario == "olist":
        monthly = rows.groupby("month")[["actual", "observed", "due_open_brl"]].sum().tail(3)
        # Open orders and already delivered revenue measure current cohort activity.
        model["remaining_ratio"] = float((monthly.actual - monthly.observed).sum()
                                         / (monthly.observed + monthly.due_open_brl).sum())
    return model


def issue(rows, model):
    if rows.month.min() <= model["trained_through"]:
        raise ValueError("Issue month overlaps training")
    remaining = pd.Series(matrix(rows, model["fields"]) @ model["weights"], index=rows.index)
    if "remaining_ratio" in model:
        budget = (rows.observed + rows.due_open_brl).sum() * model["remaining_ratio"]
        if remaining.sum() > 0:
            remaining *= budget / remaining.sum()
    return rows.observed + remaining


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=["train", "issue", "backtest"])
    cli.add_argument("scenario", choices=FEATURES)
    cli.add_argument("input", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--month", required=True, help="First issue month")
    cli.add_argument("--model", type=Path)
    args = cli.parse_args()
    rows = pd.read_csv(args.input, dtype={"product": str})
    if rows.duplicated(["month", "product"]).any():
        cli.error("Duplicate product-month")
    if args.command == "issue":
        if not args.model:
            cli.error("issue requires --model")
        model = json.loads(args.model.read_text())
        if model["scenario"] != args.scenario:
            cli.error("Model scenario mismatch")
        target = rows.loc[rows.month == args.month].copy()
        if target.empty:
            cli.error("Missing issue month")
        target["prediction"] = issue(target, model)
        target[["month", "product", "prediction"]].to_csv(args.output, index=False, mode="x")
        return
    rows = rows.loc[rows[FEATURES[args.scenario]].notna().any(axis=1)]
    if args.command == "train":
        model = fit(rows.loc[rows.month < args.month], args.scenario)
        with args.output.open("x") as stream:
            json.dump(model, stream, indent=2)
        return
    results = []
    for month, target in rows.loc[rows.month >= args.month].groupby("month"):
        model = fit(rows.loc[rows.month < month], args.scenario)
        results.append(target[["month", "product", "actual"]].assign(prediction=issue(target, model)))
    result = pd.concat(results)
    error = result.prediction - result.actual
    print("WAPE, bias", 100 * error.abs().sum() / result.actual.sum(),
          100 * error.sum() / result.actual.sum())
    result[["month", "product", "actual", "prediction"]].to_csv(args.output, index=False, mode="x")


if __name__ == "__main__":
    main()
