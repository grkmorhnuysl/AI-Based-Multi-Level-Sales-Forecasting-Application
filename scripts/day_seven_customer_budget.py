"""Forecast customer budgets at day seven and distribute them across past baskets."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_reorder_timing import customer_visits
from product_month_start_revenue import build_month, load_sales


def customer_state(visits, cutoff):
    prior = visits[
        visits.sale_date.ge(cutoff - pd.Timedelta(days=180))
        & visits.sale_date.lt(cutoff)
    ]
    daily = prior.groupby(["customer_id", "sale_date"], as_index=False).revenue.sum()
    customer = daily.groupby("customer_id").agg(
        recent=("sale_date", "max"),
        sessions=("revenue", "size"),
        total=("revenue", "sum"),
        typical=("revenue", "median"),
    )
    customer = customer[customer.sessions.ge(2)].copy()
    customer["age"] = (cutoff - customer.pop("recent")).dt.days
    scale = np.maximum(10, customer.total / 6).to_numpy()
    columns = [
        np.log1p(scale),
        np.log1p(customer.sessions),
        np.log1p(customer.typical),
        np.log1p(customer.age),
    ]
    for days in (7, 14, 28, 56, 84):
        active = (
            daily[daily.sale_date.ge(cutoff - pd.Timedelta(days=days))]
            .groupby("customer_id")
            .revenue
        )
        spend = active.sum().reindex(customer.index, fill_value=0)
        count = active.size().reindex(customer.index, fill_value=0)
        columns.extend([np.log1p(spend.to_numpy() / scale), np.log1p(count)])
    return customer.index, np.column_stack(columns), scale, prior


def distribute(history, customers, budgets, cutoff, products, scale):
    usable = history[history.customer_id.isin(customers)].copy()
    age = (cutoff - usable.sale_date).dt.days
    usable["weighted_sales"] = usable.revenue * 0.5 ** (age / 45)
    baskets = usable.groupby(["customer_id", "product_id"]).weighted_sales.sum()
    total = baskets.groupby(level="customer_id").transform("sum")
    share = baskets / total
    allocation = share * share.index.get_level_values("customer_id").map(
        pd.Series(budgets, index=customers)
    )
    demand = (
        allocation.groupby(level="product_id").sum().reindex(products, fill_value=0)
    )
    direct = baskets.groupby(level="product_id").sum().reindex(products, fill_value=0)
    return np.column_stack(
        [np.log1p(demand.to_numpy() / scale), np.log1p(direct.to_numpy() / scale)]
    )


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    visits = customer_visits(sales_path, products)
    customer_history, product_history = [], []
    forecasts = {}
    params = {
        "objective": "reg:squarederror",
        "max_depth": 4,
        "eta": 0.055,
        "nthread": 3,
        "seed": 42,
        "min_child_weight": 300,
    }
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        issue = dates.get_loc(month.start_time)
        cutoff = month.start_time + pd.Timedelta(days=7)
        end = (month + 1).start_time
        customers, cx, scales, prior = customer_state(visits, cutoff)
        common, scale, seen, remaining = build_month(sales, dates, issue, 7)
        current = rows.month.eq(str(month))
        if len(customer_history) >= 3:
            hx, hs, hy = [
                np.concatenate(values) for values in zip(*customer_history, strict=True)
            ]
            customer = xgb.train(
                params,
                xgb.DMatrix(hx, label=np.log1p(hy / hs), weight=hs, nthread=3),
                110,
            )
            budget = (
                np.maximum(0, np.expm1(customer.predict(xgb.DMatrix(cx, nthread=3))))
                * scales
            )
            signal = distribute(prior, customers, budget, cutoff, products, scale)
            features = np.column_stack([common, signal])
            if current.any():
                np.testing.assert_allclose(
                    seen, rows.loc[current, "observed"], atol=1e-4
                )
                np.testing.assert_allclose(
                    seen + remaining, rows.loc[current, "actual"], atol=1e-4
                )
                tx, tw, ty = [
                    np.concatenate(values)
                    for values in zip(*product_history, strict=True)
                ]
                anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - seen
                total = (rows.loc[current, "forecast"].to_numpy() - seen).sum()
                for include in (False, True):
                    width = features.shape[1] if include else common.shape[1]
                    tree = xgb.train(
                        params,
                        xgb.DMatrix(
                            tx[:, :width], label=np.log1p(ty), weight=tw, nthread=3
                        ),
                        110,
                    )
                    raw = (
                        np.maximum(
                            0,
                            np.expm1(
                                tree.predict(
                                    xgb.DMatrix(features[:, :width], nthread=3)
                                )
                            ),
                        )
                        * scale
                    )
                    shape = raw * total / raw.sum()
                    for tag, value in (
                        ("allocated", shape),
                        ("blend", (shape + anchor) / 2),
                    ):
                        name = f"budget_{include}_{tag}"
                        forecasts.setdefault(name, np.full(len(rows), np.nan))[
                            current
                        ] = seen + value
                print(month, flush=True)
            product_history.append((features, scale, remaining / scale))
        future = (
            visits[visits.sale_date.ge(cutoff) & visits.sale_date.lt(end)]
            .groupby("customer_id")
            .revenue.sum()
        )
        customer_history.append(
            (cx, scales, future.reindex(customers, fill_value=0).to_numpy())
        )
    selection = rows.month.le("2011-05")
    for name, forecast in forecasts.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, ~selection)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
