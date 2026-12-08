"""Issue product forecasts for the supported dataset and horizon combinations."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from day21_calendar_portfolio import predict
from olist_delivery_revenue import DELIVERED, PURCHASE, build_example, load
import xgboost as xgb


def olist(directory, month):
    period = pd.Period(month, freq="M")
    if period < pd.Period("2017-07", freq="M"):
        raise ValueError("The Olist cohort requires six closed months through June 2017")
    cutoff = period.start_time + pd.Timedelta(days=7)
    rows = load(directory)
    rows = rows.loc[rows[PURCHASE] < cutoff].copy()
    rows.loc[rows[DELIVERED] >= cutoff, DELIVERED] = pd.NaT
    initial = rows.loc[rows[DELIVERED].between("2017-01-01", "2017-06-30 23:59:59")]
    products = initial.groupby("product_id").price.sum().nlargest(500).index
    rows = rows.loc[rows.product_id.isin(products)]
    features, labels, weights = [], [], []
    for past in pd.period_range("2017-02", period - 1, freq="M"):
        _, enriched, scale, observed, actual, _ = build_example(rows, products, past)
        features.append(enriched)
        labels.append((actual - observed) / scale)
        weights.append(scale)
    _, current, scale, observed, _, _ = build_example(rows, products, period)
    x, y, w = map(np.concatenate, (features, labels, weights))
    estimates = []
    for objective in ("reg:squarederror", "reg:quantileerror"):
        params = dict(objective=objective, eta=0.05, max_depth=3, nthread=2, seed=42)
        log_target = objective == "reg:squarederror"
        if not log_target:
            params["quantile_alpha"] = 0.5
        train = xgb.DMatrix(x, label=np.log1p(y) if log_target else y, weight=w, nthread=2)
        model = xgb.train(params, train, 100)
        pred = model.predict(xgb.DMatrix(current, nthread=2))
        estimates.append(np.maximum(0, np.expm1(pred) if log_target else pred))
    return pd.DataFrame(dict(product=products, month=month,
                             forecast_brl=observed + scale * np.mean(estimates, axis=0)))


def m5(history, month):
    # Input is a complete monthly panel for the same eligible cohort and store scope.
    months = pd.period_range(end=pd.Period(month, freq="M") - 1, periods=12, freq="M")
    table = history.pivot(index="product", columns="month", values="units")
    past = table.reindex(columns=months.astype(str))
    if past.empty or not np.isfinite(past).all().all() or (past < 0).any().any():
        raise ValueError("Expected twelve complete nonnegative monthly quantities per product")
    seasonal = past.to_numpy() * 0.25
    forecasts = seasonal + past.median(axis=1).to_numpy()[:, None] * 0.75
    future = pd.period_range(month, periods=12, freq="M").astype(str)
    return pd.DataFrame(forecasts, index=past.index, columns=future).rename_axis(
        columns="month").stack().rename("forecast_units").reset_index()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("scenario", choices=("olist-day7", "retail-day21", "m5-annual"))
    cli.add_argument("input", type=Path)
    cli.add_argument("month")
    cli.add_argument("output", type=Path)
    cli.add_argument("--complete-through", required=True, type=pd.Timestamp)
    cli.add_argument("--baseline", type=Path)
    cli.add_argument("--experimental", action="store_true",
                     help="Allow the exploratory Olist blend on previously examined periods")
    args = cli.parse_args()
    start = pd.Period(args.month, freq="M").start_time
    offset = {"olist-day7": 6, "retail-day21": 20, "m5-annual": -1}[args.scenario]
    if args.complete_through < start + pd.Timedelta(days=offset):
        cli.error("Incomplete input at the required issue date")
    if args.scenario == "olist-day7":
        if not args.experimental:
            cli.error("Olist requires --experimental pending independent validation")
        result = olist(args.input, args.month)
    elif args.scenario == "m5-annual":
        result = m5(pd.read_csv(args.input, dtype={"product": str}), args.month)
    else:
        if not args.baseline:
            cli.error("retail-day21 requires --baseline")
        sales = pd.read_csv(args.input, usecols=["product_id", "sale_date", "revenue"],
                            dtype={"product_id": str}, parse_dates=["sale_date"])
        result = predict(sales, pd.read_csv(args.baseline, dtype={"product": str}),
                         args.month, args.complete_through)
    result.to_csv(args.output, index=False, mode="x")
