"""Backtest volume changes for repeat and other buyers at day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from verify_day_seven_target import KEYS, read_panel

PAIR = ["product_id", "customer_id"]


def classify(lines, cutoff, products):
    first = cutoff - pd.Timedelta(days=168)
    known = lines.loc[lines.sale_date.between(first, cutoff, inclusive="left")]
    counts = known.groupby(PAIR).sale_date.nunique()
    recurring = counts.index[counts.ge(3)]
    known = known.assign(recurring=pd.MultiIndex.from_frame(known[PAIR]).isin(recurring))
    known["age"] = (cutoff - known.sale_date).dt.days
    values = []
    for low, high in ((1, 28), (29, 84)):
        recent = known.loc[known.age.between(low, high)]
        values.append(
            recent.groupby(["product_id", "recurring"]).revenue.sum().unstack(fill_value=0)
            .reindex(index=products, columns=[False, True], fill_value=0).to_numpy()
        )
    return recurring, *values


def run(source, selection, sales_path, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    earlier = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    earlier = earlier.loc[earlier.month.lt(control.month.min())].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([earlier, control], ignore_index=True).sort_values(KEYS)
    lines = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str}, parse_dates=["sale_date"],
    )
    lines = lines.loc[lines.product_id.isin(control["product"])]
    options = [("base", 0, 0)] + [
        (kind, count, weight) for kind in ("both", "repeat", "other")
        for count in (100, 481, 2403) for weight in (0.25, 0.5, 1)
    ]
    losses = dict.fromkeys(options, 0.0)
    locked = None
    for month, rows in panel.groupby("month", sort=True):
        cutoff = pd.Timestamp(month) + pd.Timedelta(days=7)
        products = rows["product"]
        recurring, recent, older = classify(lines, cutoff, products)
        current_control = month >= control.month.min()
        if current_control and locked is None:
            locked = min(options, key=losses.get)
            losses = dict.fromkeys(options, 0.0)
        base = (rows.anchor - rows.observed).to_numpy()
        rank = pd.Series(base).rank(method="first", ascending=False).to_numpy()
        level = older / 2
        share = (level + 15) / (level.sum(axis=1, keepdims=True) + 30)
        growth = np.log((recent + 30) / (level + 30)).clip(-0.7, 0.7)
        change = base[:, None] * share * np.expm1(growth)
        adjustments = {"both": change.sum(axis=1), "repeat": change[:, 1], "other": change[:, 0]}
        for option in options:
            kind, count, weight = option
            delta = np.where(rank <= count, adjustments[kind], 0) if weight else 0
            proposed = np.maximum(0, base + weight * delta)
            forecast = rows.observed.to_numpy() + proposed * base.sum() / proposed.sum()
            losses[option] += np.abs(forecast - rows.actual).sum()
            if current_control and option == locked:
                panel.loc[rows.index, "forecast"] = forecast
        if current_control:
            end = pd.Timestamp(month) + pd.offsets.MonthBegin()
            future = lines.loc[lines.sale_date.between(cutoff, end, inclusive="left")]
            is_repeat = pd.MultiIndex.from_frame(future[PAIR]).isin(recurring)
            top = future.product_id.isin(products.to_numpy()[rank <= 100])
            product_revenue = future.groupby("product_id").revenue.sum().reindex(products, fill_value=0)
            np.testing.assert_allclose(product_revenue, rows.actual - rows.observed, atol=1e-4)
            print(month, locked, "repeat share", round(future.loc[is_repeat & top, "revenue"].sum() /
                                                        future.loc[top, "revenue"].sum(), 4), flush=True)
    selected = panel.loc[panel.month.ge(control.month.min())]
    selected.to_csv(output, index=False, mode="x")
    for kind in dict.fromkeys(option[0] for option in options):
        best = min((option for option in options if option[0] == kind), key=losses.get)
        print(best, 100 * losses[best] / selected.actual.sum())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales_path", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
