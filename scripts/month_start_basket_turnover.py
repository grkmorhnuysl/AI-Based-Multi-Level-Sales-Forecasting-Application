"""Test current buyer activity as a correction to last year's product basket."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END


def snapshot_delta(sales, cohort, issue, budget):
    previous = issue - pd.DateOffset(years=1)
    seasonal = sales.loc[
        sales.sale_date.ge(previous) & sales.sale_date.lt(previous + pd.offsets.MonthBegin())
    ].copy()
    history = sales.loc[
        sales.sale_date.ge(issue - pd.Timedelta(days=168))
        & sales.sale_date.lt(issue)
        & sales.customer_id.notna()
    ].copy()
    history["recent"] = history.sale_date.ge(issue - pd.Timedelta(days=84))
    visits = history.groupby(["customer_id", "recent"]).sale_date.nunique().unstack(fill_value=0)
    visits = visits.reindex(columns=[False, True], fill_value=0)
    buyer_ratio = ((visits[True] + 2) / (visits[False] + 2)).clip(0.4, 2.5)
    pairs = (
        history.groupby(["customer_id", "product", "recent"])
        .quantity.sum()
        .unstack(fill_value=0)
        .reindex(columns=[False, True], fill_value=0)
    )
    pair_ratio = ((pairs[True] + 12) / (pairs[False] + 12)).clip(0.4, 2.5)
    weights = seasonal.customer_id.map(buyer_ratio).fillna(1).to_numpy()
    pair_index = pd.MultiIndex.from_frame(seasonal[["customer_id", "product"]])
    repeats = pair_ratio.reindex(pair_index).fillna(1).to_numpy()
    seasonal = seasonal.assign(
        buyer=seasonal.revenue * weights,
        pair=seasonal.revenue * np.sqrt(weights * repeats),
    )
    basket = (
        seasonal.groupby("product")[["revenue", "buyer", "pair"]]
        .sum()
        .reindex(cohort, fill_value=0)
    )
    totals = basket.sum()
    if totals.le(0).any():
        raise ValueError("Expected positive sales for the same month last year")
    shares = basket / totals
    return (shares[["buyer", "pair"]].sub(shares.revenue, axis=0) * budget).to_numpy()


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    cohort = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(cohort)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    columns = ["sale_date", "customer_id", "product_id", "quantity", "revenue"]
    sales = pd.read_csv(
        sales,
        usecols=columns,
        dtype={"customer_id": str, "product_id": str},
        parse_dates=["sale_date"],
    ).rename(columns={"product_id": "product"})
    sales = sales.loc[sales["product"].isin(cohort)]
    anchor = rows.returns_units
    budget = anchor.groupby(rows.month).transform("sum")
    for month, group in rows.groupby("month", sort=True):
        rows.loc[group.index, ["buyer", "pair"]] = snapshot_delta(
            sales, cohort, pd.Timestamp(month), group.returns_units.sum()
        )
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference = (early.returns_units - early.actual_units).abs()
    rank = anchor.groupby(rows.month).rank(method="first", ascending=False)
    chosen, best_gain, best = None, 0, anchor.copy()
    for method in ("buyer", "pair"):
        for scope in ("all", "top481"):
            delta = rows[method] if scope == "all" else rows[method].where(rank.le(481), 0)
            for weight in (0.25, 0.5):
                raw = (anchor + weight * delta).clip(lower=0)
                forecast = raw * budget / raw.groupby(rows.month).transform("sum")
                gain = reference - (forecast.loc[selection] - early.actual_units).abs()
                robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
                wape, _ = score(early.actual_units, forecast.loc[selection])
                print(f"selection {method}/{scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
                if robust and gain.sum() > best_gain:
                    chosen, best_gain, best = (method, scope, weight), gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    for name, forecast in (("reference", anchor), ("selected", best)):
        wape, bias = score(rows.loc[~selection, "actual_units"], forecast.loc[~selection])
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["basket_units"] = best
    rows[[*KEYS, "actual_units", "returns_units", "basket_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
