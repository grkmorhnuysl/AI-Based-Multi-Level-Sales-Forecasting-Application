"""Separate a change in buyer reach from a change in spending per buyer."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from verify_day_seven_target import KEYS, read_panel


def weekly_panels(sales, products, weekday):
    first = pd.Timestamp("2009-12-01")
    first += pd.Timedelta(days=(weekday - first.day_of_week) % 7)
    days = (sales.sale_date - first).dt.days
    selected = sales.loc[days.ge(0)].assign(week=days[days.ge(0)] // 7)
    weekly = selected.groupby(["product_id", "week"]).agg(
        value=("revenue", "sum"), buyers=("buyer", "nunique"),
    )
    weeks = range(int(days.max() // 7) + 1)
    return first, {
        name: weekly[name].unstack(fill_value=0).reindex(index=products, columns=weeks, fill_value=0).to_numpy()
        for name in ("value", "buyers")
    }


def estimate(weekly, point):
    cash = weekly["value"]
    buyers = weekly["buyers"]
    short_cash = cash[:, 4:point]
    short_buyers = buyers[:, 4:point]
    prior_cash = sum(cash[:, offset:point - 4 + offset] for offset in range(4)) / 4
    prior_buyers = sum(buyers[:, offset:point - 4 + offset] for offset in range(4)) / 4
    volume = np.log((short_buyers + 2) / (prior_buyers + 2))
    turnover = np.log((short_cash + 50) / (prior_cash + 50))
    ticket = turnover - volume
    future_cash = sum(cash[:, 4 + k:point - 3 + k] for k in range(1, 4)) / 3
    level = prior_cash[:, :-3] + 50
    label = np.log((future_cash + 50) / level).clip(-2, 2)
    weight = np.sqrt(level) * np.exp2(-np.arange(label.shape[1] - 1, -1, -1) / 20)
    covariates = [turnover, volume, ticket]
    slope = []
    for indexes in ((0,), (1, 2)):
        x = np.column_stack([covariates[i][:, :-3].ravel() for i in indexes])
        w = weight.ravel()
        target = label.ravel()
        coef = np.linalg.solve(x.T @ (w[:, None] * x) + np.eye(len(indexes)) * 250,
                               x.T @ (w * target))
        slope.append(sum(covariates[i][:, -1] * c for i, c in zip(indexes, coef, strict=True)))
    return np.expm1((slope[1] - slope[0]).clip(-0.35, 0.35))


def run(source, selection, sales_path, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    split = control.month.min()
    early = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    early = early.loc[early.month.lt(split)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([early, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    sales = pd.read_csv(
        sales_path, usecols=["sale_date", "product_id", "customer_id", "invoice_no", "revenue"],
        dtype={"product_id": str, "customer_id": str, "invoice_no": str}, parse_dates=["sale_date"],
    )
    sales = sales.loc[sales.product_id.isin(products)].copy()
    sales["buyer"] = sales.customer_id.fillna("invoice:" + sales.invoice_no)
    panels = {}
    options = [(0, 0)] + [(count, weight) for count in (100, 481, 2403) for weight in (0.25, 0.5, 1)]
    losses = dict.fromkeys(options, 0.0)
    locked = None
    for month, group in panel.groupby("month", sort=True):
        if month == split:
            locked = min(options, key=losses.get)
            print("Chosen on earlier months:", locked)
            losses = dict.fromkeys(options, 0.0)
        np.testing.assert_array_equal(group["product"], products)
        date = pd.Timestamp(month)
        weekday = date.day_of_week
        if weekday not in panels:
            panels[weekday] = weekly_panels(sales, products, weekday)
        first, weekly = panels[weekday]
        point = (date - first).days // 7 + 1
        np.testing.assert_allclose(weekly["value"][:, point - 1], group.observed, atol=1e-4)
        effect = estimate(weekly, point)
        base = group.anchor - group.observed
        rank = base.rank(method="first", ascending=False)
        for count, weight in options:
            updated = base * (1 + weight * np.where(rank.le(count), effect, 0))
            prediction = group.observed + updated * base.sum() / updated.sum()
            losses[count, weight] += (prediction - group.actual).abs().sum()
            if (count, weight) == locked:
                panel.loc[group.index, "forecast"] = prediction
    result = panel.loc[panel.month.ge(split)]
    print(sorted((round(100 * cost / result.actual.sum(), 6), choice) for choice, cost in losses.items())[:5])
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales_path", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
