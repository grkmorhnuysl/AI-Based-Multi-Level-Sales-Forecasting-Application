"""Forecast repeat and other monthly product revenue as separate components."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END

PAIR = ["customer_id", "product"]
FEATURES = ["age_bin", "frequency_bin", "amount_bin"]


def read_sales(path, products):
    sales = pd.read_csv(
        path,
        usecols=["sale_date", "product_id", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
    ).rename(columns={"product_id": "product"})
    sales = sales.loc[sales["product"].isin(products)].assign(month=lambda s: s.sale_date.str[:7])
    revenue = sales.groupby(["month", "product"]).revenue.sum()
    identified = (
        sales.dropna(subset=["customer_id"]).groupby(["month", *PAIR]).revenue.sum().reset_index()
    )
    return revenue, identified


def pair_state(identified, month):
    start = str(month - 6)
    history = identified.loc[identified.month.ge(start) & identified.month.lt(str(month))]
    pairs = history.groupby(PAIR, as_index=False).agg(
        frequency=("month", "size"), last=("month", "max"), revenue=("revenue", "sum")
    )
    last = pd.PeriodIndex(pairs["last"], freq="M").asi8
    pairs["age_bin"] = np.minimum(3, month.ordinal - last - 1)
    pairs["frequency_bin"] = pairs.frequency.clip(upper=3)
    pairs["exposure"] = pairs.revenue / pairs.frequency
    pairs["amount_bin"] = np.digitize(pairs.exposure, [25, 100, 300])
    return pairs


def repeat_forecast(pairs, fitted):
    totals = pd.concat(fitted).groupby(level=FEATURES).sum()
    total_exposure = totals.exposure.sum()
    prior = totals.outcome.sum() / total_exposure if total_exposure else 0
    rates = (totals.outcome + prior * 20_000) / (totals.exposure + 20_000)
    assigned = pairs.set_index(FEATURES).join(rates.rename("rate"))
    assigned["repeat"] = assigned.exposure * assigned.rate.fillna(prior)
    return assigned.groupby("product").repeat.sum()


def components(rows, revenue, identified):
    fitted = []
    previous_mix = []
    projected = []
    for month in pd.period_range("2010-06", rows.month.max(), freq="M"):
        issue = str(month)
        pairs = pair_state(identified, month)
        group = rows.loc[rows.month.eq(issue)].copy()
        if not group.empty:
            forecast = repeat_forecast(pairs, fitted)
            mix = pd.concat(previous_mix[-3:]).groupby(level="product").sum()
            fallback = mix.background.sum() / mix.total.sum()
            other_share = (mix.background / mix.total).reindex(group["product"]).fillna(fallback)
            group["repeat"] = forecast.reindex(group["product"], fill_value=0).to_numpy() * 10_000
            group["other"] = group.candidate_units * other_share.to_numpy()
            projected.append(group)
        actual = identified.loc[identified.month.eq(issue), [*PAIR, "revenue"]]
        matched = pairs.merge(
            actual.rename(columns={"revenue": "outcome"}),
            on=PAIR,
            how="left",
            validate="one_to_one",
        ).fillna({"outcome": 0})
        fitted.append(matched.groupby(FEATURES)[["exposure", "outcome"]].sum())
        monthly = revenue.loc[issue].rename("total").to_frame()
        repeat = matched.groupby("product").outcome.sum()
        monthly["background"] = (monthly.total - repeat.reindex(monthly.index, fill_value=0)).clip(
            lower=0
        )
        previous_mix.append(monthly)
    return pd.concat(projected, ignore_index=True)


def blend(rows, scope, weight):
    rank = rows.groupby("month").candidate_units.rank(ascending=False, method="first")
    selected = rows if scope == "all" else rows.loc[rank.le(100)]
    original = selected.candidate_units
    new = selected["repeat"] + selected.other
    budget = original.groupby(selected.month).transform("sum")
    component_total = new.groupby(selected.month).transform("sum").replace(0, np.nan)
    adjusted = (new * budget / component_total).fillna(original)
    prediction = rows.candidate_units.copy()
    prediction.loc[selected.index] = (1 - weight) * original + weight * adjusted
    return prediction


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month keys")
    rows = components(rows, *read_sales(sales, rows["product"].unique()))
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    ref = (early.candidate_units - early.actual_units).abs()
    winner = None
    best = rows.candidate_units.copy()
    best_gain = 0
    for scope in ("all", "top100"):
        for weight in (0.25, 0.5):
            prediction = blend(rows, scope, weight)
            gain = ref - (prediction.loc[selection] - early.actual_units).abs()
            by_month = gain.groupby(early.month).sum()
            robust = gain.sum() > max(0, by_month.max())
            wape, _ = score(early.actual_units, prediction.loc[selection])
            print(f"selection {scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                winner, best, best_gain = (scope, weight), prediction, gain.sum()
    print(f"Selected on earlier months: {winner}")
    control = rows.loc[~selection]
    for name, prediction in (
        ("reference", control.candidate_units),
        ("selected", best.loc[~selection]),
    ):
        wape, bias = score(control.actual_units, prediction)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["repeat_units"] = best
    rows[[*KEYS, "actual_units", "candidate_units", "repeat_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
